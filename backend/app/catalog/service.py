import base64
import json
import re
import unicodedata
from collections.abc import Sequence
from datetime import datetime
from typing import Any

from sqlalchemy import Row, Select, and_, func, or_, select
from sqlalchemy.orm import Session

from app.catalog import schemas
from app.core import files, rules
from app.core.config import Settings
from app.core.constants import MAX_ACTIVE_PRODUCTS
from app.core.enums import BusinessStatus, ProductStatus
from app.core.errors import conflict, invalid, not_found
from app.models import Business, Category, Product, ProductImage, StoredFile

SLUG_LENGTH = 60
CURSOR_LENGTH = 200

Images = dict[int, list[tuple[ProductImage, StoredFile]]]
ProductRow = Row[Product, Business, Category]


def unique_slug(session: Session, model: type[Product] | type[Category], name: str) -> str:
    """Must run inside a write transaction, which makes check-then-insert safe."""
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    base = re.sub(r"[^a-z0-9]+", "-", ascii_name).strip("-")[:SLUG_LENGTH].rstrip("-")
    base = base or "item"
    taken = set(
        session.scalars(
            select(model.slug).where(
                or_(model.slug == base, model.slug.startswith(f"{base}-", autoescape=True))
            )
        )
    )
    slug, number = base, 2
    while slug in taken:
        slug, number = f"{base}-{number}", number + 1
    return slug


def images_of(session: Session, product_ids: Sequence[int]) -> Images:
    found: Images = {}
    rows = session.execute(
        select(ProductImage, StoredFile)
        .join(StoredFile, StoredFile.id == ProductImage.file_id)
        .where(ProductImage.product_id.in_(product_ids))
        .order_by(ProductImage.position, ProductImage.id)
    )
    for image, stored in rows:
        found.setdefault(image.product_id, []).append((image, stored))
    return found


def _image_outs(
    settings: Settings, images: list[tuple[ProductImage, StoredFile]]
) -> list[schemas.ImageOut]:
    return [
        schemas.ImageOut(
            id=image.id,
            file_id=image.file_id,
            url=files.media_url(settings, stored),
            position=image.position,
        )
        for image, stored in images
    ]


def my_products(
    session: Session, settings: Settings, products: Sequence[Product]
) -> list[schemas.MyProductOut]:
    images = images_of(session, [product.id for product in products])
    return [
        schemas.MyProductOut.model_validate(product).model_copy(
            update={"images": _image_outs(settings, images.get(product.id, []))}
        )
        for product in products
    ]


def my_product(session: Session, settings: Settings, product: Product) -> schemas.MyProductOut:
    session.flush()
    return my_products(session, settings, [product])[0]


def admin_products(
    session: Session, settings: Settings, products: Sequence[Product]
) -> list[schemas.AdminProductOut]:
    images = images_of(session, [product.id for product in products])
    businesses = {
        business.id: business
        for business in session.scalars(
            select(Business).where(Business.id.in_({product.business_id for product in products}))
        )
    }
    return [
        schemas.AdminProductOut(
            **schemas.MyProductOut.model_validate(product).model_dump(exclude={"images"}),
            images=_image_outs(settings, images.get(product.id, [])),
            deleted_at=product.deleted_at,
            business=schemas.AdminBusinessRef.model_validate(businesses[product.business_id]),
        )
        for product in products
    ]


def admin_product(
    session: Session, settings: Settings, product: Product
) -> schemas.AdminProductOut:
    session.flush()
    session.refresh(product)
    return admin_products(session, settings, [product])[0]


# Seller side.


def own_product(session: Session, business: Business, product_id: int) -> Product:
    product = session.get(Product, product_id)
    if product is None or product.business_id != business.id or product.deleted_at is not None:
        raise not_found("Produk tidak ditemukan")
    return product


def require_category(session: Session, category_id: int) -> None:
    if session.get(Category, category_id) is None:
        raise invalid("category_id", "Kategori tidak ditemukan")


def require_active_slot(session: Session, business_id: int) -> None:
    active = session.scalar(
        select(func.count())
        .select_from(Product)
        .where(
            Product.business_id == business_id,
            Product.status == ProductStatus.AKTIF,
            Product.deleted_at.is_(None),
        )
    )
    if (active or 0) >= MAX_ACTIVE_PRODUCTS:
        raise conflict(f"Maksimal {MAX_ACTIVE_PRODUCTS} produk aktif")


def takedown_conflict(product: Product) -> None:
    if product.taken_down_at is not None:
        raise conflict(f"Produk diturunkan admin: {product.taken_down_reason}")


# Public side.


def visible_products() -> Select[Product, Business, Category]:
    return (
        select(Product, Business, Category)
        .join(Business, Business.id == Product.business_id)
        .join(Category, Category.id == Product.category_id)
        .where(
            Product.status == ProductStatus.AKTIF,
            Product.deleted_at.is_(None),
            Product.taken_down_at.is_(None),
            Business.status == BusinessStatus.AKTIF,
        )
    )


def _business_labels(business: Business) -> list[str]:
    labels = []
    if business.alumni_verified_at is not None:
        labels.append("Alumni Terverifikasi")
    if business.nib is None:
        labels.append("Dalam Proses Legalisasi")
    return labels


def _product_labels(product: Product, business: Business) -> list[str]:
    halal = ["Halal"] if product.halal_verified_at is not None else []
    return halal + _business_labels(business)


def public_businesses(
    session: Session, settings: Settings, businesses: Sequence[Business]
) -> list[schemas.BusinessPublic]:
    categories = {
        category.id: schemas.CategoryOut.model_validate(category)
        for category in session.scalars(
            select(Category).where(
                Category.id.in_({business.category_id for business in businesses})
            )
        )
    }
    logos = {
        stored.id: stored
        for stored in session.scalars(
            select(StoredFile).where(
                StoredFile.id.in_({business.logo_file_id for business in businesses})
            )
        )
    }
    return [
        schemas.BusinessPublic(
            slug=business.slug or "",
            name=business.name or "",
            city=business.city,
            description=business.description,
            service_area=business.service_area,
            open_hours=business.open_hours,
            whatsapp=business.whatsapp,
            logo_url=files.media_url(settings, logos.get(business.logo_file_id or 0)),
            category=categories.get(business.category_id or 0),
            is_open=business.is_open,
            orderable=rules.order_block(session, business) is None,
            labels=(["Halal"] if business.halal_verified_at is not None else [])
            + _business_labels(business),
        )
        for business in businesses
    ]


def product_cards(
    session: Session,
    settings: Settings,
    rows: Sequence[ProductRow],
) -> list[schemas.ProductCard]:
    images = images_of(session, [product.id for product, _, _ in rows])
    open_for_orders = {
        business.id: rules.order_block(session, business) is None
        for business in {business for _, business, _ in rows}
    }
    cards = []
    for product, business, category in rows:
        first = images.get(product.id)
        cards.append(
            schemas.ProductCard(
                id=product.id,
                slug=product.slug,
                name=product.name,
                kind=product.kind,
                price=product.price,
                price_is_from=product.price_is_from,
                available=product.available,
                orderable=product.available and open_for_orders[business.id],
                labels=_product_labels(product, business),
                image_url=files.media_url(settings, first[0][1]) if first else None,
                category=schemas.CategoryOut.model_validate(category),
                business=schemas.BusinessRef(
                    slug=business.slug or "", name=business.name or "", city=business.city
                ),
                created_at=product.created_at,
            )
        )
    return cards


def product_detail(session: Session, settings: Settings, row: ProductRow) -> schemas.ProductDetail:
    product, business, _ = row
    card = product_cards(session, settings, [row])[0]
    urls = [
        url
        for _, stored in images_of(session, [product.id]).get(product.id, [])
        if (url := files.media_url(settings, stored))
    ]
    return schemas.ProductDetail(
        **card.model_dump(exclude={"business"}),
        description=product.description,
        origin=product.origin,
        registration_no=product.registration_no,
        image_urls=urls,
        business=public_businesses(session, settings, [business])[0],
    )


def _encode_cursor(sort: schemas.Sort, product: Product) -> str:
    value = product.created_at.isoformat() if sort == "terbaru" else product.price
    raw = json.dumps([sort, value, product.id], separators=(",", ":"))
    return base64.urlsafe_b64encode(raw.encode()).decode()


def _is_row_int(value: Any) -> bool:
    return type(value) is int and 0 <= value < 2**62


def _decode_cursor(sort: schemas.Sort, cursor: str) -> tuple[datetime | int, int]:
    """A cursor is only valid for the sort that produced it."""
    bad = invalid("cursor", "Cursor tidak sah")
    try:
        kind, value, last_id = json.loads(base64.b64decode(cursor, altchars=b"-_", validate=True))
        if kind != sort or not _is_row_int(last_id):
            raise bad
        if sort == "terbaru":
            moment = datetime.fromisoformat(value)
            if moment.utcoffset() is None:
                raise bad
            return moment, last_id
        if not _is_row_int(value):
            raise bad
        return value, last_id
    except (ValueError, TypeError) as error:
        raise bad from error


def page_products(
    session: Session,
    statement: Select[Product, Business, Category],
    sort: schemas.Sort,
    cursor: str | None,
    limit: int,
) -> tuple[list[ProductRow], str | None]:
    """Keyset pagination: rows added or removed while scrolling never cause duplicates."""
    column: Any = Product.created_at if sort == "terbaru" else Product.price
    ascending = sort == "termurah"
    if cursor is not None:
        value, last_id = _decode_cursor(sort, cursor)
        after = column > value if ascending else column < value
        tie = Product.id > last_id if ascending else Product.id < last_id
        statement = statement.where(or_(after, and_(column == value, tie)))
    order = (column.asc(), Product.id.asc()) if ascending else (column.desc(), Product.id.desc())
    rows = list(session.execute(statement.order_by(*order).limit(limit + 1)))
    if len(rows) <= limit:
        return rows, None
    return rows[:limit], _encode_cursor(sort, rows[limit - 1][0])
