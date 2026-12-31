"""Demo sellers and products for local development. Photo licences: backend/demo/CREDITS.md."""

import json
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.business import service as business_service
from app.catalog import service as catalog_service
from app.core import files, legal
from app.core.config import BACKEND_DIR, Settings
from app.core.enums import BusinessStatus, FileKind, ProductStatus
from app.core.time import now_utc
from app.models import Business, Category, Product, ProductImage, User, UserConsent

DEMO_DIR = BACKEND_DIR / "demo"
BUYER_EMAIL = "pembeli@forbis.test"


def _user(session: Session, settings: Settings, email: str, name: str) -> User:
    user = User(name=name, email=email, phone="+6280000000000", email_verified_at=now_utc())
    session.add(user)
    session.flush()
    for document, version in legal.current_versions(settings).items():
        session.add(UserConsent(user_id=user.id, document=document, version=version, ip="cli"))
    return user


def _image(session: Session, settings: Settings, owner: User, kind: FileKind, name: str) -> int:
    data = (DEMO_DIR / "images" / name).read_bytes()
    return files.save_upload(session, settings, owner.id, kind, data).id


def seed_demo(session: Session, settings: Settings) -> int:
    """Adds the demo accounts that do not exist yet; returns the number of products added."""
    if settings.env != "local":
        raise SystemExit("seed-demo hanya untuk ENV=local")
    if session.scalar(select(User.id).where(User.email == BUYER_EMAIL)) is None:
        _user(session, settings, BUYER_EMAIL, "Pembeli Demo")
    categories = {row.name: row.id for row in session.scalars(select(Category))}
    sellers = json.loads((DEMO_DIR / "data.json").read_text(encoding="utf-8"))
    added = 0
    for number, seller in enumerate(sellers, start=1):
        email = f"penjual.{seller['key']}@forbis.test"
        if session.scalar(select(User.id).where(User.email == email)) is not None:
            continue
        owner = _user(session, settings, email, f"Penjual {seller['name']}")
        now = now_utc()
        business = Business(
            owner_id=owner.id,
            status=BusinessStatus.AKTIF,
            category_id=categories[seller["category"]],
            name=seller["name"],
            slug=business_service.unique_slug(session, seller["name"]),
            logo_file_id=_image(session, settings, owner, FileKind.LOGO, seller["logo"]),
            whatsapp=f"+628000000000{number}",
            bank_account=f"000000000{number}",
            bank_holder=owner.name,
            # Obviously fake, 13 digits.
            nib=f"000000000000{number}",
            nib_verified_at=now,
            submitted_at=now,
            approved_at=now,
            alumni_verified_at=now,
            **{
                key: seller[key]
                for key in (
                    "description",
                    "city",
                    "service_area",
                    "open_hours",
                    "bank_name",
                    "pesantren",
                )
            },
        )
        session.add(business)
        session.flush()
        for item in seller["products"]:
            product = Product(
                business_id=business.id,
                category_id=categories[item["category"]],
                slug=catalog_service.unique_slug(session, Product, item["name"]),
                status=ProductStatus.AKTIF,
                # Spread over past days so "terbaru" mixes sellers instead of listing one by one.
                created_at=now - timedelta(hours=added * 37 % 240),
                **{
                    key: item[key]
                    for key in ("name", "kind", "price", "price_is_from", "description")
                },
            )
            session.add(product)
            session.flush()
            for position, name in enumerate(item["images"], start=1):
                file_id = _image(session, settings, owner, FileKind.PRODUK, name)
                session.add(ProductImage(product_id=product.id, file_id=file_id, position=position))
            added += 1
    return added
