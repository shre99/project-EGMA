import argparse
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select

from app.database import SessionLocal
from app.models import AdminUser, Order, OrderStatusHistory


LENS_TYPES = ("Single Vision", "Progressive", "Bifocal", "Office")
ORDER_STATUSES = ("New", "Processing", "Dispatched", "Delivered", "Cancelled")
STORES = (
    "Bangalore Central",
    "Mangalore Store",
    "Mysore Store",
    "Udupi Store",
    "Bangalore South",
    "Hubli Store",
    "Manipal Store",
    "Chennai Central",
)
TIMESTAMP_ANCHOR = datetime(2025, 1, 1, 12, tzinfo=timezone.utc)


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed deterministic EGMA sample orders")
    parser.add_argument("--count", type=int, default=500)
    args = parser.parse_args()
    if not 1 <= args.count <= 10_000:
        parser.error("--count must be between 1 and 10000")

    with SessionLocal() as db:
        admin = db.scalar(select(AdminUser).order_by(AdminUser.id).limit(1))
        if admin is None:
            raise SystemExit("Create an admin first with: python -m app.create_admin")
        existing_count = db.scalar(select(func.count()).select_from(Order)) or 0
        if existing_count:
            raise SystemExit("Orders already exist; refusing to add duplicate seed data")

        for index in range(args.count):
            order_status = ORDER_STATUSES[index % len(ORDER_STATUSES)]
            order = Order(
                order_id="pending",
                lens_type=LENS_TYPES[index % len(LENS_TYPES)],
                status=order_status,
                store=STORES[index % len(STORES)],
                timestamp=TIMESTAMP_ANCHOR - timedelta(hours=index),
            )
            db.add(order)
            db.flush()
            order.order_id = f"EGMA{1000 + order.id}"
            db.add(
                OrderStatusHistory(
                    order=order,
                    old_status=None,
                    new_status=order_status,
                    changed_by=admin.id,
                )
            )

        db.commit()
    print(f"Created {args.count} sample orders")


if __name__ == "__main__":
    main()
