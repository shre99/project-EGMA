from datetime import datetime
from enum import Enum
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.whatsapp import normalize_whatsapp_number


def to_camel(value: str) -> str:
    first, *rest = value.split("_")
    return first + "".join(part.capitalize() for part in rest)


class APIModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
    )


class OrderStatus(str, Enum):
    NEW = "New"
    PROCESSING = "Processing"
    DISPATCHED = "Dispatched"
    DELIVERED = "Delivered"
    CANCELLED = "Cancelled"


class LensType(str, Enum):
    SINGLE_VISION = "Single Vision"
    PROGRESSIVE = "Progressive"
    BIFOCAL = "Bifocal"
    OFFICE = "Office"


class SortField(str, Enum):
    ORDER_ID = "orderId"
    LENS_TYPE = "lensType"
    STATUS = "status"
    STORE = "store"
    TIMESTAMP = "timestamp"


class SortDirection(str, Enum):
    ASC = "asc"
    DESC = "desc"


class AdminLoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=256)

    @field_validator("password")
    @classmethod
    def reject_password_spaces(cls, value: str) -> str:
        if any(character.isspace() for character in value):
            raise ValueError("Password cannot contain spaces")
        return value


class AdminResponse(APIModel):
    id: int
    username: str
    role: str = "admin"


class AdminLoginResponse(APIModel):
    admin: AdminResponse
    csrf_token: str
    expires_at: datetime


class ForgotPasswordRequest(APIModel):
    username: str = Field(min_length=1, max_length=80)
    whatsapp_number: str | None = Field(default=None, max_length=25)

    @field_validator("whatsapp_number")
    @classmethod
    def validate_whatsapp_number(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        if not stripped:
            return None
        return normalize_whatsapp_number(stripped)


class ResetPasswordRequest(APIModel):
    token: str = Field(min_length=16, max_length=256)
    new_password: str = Field(min_length=8, max_length=256)

    @model_validator(mode="after")
    def validate_new_password(self) -> "ResetPasswordRequest":
        if not self.token.strip():
            raise ValueError("Reset token is required")
        if any(character.isspace() for character in self.new_password):
            raise ValueError("Password cannot contain spaces")
        return self


class ResetTokenValidationResponse(APIModel):
    valid: bool


class OrderCreate(APIModel):
    lens_type: LensType
    store: str = Field(min_length=1, max_length=120)

    @field_validator("store")
    @classmethod
    def validate_non_blank_store(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Store cannot be blank")
        return stripped


class OrderUpdate(APIModel):
    lens_type: LensType | None = None
    store: str | None = Field(default=None, min_length=1, max_length=120)

    @field_validator("store")
    @classmethod
    def validate_non_blank_store(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        if not stripped:
            raise ValueError("Store cannot be blank")
        return stripped

    @model_validator(mode="after")
    def require_update_fields(self) -> "OrderUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one field must be supplied")
        if any(getattr(self, field) is None for field in self.model_fields_set):
            raise ValueError("Updated fields cannot be null")
        return self


class OrderStatusUpdate(BaseModel):
    status: OrderStatus


class OrderResponse(APIModel):
    order_id: str
    lens_type: LensType
    status: OrderStatus
    store: str
    timestamp: datetime
    updated_at: datetime


class OrderStatusHistoryResponse(APIModel):
    old_status: OrderStatus | None
    new_status: OrderStatus
    changed_by: str
    changed_at: datetime


class OrderDetailResponse(OrderResponse):
    status_history: list[OrderStatusHistoryResponse]


class OrderListResponse(APIModel):
    items: list[OrderResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class OrderSummaryResponse(APIModel):
    total_orders: int
    new_orders: int
    processing_orders: int
    dispatched_orders: int
    delivered_orders: int
    cancelled_orders: int


class MessageResponse(BaseModel):
    message: str


