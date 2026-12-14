from math import ceil
import secrets

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.auth import require_admin
from app.database import get_db
from app.models import AdminUser, Order, OrderStatusHistory
from app.schemas import (
    LensType,
    OrderCreate,
    OrderDetailResponse,
    OrderListResponse,
    OrderResponse,
    OrderStatus,
    OrderStatusHistoryResponse,
    OrderStatusUpdate,
    OrderSummaryResponse,
    OrderUpdate,
    SortDirection,
    SortField,
)


router = APIRouter(prefix="/api/orders", tags=["orders"])


def get_order_or_404(db: Session, order_id: str, *, include_history: bool = False) -> Order:
    statement = select(Order).where(Order.order_id == order_id)
    if include_history:
        statement = statement.options(
            selectinload(Order.status_history).selectinload(OrderStatusHistory.admin)
        )
    order = db.scalar(statement)
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    return order


@router.get("/summary", response_model=OrderSummaryResponse)
def get_order_summary(
    db: Session = Depends(get_db),
    _admin: AdminUser = Depends(require_admin),
) -> OrderSummaryResponse:
    counts = dict(
        db.execute(
            select(Order.status, func.count(Order.id)).group_by(Order.status)
        ).all()
    )
    total = sum(counts.values())
    return OrderSummaryResponse(
        total_orders=total,
        new_orders=counts.get(OrderStatus.NEW.value, 0),
        processing_orders=counts.get(OrderStatus.PROCESSING.value, 0),
        dispatched_orders=counts.get(OrderStatus.DISPATCHED.value, 0),
        delivered_orders=counts.get(OrderStatus.DELIVERED.value, 0),
        cancelled_orders=counts.get(OrderStatus.CANCELLED.value, 0),
    )


@router.get("", response_model=OrderListResponse)
def list_orders(
    search: str | None = Query(default=None, max_length=100),
    order_status: OrderStatus | None = Query(default=None, alias="status"),
    lens_type: LensType | None = Query(default=None, alias="lensType"),
    store: str | None = Query(default=None, max_length=120),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100, alias="pageSize"),
    sort_by: SortField = Query(default=SortField.ORDER_ID, alias="sortBy"),
    sort_order: SortDirection = Query(default=SortDirection.ASC, alias="sortOrder"),
    db: Session = Depends(get_db),
    _admin: AdminUser = Depends(require_admin),
) -> OrderListResponse:
    statement = select(Order)

    if search:
        normalized_search = search.strip()
        escaped_search = (
            normalized_search.replace("/", "//")
            .replace("%", "/%")
            .replace("_", "/_")
        )
        statement = statement.where(Order.order_id.ilike(f"%{escaped_search}%", escape="/"))
    if order_status:
        statement = statement.where(Order.status == order_status.value)
    if lens_type:
        statement = statement.where(Order.lens_type == lens_type.value)
    if store:
        statement = statement.where(Order.store == store)

    total = db.scalar(select(func.count()).select_from(statement.subquery())) or 0
    sort_columns = {
        SortField.ORDER_ID: Order.id,
        SortField.LENS_TYPE: Order.lens_type,
        SortField.STATUS: Order.status,
        SortField.STORE: Order.store,
        SortField.TIMESTAMP: Order.timestamp,
    }
    sort_column = sort_columns[sort_by]
    ordering = sort_column.asc() if sort_order == SortDirection.ASC else sort_column.desc()
    orders = db.scalars(
        statement.order_by(ordering, Order.id.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return OrderListResponse(
        items=orders,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=ceil(total / page_size),
    )


@router.get("/{order_id}", response_model=OrderDetailResponse)
def get_order(
    order_id: str,
    db: Session = Depends(get_db),
    _admin: AdminUser = Depends(require_admin),
) -> OrderDetailResponse:
    order = get_order_or_404(db, order_id, include_history=True)
    return OrderDetailResponse(
        order_id=order.order_id,
        lens_type=order.lens_type,
        status=order.status,
        store=order.store,
        timestamp=order.timestamp,
        updated_at=order.updated_at,
        status_history=[
            OrderStatusHistoryResponse(
                old_status=change.old_status,
                new_status=change.new_status,
                changed_by=change.admin.username,
                changed_at=change.changed_at,
            )
            for change in order.status_history
        ],
    )


@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def create_order(
    payload: OrderCreate,
    db: Session = Depends(get_db),
    admin: AdminUser = Depends(require_admin),
) -> Order:
    order = Order(
        order_id=f"TMP{secrets.token_hex(12)}",
        lens_type=payload.lens_type.value,
        status=OrderStatus.NEW.value,
        store=payload.store.strip(),
    )
    db.add(order)
    db.flush()
    order.order_id = f"EGMA{1000 + order.id}"
    db.add(
        OrderStatusHistory(
            order=order,
            old_status=None,
            new_status=order.status,
            changed_by=admin.id,
        )
    )
    db.commit()
    db.refresh(order)
    return order


@router.patch("/{order_id}", response_model=OrderResponse)
def update_order(
    order_id: str,
    payload: OrderUpdate,
    db: Session = Depends(get_db),
    _admin: AdminUser = Depends(require_admin),
) -> Order:
    order = get_order_or_404(db, order_id)
    changes = payload.model_dump(exclude_unset=True)
    for field, value in changes.items():
        setattr(order, field, value.value if isinstance(value, LensType) else value.strip())
    db.commit()
    db.refresh(order)
    return order


@router.patch("/{order_id}/status", response_model=OrderResponse)
def change_order_status(
    order_id: str,
    payload: OrderStatusUpdate,
    db: Session = Depends(get_db),
    admin: AdminUser = Depends(require_admin),
) -> Order:
    order = get_order_or_404(db, order_id)
    new_status = payload.status.value
    if order.status != new_status:
        db.add(
            OrderStatusHistory(
                order=order,
                old_status=order.status,
                new_status=new_status,
                changed_by=admin.id,
            )
        )
        order.status = new_status
    db.commit()
    db.refresh(order)
    return order
