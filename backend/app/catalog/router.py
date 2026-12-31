from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session

from app.catalog import schemas, service
from app.core import app_settings, constants
from app.core.audit import audit
from app.core.auth import CurrentUser, Principal, Verifier, business_of
from app.core.deps import ClientIp, Db, SettingsDep, Write
from app.core.enums import BusinessStatus, FileKind, ProductKind, ProductStatus
from app.core.errors import conflict, invalid, not_found
from app.core.files import require_own_file
from app.core.schemas import Envelope, Ok, Page, PageQuery, paginate
from app.core.time import now_utc
from app.models import Business, Category, Product, ProductImage

router = APIRouter(prefix="/api/v1", tags=["catalog"])

RowId = Annotated[int, Path(ge=1, le=2**62)]
Search = Annotated[str | None, Query(max_length=100)]
Slug = Annotated[str | None, Query(max_length=150)]
PriceBound = Annotated[int | None, Query(ge=0, le=10**12)]
Paging = Annotated[PageQuery, Depends()]


def _seller(session: Session, user: Principal) -> Business:
    """For writes: only an active business."""
    return business_of(session, user.user_id, BusinessStatus.AKTIF)


def _seller_reading(session: Session, user: Principal) -> Business:
    return business_of(session, user.user_id, BusinessStatus.AKTIF, BusinessStatus.DITANGGUHKAN)


def _any_product(session: Session, product_id: int) -> Product:
    product = session.get(Product, product_id)
    if product is None:
        raise not_found("Produk tidak ditemukan")
    return product


def _category(session: Session, category_id: int) -> Category:
    category = session.get(Category, category_id)
    if category is None:
        raise not_found("Kategori tidak ditemukan")
    return category


def _categories(session: Session) -> list[schemas.CategoryOut]:
    rows = session.scalars(select(Category).order_by(Category.name, Category.id))
    return [schemas.CategoryOut.model_validate(row) for row in rows]


# Public.


@router.get("/public/config")
def public_config(session: Db, settings: SettingsDep) -> Envelope[schemas.PublicConfig]:
    return Envelope(
        data=schemas.PublicConfig(
            maintenance=app_settings.get(session, "maintenance_mode"),
            payments_enabled=app_settings.get(session, "payments_enabled"),
            sandbox=settings.buatqris_test,
            min_app_version=app_settings.get(session, "min_app_version"),
            infaq_rate_bps=constants.INFAQ_RATE_BPS,
            qris_fee_estimate_bps=app_settings.get(session, "qris_fee_estimate_bps"),
            payout_bank_fee_estimate=app_settings.get(session, "payout_bank_fee_estimate"),
            min_order_amount=app_settings.get(session, "min_order_amount"),
            max_order_amount=app_settings.get(session, "max_order_amount"),
            max_open_orders_per_buyer=app_settings.get(session, "max_open_orders_per_buyer"),
            order_deadline_hours=app_settings.get(session, "order_deadline_hours"),
            auto_complete_hours_courier=constants.AUTO_COMPLETE_HOURS_COURIER,
            auto_complete_hours_other=constants.AUTO_COMPLETE_HOURS_OTHER,
            max_active_products=constants.MAX_ACTIVE_PRODUCTS,
            max_product_images=constants.MAX_PRODUCT_IMAGES,
            max_upload_bytes=constants.MAX_UPLOAD_BYTES,
        )
    )


@router.get("/categories")
def list_categories(session: Db) -> Envelope[list[schemas.CategoryOut]]:
    return Envelope(data=_categories(session))


@router.get("/products")
def list_products(
    session: Db,
    settings: SettingsDep,
    q: Search = None,
    category: Slug = None,
    city: Search = None,
    kind: ProductKind | None = None,
    min_price: PriceBound = None,
    max_price: PriceBound = None,
    business: Slug = None,
    sort: schemas.Sort = "terbaru",
    cursor: Annotated[str | None, Query(max_length=service.CURSOR_LENGTH)] = None,
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
) -> schemas.CursorPage:
    statement = service.visible_products()
    if q:
        statement = statement.where(
            or_(
                Product.name.icontains(q, autoescape=True),
                Product.description.icontains(q, autoescape=True),
            )
        )
    if category:
        statement = statement.where(Category.slug == category)
    if city:
        statement = statement.where(func.lower(Business.city) == city.strip().lower())
    if kind:
        statement = statement.where(Product.kind == kind)
    if min_price is not None:
        statement = statement.where(Product.price >= min_price)
    if max_price is not None:
        statement = statement.where(Product.price <= max_price)
    if business:
        statement = statement.where(Business.slug == business)
    rows, next_cursor = service.page_products(session, statement, sort, cursor, limit)
    return schemas.CursorPage(
        data=service.product_cards(session, settings, rows),
        meta=schemas.CursorMeta(next_cursor=next_cursor),
    )


@router.get("/products/{slug}")
def get_product(slug: str, session: Db, settings: SettingsDep) -> Envelope[schemas.ProductDetail]:
    row = session.execute(service.visible_products().where(Product.slug == slug)).first()
    if row is None:
        raise not_found("Produk tidak tersedia")
    return Envelope(data=service.product_detail(session, settings, row))


@router.get("/businesses")
def list_businesses(
    session: Db,
    settings: SettingsDep,
    paging: Paging,
    q: Search = None,
    category: Slug = None,
    city: Search = None,
) -> Page[schemas.BusinessPublic]:
    statement = select(Business).where(
        Business.status == BusinessStatus.AKTIF, Business.slug.is_not(None)
    )
    if q:
        statement = statement.where(
            or_(
                Business.name.icontains(q, autoescape=True),
                Business.description.icontains(q, autoescape=True),
            )
        )
    if category:
        statement = statement.where(
            Business.category_id.in_(select(Category.id).where(Category.slug == category))
        )
    if city:
        statement = statement.where(func.lower(Business.city) == city.strip().lower())
    rows, meta = paginate(
        session, statement.order_by(Business.created_at.desc(), Business.id.desc()), paging
    )
    return Page(data=service.public_businesses(session, settings, rows), meta=meta)


@router.get("/businesses/{slug}")
def get_business(slug: str, session: Db, settings: SettingsDep) -> Envelope[schemas.BusinessPublic]:
    business = session.scalar(
        select(Business).where(Business.slug == slug, Business.status == BusinessStatus.AKTIF)
    )
    if business is None:
        raise not_found("Usaha tidak tersedia")
    return Envelope(data=service.public_businesses(session, settings, [business])[0])


# Seller.


@router.get("/me/products")
def list_my_products(
    user: CurrentUser,
    session: Db,
    settings: SettingsDep,
    paging: Paging,
    q: Search = None,
    status: ProductStatus | None = None,
) -> Page[schemas.MyProductOut]:
    business = _seller_reading(session, user)
    statement = select(Product).where(
        Product.business_id == business.id, Product.deleted_at.is_(None)
    )
    if q:
        statement = statement.where(Product.name.icontains(q, autoescape=True))
    if status:
        statement = statement.where(Product.status == status)
    rows, meta = paginate(
        session, statement.order_by(Product.created_at.desc(), Product.id.desc()), paging
    )
    return Page(data=service.my_products(session, settings, rows), meta=meta)


@router.post("/me/products", status_code=201)
def create_product(
    body: schemas.ProductCreate, user: CurrentUser, session: Write, settings: SettingsDep
) -> Envelope[schemas.MyProductOut]:
    business = _seller(session, user)
    service.require_category(session, body.category_id)
    if body.status == ProductStatus.AKTIF:
        service.require_active_slot(session, business.id)
    product = Product(
        business_id=business.id,
        slug=service.unique_slug(session, Product, body.name),
        **body.model_dump(),
    )
    session.add(product)
    return Envelope(data=service.my_product(session, settings, product))


@router.get("/me/products/{product_id}")
def get_my_product(
    product_id: RowId, user: CurrentUser, session: Db, settings: SettingsDep
) -> Envelope[schemas.MyProductOut]:
    business = _seller_reading(session, user)
    product = service.own_product(session, business, product_id)
    return Envelope(data=service.my_product(session, settings, product))


@router.patch("/me/products/{product_id}")
def update_product(
    product_id: RowId,
    body: schemas.ProductUpdate,
    user: CurrentUser,
    session: Write,
    settings: SettingsDep,
) -> Envelope[schemas.MyProductOut]:
    business = _seller(session, user)
    product = service.own_product(session, business, product_id)
    changes = body.model_dump(exclude_unset=True)
    if "category_id" in changes:
        service.require_category(session, changes["category_id"])
    if changes.get("status") == ProductStatus.AKTIF and product.status != ProductStatus.AKTIF:
        service.takedown_conflict(product)
        service.require_active_slot(session, business.id)
    if changes.get("halal_cert_no", product.halal_cert_no) != product.halal_cert_no:
        product.halal_verified_at = None
    for field, value in changes.items():
        setattr(product, field, value)
    return Envelope(data=service.my_product(session, settings, product))


@router.delete("/me/products/{product_id}")
def delete_product(product_id: RowId, user: CurrentUser, session: Write) -> Envelope[Ok]:
    business = _seller(session, user)
    product = session.get(Product, product_id)
    if product is None or product.business_id != business.id:
        raise not_found("Produk tidak ditemukan")
    if product.deleted_at is None:
        product.deleted_at = now_utc()
    return Envelope(data=Ok())


@router.post("/me/products/{product_id}/duplicate", status_code=201)
def duplicate_product(
    product_id: RowId, user: CurrentUser, session: Write, settings: SettingsDep
) -> Envelope[schemas.MyProductOut]:
    """A draft copy without photos (a file belongs to one product) and without verification."""
    business = _seller(session, user)
    source = service.own_product(session, business, product_id)
    service.takedown_conflict(source)
    name = f"{source.name[:110]} (salinan)"
    copy = Product(
        business_id=business.id,
        category_id=source.category_id,
        kind=source.kind,
        name=name,
        slug=service.unique_slug(session, Product, name),
        description=source.description,
        price=source.price,
        price_is_from=source.price_is_from,
        origin=source.origin,
        registration_no=source.registration_no,
        halal_cert_no=source.halal_cert_no,
        available=source.available,
        status=ProductStatus.DRAF,
    )
    session.add(copy)
    return Envelope(data=service.my_product(session, settings, copy))


@router.post("/me/products/{product_id}/images")
def add_product_image(
    product_id: RowId,
    body: schemas.ImageAdd,
    user: CurrentUser,
    session: Write,
    settings: SettingsDep,
) -> Envelope[schemas.MyProductOut]:
    business = _seller(session, user)
    product = service.own_product(session, business, product_id)
    require_own_file(session, body.file_id, user.user_id, FileKind.PRODUK)
    used = session.scalar(select(ProductImage).where(ProductImage.file_id == body.file_id))
    if used is not None and used.product_id != product.id:
        raise invalid("file_id", "Foto sudah dipakai produk lain")
    if used is None:
        current = service.images_of(session, [product.id]).get(product.id, [])
        if len(current) >= constants.MAX_PRODUCT_IMAGES:
            raise conflict(f"Maksimal {constants.MAX_PRODUCT_IMAGES} foto per produk")
        position = current[-1][0].position + 1 if current else 0
        session.add(ProductImage(product_id=product.id, file_id=body.file_id, position=position))
    return Envelope(data=service.my_product(session, settings, product))


@router.put("/me/products/{product_id}/images/order")
def order_product_images(
    product_id: RowId,
    body: schemas.ImageOrder,
    user: CurrentUser,
    session: Write,
    settings: SettingsDep,
) -> Envelope[schemas.MyProductOut]:
    business = _seller(session, user)
    product = service.own_product(session, business, product_id)
    images = {
        image.id: image for image, _ in service.images_of(session, [product.id]).get(product.id, [])
    }
    if sorted(body.image_ids) != sorted(images):
        raise invalid("image_ids", "Harus berisi semua foto produk ini, masing-masing sekali")
    for position, image_id in enumerate(body.image_ids):
        images[image_id].position = position
    return Envelope(data=service.my_product(session, settings, product))


@router.delete("/me/products/{product_id}/images/{image_id}")
def delete_product_image(
    product_id: RowId,
    image_id: RowId,
    user: CurrentUser,
    session: Write,
    settings: SettingsDep,
) -> Envelope[schemas.MyProductOut]:
    business = _seller(session, user)
    product = service.own_product(session, business, product_id)
    image = session.get(ProductImage, image_id)
    if image is not None:  # already gone: a retried delete
        if image.product_id != product.id:
            raise not_found("Foto tidak ditemukan")
        session.delete(image)  # the orphaned file is removed by the cleanup job
    return Envelope(data=service.my_product(session, settings, product))


# Admin.


@router.get("/admin/categories")
def admin_list_categories(_: Verifier, session: Db) -> Envelope[list[schemas.CategoryOut]]:
    return Envelope(data=_categories(session))


def _require_free_name(session: Session, name: str, own_id: int | None = None) -> None:
    other = session.scalar(
        select(Category.id).where(func.lower(Category.name) == name.lower(), Category.id != own_id)
    )
    if other is not None:
        raise conflict("Nama kategori sudah dipakai")


@router.post("/admin/categories", status_code=201)
def create_category(
    body: schemas.CategoryInput, admin: Verifier, session: Write, ip: ClientIp
) -> Envelope[schemas.CategoryOut]:
    _require_free_name(session, body.name)
    category = Category(name=body.name, slug=service.unique_slug(session, Category, body.name))
    session.add(category)
    session.flush()
    audit(session, admin.user_id, "category.created", f"category:{category.id}", ip=ip)
    return Envelope(data=schemas.CategoryOut.model_validate(category))


@router.patch("/admin/categories/{category_id}")
def update_category(
    category_id: RowId,
    body: schemas.CategoryInput,
    admin: Verifier,
    session: Write,
    ip: ClientIp,
) -> Envelope[schemas.CategoryOut]:
    category = _category(session, category_id)
    if category.name != body.name:
        _require_free_name(session, body.name, category.id)
        detail = {"old": category.name, "new": body.name}
        category.name = body.name  # the slug stays so shared filter links keep working
        audit(session, admin.user_id, "category.renamed", f"category:{category.id}", detail, ip)
    return Envelope(data=schemas.CategoryOut.model_validate(category))


@router.delete("/admin/categories/{category_id}")
def delete_category(
    category_id: RowId, admin: Verifier, session: Write, ip: ClientIp
) -> Envelope[Ok]:
    category = _category(session, category_id)
    in_use = session.scalar(
        select(Product.id).where(Product.category_id == category.id).limit(1)
    ) or session.scalar(select(Business.id).where(Business.category_id == category.id).limit(1))
    if in_use:
        raise conflict("Kategori masih dipakai produk atau usaha", "IN_USE")
    audit(
        session,
        admin.user_id,
        "category.deleted",
        f"category:{category.id}",
        {"name": category.name},
        ip,
    )
    session.delete(category)
    return Envelope(data=Ok())


@router.get("/admin/products")
def admin_list_products(
    _: Verifier,
    session: Db,
    settings: SettingsDep,
    paging: Paging,
    q: Search = None,
    status: ProductStatus | None = None,
    business_id: Annotated[int | None, Query(ge=1, le=2**62)] = None,
    taken_down: bool | None = None,
) -> Page[schemas.AdminProductOut]:
    statement = select(Product).where(Product.deleted_at.is_(None))
    if q:
        statement = statement.where(Product.name.icontains(q, autoescape=True))
    if status:
        statement = statement.where(Product.status == status)
    if business_id:
        statement = statement.where(Product.business_id == business_id)
    if taken_down is not None:
        column = Product.taken_down_at
        statement = statement.where(column.is_not(None) if taken_down else column.is_(None))
    rows, meta = paginate(
        session, statement.order_by(Product.created_at.desc(), Product.id.desc()), paging
    )
    return Page(data=service.admin_products(session, settings, rows), meta=meta)


@router.get("/admin/products/{product_id}")
def admin_get_product(
    product_id: RowId, _: Verifier, session: Db, settings: SettingsDep
) -> Envelope[schemas.AdminProductOut]:
    product = _any_product(session, product_id)
    return Envelope(data=service.admin_products(session, settings, [product])[0])


@router.post("/admin/products/{product_id}/takedown")
def takedown_product(
    product_id: RowId,
    body: schemas.TakedownInput,
    admin: Verifier,
    session: Write,
    settings: SettingsDep,
    ip: ClientIp,
) -> Envelope[schemas.AdminProductOut]:
    product = _any_product(session, product_id)
    changed = session.scalar(
        update(Product)
        .where(Product.id == product.id, Product.taken_down_at.is_(None))
        .values(taken_down_at=now_utc(), taken_down_reason=body.reason)
        .returning(Product.id)
    )
    if changed is not None:
        detail = {"reason": body.reason}
        audit(session, admin.user_id, "product.taken_down", f"product:{product.id}", detail, ip)
    return Envelope(data=service.admin_product(session, settings, product))


@router.post("/admin/products/{product_id}/restore")
def restore_product(
    product_id: RowId,
    admin: Verifier,
    session: Write,
    settings: SettingsDep,
    ip: ClientIp,
) -> Envelope[schemas.AdminProductOut]:
    product = _any_product(session, product_id)
    changed = session.scalar(
        update(Product)
        .where(Product.id == product.id, Product.taken_down_at.is_not(None))
        .values(taken_down_at=None, taken_down_reason=None)
        .returning(Product.id)
    )
    if changed is not None:
        audit(session, admin.user_id, "product.restored", f"product:{product.id}", ip=ip)
    return Envelope(data=service.admin_product(session, settings, product))


@router.post("/admin/products/{product_id}/verify-halal")
def verify_product_halal(
    product_id: RowId,
    body: schemas.VerifyHalalInput,
    admin: Verifier,
    session: Write,
    settings: SettingsDep,
    ip: ClientIp,
) -> Envelope[schemas.AdminProductOut]:
    product = _any_product(session, product_id)
    if body.verified and product.halal_cert_no is None:
        raise conflict("Produk belum punya nomor sertifikat halal")
    if body.verified != (product.halal_verified_at is not None):
        product.halal_verified_at = now_utc() if body.verified else None
        detail = {"certificate": product.halal_cert_no, "reason": body.reason}
        action = "product.halal_verified" if body.verified else "product.halal_unverified"
        audit(session, admin.user_id, action, f"product:{product.id}", detail, ip)
    return Envelope(data=service.admin_product(session, settings, product))
