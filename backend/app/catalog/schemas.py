from typing import Annotated, Literal, Self

from pydantic import BaseModel, Field, StringConstraints, field_validator, model_validator

from app.core.enums import ProductKind, ProductStatus
from app.core.schemas import Input, Output, Reason
from app.core.time import WibDateTime

Sort = Literal["terbaru", "termurah", "termahal"]

CategoryName = Annotated[str, StringConstraints(min_length=2, max_length=60)]
ProductName = Annotated[str, StringConstraints(min_length=2, max_length=120)]
Description = Annotated[str, StringConstraints(max_length=5000)]
Origin = Annotated[str, StringConstraints(min_length=1, max_length=100)]
CertNumber = Annotated[str, StringConstraints(max_length=60)]
Price = Annotated[int, Field(ge=0, le=1_000_000_000)]
RowId = Annotated[int, Field(ge=1, le=2**62)]

NULLABLE_PRODUCT_FIELDS = frozenset({"registration_no", "halal_cert_no"})


class CategoryInput(Input):
    name: CategoryName


class CategoryOut(Output):
    id: int
    name: str
    slug: str


class ProductCreate(Input):
    kind: ProductKind
    name: ProductName
    category_id: RowId
    description: Description = ""
    price: Price
    price_is_from: bool = False
    origin: Origin = "Dalam negeri"
    registration_no: CertNumber | None = None
    halal_cert_no: CertNumber | None = None
    available: bool = True
    status: ProductStatus = ProductStatus.DRAF

    @field_validator("registration_no", "halal_cert_no")
    @classmethod
    def blank_is_none(cls, value: str | None) -> str | None:
        return value or None


class ProductUpdate(Input):
    """Only the fields that are sent change."""

    kind: ProductKind | None = None
    name: ProductName | None = None
    category_id: RowId | None = None
    description: Description | None = None
    price: Price | None = None
    price_is_from: bool | None = None
    origin: Origin | None = None
    registration_no: CertNumber | None = None
    halal_cert_no: CertNumber | None = None
    available: bool | None = None
    status: ProductStatus | None = None

    @field_validator("registration_no", "halal_cert_no")
    @classmethod
    def blank_is_none(cls, value: str | None) -> str | None:
        return value or None

    @model_validator(mode="after")
    def no_null_for_required(self) -> Self:
        for field in self.model_fields_set - NULLABLE_PRODUCT_FIELDS:
            if getattr(self, field) is None:
                raise ValueError(f"{field} tidak boleh kosong")
        return self


class ImageAdd(Input):
    file_id: RowId


class ImageOrder(Input):
    image_ids: list[RowId] = Field(max_length=20)


class TakedownInput(Input):
    reason: Reason


class VerifyHalalInput(Input):
    verified: bool
    reason: Reason | None = None


class ImageOut(BaseModel):
    id: int
    file_id: int
    url: str | None
    position: int


class MyProductOut(Output):
    id: int
    slug: str
    kind: str
    name: str
    category_id: int
    description: str
    price: int
    price_is_from: bool
    origin: str
    registration_no: str | None
    halal_cert_no: str | None
    halal_verified_at: WibDateTime | None
    status: str
    available: bool
    taken_down_at: WibDateTime | None
    taken_down_reason: str | None
    created_at: WibDateTime
    updated_at: WibDateTime
    images: list[ImageOut] = []


class AdminBusinessRef(Output):
    id: int
    name: str | None
    slug: str | None
    status: str


class AdminProductOut(MyProductOut):
    deleted_at: WibDateTime | None
    business: AdminBusinessRef


class BusinessRef(BaseModel):
    slug: str
    name: str
    city: str | None


class BusinessPublic(BusinessRef):
    description: str | None
    service_area: str | None
    open_hours: str | None
    whatsapp: str | None
    logo_url: str | None
    category: CategoryOut | None
    is_open: bool
    orderable: bool
    labels: list[str]


class ProductCard(BaseModel):
    id: int
    slug: str
    name: str
    kind: str
    price: int
    price_is_from: bool
    available: bool
    orderable: bool
    labels: list[str]
    image_url: str | None
    category: CategoryOut
    business: BusinessRef
    created_at: WibDateTime


class ProductDetail(ProductCard):
    description: str
    origin: str
    registration_no: str | None
    image_urls: list[str]
    business: BusinessPublic


class CursorMeta(BaseModel):
    next_cursor: str | None


class CursorPage(BaseModel):
    data: list[ProductCard]
    meta: CursorMeta


class PublicConfig(BaseModel):
    maintenance: bool
    payments_enabled: bool
    sandbox: bool
    min_app_version: str
    infaq_rate_bps: int
    qris_fee_estimate_bps: int
    payout_bank_fee_estimate: int
    min_order_amount: int
    max_order_amount: int
    max_open_orders_per_buyer: int
    order_deadline_hours: dict[str, int]
    auto_complete_hours_courier: int
    auto_complete_hours_other: int
    max_active_products: int
    max_product_images: int
    max_upload_bytes: int
