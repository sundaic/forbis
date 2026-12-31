from datetime import datetime

from sqlalchemy import Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.enums import ProductKind, ProductStatus
from app.models.base import Base, Created, Timestamps, fk, non_negative, one_of


class Category(Timestamps, Base):
    __tablename__ = "categories"

    name: Mapped[str] = mapped_column(String(60), unique=True)
    slug: Mapped[str] = mapped_column(String(70), unique=True)


class Product(Timestamps, Base):
    __tablename__ = "products"
    __table_args__ = (
        one_of("kind", ProductKind),
        one_of("status", ProductStatus),
        non_negative("price"),
        Index(None, "status", "category_id", "created_at", "id"),
        Index(None, "status", "price", "id"),
    )

    business_id: Mapped[int] = mapped_column(fk("businesses.id"), index=True)
    category_id: Mapped[int] = mapped_column(fk("categories.id"))
    kind: Mapped[str] = mapped_column(String(10))
    name: Mapped[str] = mapped_column(String(120))
    slug: Mapped[str] = mapped_column(String(150), unique=True)
    description: Mapped[str] = mapped_column(Text, default="")
    price: Mapped[int]
    price_is_from: Mapped[bool] = mapped_column(default=False)
    origin: Mapped[str] = mapped_column(String(100), default="Dalam negeri")
    registration_no: Mapped[str | None] = mapped_column(String(60))
    halal_cert_no: Mapped[str | None] = mapped_column(String(60))
    halal_verified_at: Mapped[datetime | None]
    status: Mapped[str] = mapped_column(String(10), default=ProductStatus.DRAF)
    available: Mapped[bool] = mapped_column(default=True)
    taken_down_at: Mapped[datetime | None]
    taken_down_reason: Mapped[str | None] = mapped_column(String(300))
    deleted_at: Mapped[datetime | None]


class ProductImage(Created, Base):
    __tablename__ = "product_images"

    product_id: Mapped[int] = mapped_column(fk("products.id"), index=True)
    file_id: Mapped[int] = mapped_column(fk("files.id"), unique=True)
    position: Mapped[int]
