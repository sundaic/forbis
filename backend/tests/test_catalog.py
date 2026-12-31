import io
from typing import Any

from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from app.core import app_settings
from app.core.db import write_session
from app.core.enums import BusinessStatus, ProductStatus, Role
from app.core.time import now_utc
from app.models import AuditLog, Business, Product, User
from tests.factories import auth, make_business, make_category, make_product, make_user

API = "/api/v1"


def seller(engine: Engine, **values: Any) -> tuple[User, Business, dict[str, str]]:
    user = make_user(engine)
    business = make_business(engine, user, **values)
    return user, business, auth(engine, user)


def verifier(engine: Engine) -> dict[str, str]:
    return auth(engine, make_user(engine, Role.VERIFIKATOR))


def upload(client: TestClient, headers: dict[str, str], kind: str = "produk") -> int:
    buffer = io.BytesIO()
    Image.new("RGB", (8, 8), "green").save(buffer, "PNG")
    response = client.post(
        f"{API}/files",
        headers=headers,
        data={"kind": kind},
        files={"file": ("a.png", buffer.getvalue(), "image/png")},
    )
    assert response.status_code == 201, response.text
    file_id: int = response.json()["data"]["file_id"]
    return file_id


def new_product(
    client: TestClient, headers: dict[str, str], category_id: int, **values: Any
) -> Any:
    body = {
        "kind": "produk",
        "name": "Keripik Tempe",
        "category_id": category_id,
        "price": 15_000,
        "status": "aktif",
        **values,
    }
    return client.post(f"{API}/me/products", headers=headers, json=body)


def public_ids(client: TestClient, **params: Any) -> list[int]:
    response = client.get(f"{API}/products", params=params)
    assert response.status_code == 200, response.text
    return [item["id"] for item in response.json()["data"]]


def test_published_product_appears_publicly_without_private_data(
    client: TestClient, engine: Engine
) -> None:
    _, business, headers = seller(
        engine, nib=None, pesantren="Ponpes Rahasia", alumni_verified_at=now_utc()
    )
    category = make_category(engine)
    created = new_product(client, headers, category.id, halal_cert_no="ID-123")
    assert created.status_code == 201, created.text
    product = created.json()["data"]
    client.post(
        f"{API}/me/products/{product['id']}/images",
        headers=headers,
        json={"file_id": upload(client, headers)},
    )

    listed = client.get(f"{API}/products").json()
    assert listed["meta"] == {"next_cursor": None}
    card = listed["data"][0]
    assert card["id"] == product["id"]
    assert card["orderable"] is True
    assert card["image_url"].startswith("http://localhost:5173/media/produk/")
    # Unverified halal numbers give no label; missing NIB is labelled.
    assert card["labels"] == ["Alumni Terverifikasi", "Dalam Proses Legalisasi"]

    detail = client.get(f"{API}/products/{product['slug']}")
    shop = client.get(f"{API}/businesses/{business.slug}")
    assert detail.status_code == shop.status_code == 200
    assert detail.json()["data"]["business"]["whatsapp"] == business.whatsapp
    for body in (detail.text, shop.text, client.get(f"{API}/businesses").text):
        for secret in ("Ponpes Rahasia", "1234567890", "BSI", "owner_id", "ID-123", "bank"):
            assert secret not in body.replace(business.whatsapp or "", "")


def test_halal_label_only_when_verified_and_number_change_clears_it(
    client: TestClient, engine: Engine
) -> None:
    _, _, headers = seller(engine)
    admin = verifier(engine)
    product = new_product(client, headers, make_category(engine).id).json()["data"]
    url = f"{API}/admin/products/{product['id']}/verify-halal"
    assert client.post(url, headers=admin, json={"verified": True}).status_code == 409

    mine = f"{API}/me/products/{product['id']}"
    client.patch(mine, headers=headers, json={"halal_cert_no": "ID-1"})
    assert client.post(url, headers=admin, json={"verified": True}).status_code == 200
    assert client.get(f"{API}/products").json()["data"][0]["labels"] == ["Halal"]

    same = client.patch(mine, headers=headers, json={"halal_cert_no": "ID-1", "price": 1})
    assert same.json()["data"]["halal_verified_at"] is not None
    changed = client.patch(mine, headers=headers, json={"halal_cert_no": "ID-2"})
    assert changed.json()["data"]["halal_verified_at"] is None
    assert client.get(f"{API}/products").json()["data"][0]["labels"] == []


def test_hidden_products_never_appear_k2_k8(client: TestClient, engine: Engine) -> None:
    _, business, _ = seller(engine)
    _, suspended, _ = seller(engine, status=BusinessStatus.DITANGGUHKAN)
    shown = make_product(engine, business)
    hidden = [
        make_product(engine, business, status=ProductStatus.DRAF),
        make_product(engine, business, status=ProductStatus.NONAKTIF),
        make_product(engine, business, deleted_at=now_utc()),
        make_product(engine, business, taken_down_at=now_utc(), taken_down_reason="x"),
        make_product(engine, suspended),
    ]
    assert public_ids(client) == [shown.id]
    for product in hidden:
        response = client.get(f"{API}/products/{product.slug}")
        assert response.status_code == 404
    assert client.get(f"{API}/businesses/{suspended.slug}").status_code == 404
    slugs = [item["slug"] for item in client.get(f"{API}/businesses").json()["data"]]
    assert slugs == [business.slug]


def test_sold_out_or_closed_is_visible_but_not_orderable_k3_u6_u15(
    client: TestClient, engine: Engine
) -> None:
    _, open_shop, _ = seller(engine)
    _, closed, _ = seller(engine, is_open=False)
    _, overdue, _ = seller(engine, nib=None, nib_deadline_at=now_utc().replace(year=2020))
    sold_out = make_product(engine, open_shop, available=False)
    make_product(engine, closed)
    make_product(engine, overdue)
    items = client.get(f"{API}/products").json()["data"]
    assert len(items) == 3
    assert not any(item["orderable"] for item in items)
    detail = client.get(f"{API}/products/{sold_out.slug}").json()["data"]
    assert detail["available"] is False and detail["business"]["orderable"] is True


def test_filters_and_like_wildcards_are_literal_k7(client: TestClient, engine: Engine) -> None:
    _, bandung, _ = seller(engine)
    _, bogor, _ = seller(engine, city="Bogor")
    food = make_category(engine)
    percent = make_product(engine, bandung, food, name="Diskon 100% asli", price=10_000)
    jasa = make_product(engine, bogor, name="Jasa_Desain", kind="jasa", price=90_000)
    plain = make_product(engine, bogor, name="Kurma", price=50_000)

    assert public_ids(client, q="%") == [percent.id]
    assert public_ids(client, q="_") == [jasa.id]
    assert public_ids(client, q="KURMA") == [plain.id]
    assert public_ids(client, q="tidak ada") == []
    assert public_ids(client, category=food.slug) == [percent.id]
    assert public_ids(client, city="bogor") == [plain.id, jasa.id]
    assert public_ids(client, kind="jasa") == [jasa.id]
    assert public_ids(client, min_price=20_000, max_price=60_000) == [plain.id]
    assert public_ids(client, business=bandung.slug) == [percent.id]
    for params in ({"q": "a" * 101}, {"limit": 51}, {"sort": "acak"}):
        assert client.get(f"{API}/products", params=params).status_code == 422


def test_cursor_pagination_has_no_duplicates_and_rejects_bad_cursors(
    client: TestClient, engine: Engine
) -> None:
    _, business, _ = seller(engine)
    moment = now_utc()
    cheap, tie_a, tie_b, dear = [
        make_product(engine, business, price=price, created_at=moment).id
        for price in (1000, 5000, 5000, 9000)
    ]
    expected = {
        "terbaru": [dear, tie_b, tie_a, cheap],
        "termurah": [cheap, tie_a, tie_b, dear],
        "termahal": [dear, tie_b, tie_a, cheap],
    }
    for sort, ids in expected.items():
        seen, cursor = [], None
        for _ in range(4):
            params: dict[str, Any] = {"sort": sort, "limit": 1}
            if cursor:
                params["cursor"] = cursor
            body = client.get(f"{API}/products", params=params).json()
            seen += [item["id"] for item in body["data"]]
            cursor = body["meta"]["next_cursor"]
        assert seen == ids
        assert cursor is None

    first = client.get(f"{API}/products", params={"limit": 1}).json()["meta"]["next_cursor"]
    bad = [
        {"cursor": "!!!"},
        {"cursor": "bm90LWpzb24="},
        {"cursor": "W10="},
        {"cursor": "WyJ0ZXJiYXJ1IiwxLDFd"},  # ["terbaru",1,1]
        {"cursor": first, "sort": "termurah"},
    ]
    for params in bad:
        response = client.get(f"{API}/products", params=params)
        assert response.status_code == 422, params
        assert "cursor" in response.json()["error"]["details"]


def test_public_config_reflects_settings_even_in_maintenance(
    client: TestClient, engine: Engine
) -> None:
    with write_session(engine) as session:
        app_settings.put(session, "maintenance_mode", True, None)
        app_settings.put(session, "payments_enabled", False, None)
    data = client.get(f"{API}/public/config").json()["data"]
    assert data["maintenance"] is True and data["payments_enabled"] is False
    assert data["sandbox"] is True and data["infaq_rate_bps"] == 500


def test_only_an_active_seller_writes_and_suspended_reads(
    client: TestClient, engine: Engine
) -> None:
    category = make_category(engine)
    buyer = auth(engine, make_user(engine))
    _, business, headers = seller(engine, status=BusinessStatus.DITANGGUHKAN)
    product = make_product(engine, business, category)

    assert client.get(f"{API}/me/products").status_code == 401
    assert client.get(f"{API}/me/products", headers=buyer).status_code == 403
    assert new_product(client, buyer, category.id).status_code == 403
    assert client.get(f"{API}/me/products", headers=headers).json()["meta"]["total"] == 1
    mine = f"{API}/me/products/{product.id}"
    assert client.get(mine, headers=headers).status_code == 200
    assert new_product(client, headers, category.id).status_code == 403
    assert client.patch(mine, headers=headers, json={"price": 1}).status_code == 403
    assert client.delete(mine, headers=headers).status_code == 403


def test_other_sellers_product_is_404_s7(client: TestClient, engine: Engine) -> None:
    _, owner_business, owner = seller(engine)
    _, _, stranger = seller(engine)
    product = make_product(engine, owner_business)
    image = client.post(
        f"{API}/me/products/{product.id}/images",
        headers=owner,
        json={"file_id": upload(client, owner)},
    ).json()["data"]["images"][0]
    mine = f"{API}/me/products/{product.id}"
    file_id = upload(client, stranger)
    calls = [
        ("get", mine, None),
        ("patch", mine, {"price": 1}),
        ("delete", mine, None),
        ("post", f"{mine}/duplicate", None),
        ("post", f"{mine}/images", {"file_id": file_id}),
        ("put", f"{mine}/images/order", {"image_ids": [image["id"]]}),
        ("delete", f"{mine}/images/{image['id']}", None),
    ]
    for method, url, body in calls:
        response = client.request(method, url, headers=stranger, json=body)
        assert response.status_code == 404, (method, url, response.text)

    # An image of another product cannot be removed through one's own product.
    own = make_product(engine, seller(engine)[1])
    other_owner = auth_of(engine, own)
    url = f"{API}/me/products/{own.id}/images/{image['id']}"
    assert client.delete(url, headers=other_owner).status_code == 404


def auth_of(engine: Engine, product: Product) -> dict[str, str]:
    with Session(engine) as session:
        business = session.get_one(Business, product.business_id)
        return auth(engine, session.get_one(User, business.owner_id))


def test_create_validates_input_and_generates_unique_slugs_k6(
    client: TestClient, engine: Engine
) -> None:
    _, _, headers = seller(engine)
    category = make_category(engine).id
    script = "<script>alert(1)</script>"
    first = new_product(client, headers, category, description=script).json()["data"]
    second = new_product(client, headers, category).json()["data"]
    assert [first["slug"], second["slug"]] == ["keripik-tempe", "keripik-tempe-2"]
    assert first["description"] == script
    assert new_product(client, headers, category, name="!!").json()["data"]["slug"] == "item"

    for values in (
        {"category_id": 999},
        {"price": -1},
        {"name": "a"},
        {"kind": "hewan"},
        {"slug": "pilihan-sendiri"},
    ):
        body: dict[str, Any] = {"category_id": category, **values}
        response = new_product(client, headers, **body)
        assert response.status_code == 422, values
    url = f"{API}/me/products/{first['id']}"
    assert client.patch(url, headers=headers, json={"name": None}).status_code == 422
    renamed = client.patch(url, headers=headers, json={"name": "Baru"}).json()["data"]
    assert renamed["slug"] == "keripik-tempe" and renamed["price"] == 15_000


def test_active_product_limit(client: TestClient, engine: Engine) -> None:
    _, business, headers = seller(engine)
    category = make_category(engine)
    with write_session(engine) as session:
        session.add_all(
            Product(
                business_id=business.id,
                category_id=category.id,
                kind="produk",
                name=f"P{number}",
                slug=f"p-{number}",
                price=1000,
                status=ProductStatus.AKTIF,
            )
            for number in range(100)
        )
    assert new_product(client, headers, category.id).status_code == 409
    draft = new_product(client, headers, category.id, status="draf")
    assert draft.status_code == 201
    url = f"{API}/me/products/{draft.json()['data']['id']}"
    assert client.patch(url, headers=headers, json={"status": "aktif"}).status_code == 409


def test_delete_is_soft_and_retryable_and_duplicate_is_a_draft(
    client: TestClient, engine: Engine
) -> None:
    _, business, headers = seller(engine)
    product = make_product(
        engine, business, halal_cert_no="ID-9", halal_verified_at=now_utc(), name="Madu"
    )
    copy = client.post(f"{API}/me/products/{product.id}/duplicate", headers=headers)
    assert copy.status_code == 201
    data = copy.json()["data"]
    assert data["name"] == "Madu (salinan)" and data["slug"] == "madu-salinan"
    assert data["status"] == "draf" and data["halal_verified_at"] is None

    url = f"{API}/me/products/{product.id}"
    assert client.delete(url, headers=headers).status_code == 200
    assert client.delete(url, headers=headers).status_code == 200
    assert client.get(url, headers=headers).status_code == 404
    assert public_ids(client) == []
    with Session(engine) as session:
        assert session.get_one(Product, product.id).deleted_at is not None


def test_images_limit_ownership_order_and_delete(client: TestClient, engine: Engine) -> None:
    _, business, headers = seller(engine)
    product = make_product(engine, business)
    other = make_product(engine, business)
    url = f"{API}/me/products/{product.id}/images"
    file_ids = [upload(client, headers) for _ in range(5)]
    for file_id in file_ids:
        assert client.post(url, headers=headers, json={"file_id": file_id}).status_code == 200
    again = client.post(url, headers=headers, json={"file_id": file_ids[0]})
    assert again.status_code == 200 and len(again.json()["data"]["images"]) == 5
    sixth = client.post(url, headers=headers, json={"file_id": upload(client, headers)})
    assert sixth.status_code == 409

    elsewhere = f"{API}/me/products/{other.id}/images"
    _, _, stranger = seller(engine)
    for file_id in (file_ids[0], upload(client, stranger), upload(client, headers, "logo")):
        response = client.post(elsewhere, headers=headers, json={"file_id": file_id})
        assert response.status_code == 422

    ids = [image["id"] for image in again.json()["data"]["images"]]
    partial = client.put(f"{url}/order", headers=headers, json={"image_ids": ids[:2]})
    assert partial.status_code == 422
    ordered = client.put(f"{url}/order", headers=headers, json={"image_ids": ids[::-1]})
    assert [image["id"] for image in ordered.json()["data"]["images"]] == ids[::-1]
    detail = client.get(f"{API}/products/{product.slug}").json()["data"]
    assert detail["image_urls"][0] == ordered.json()["data"]["images"][0]["url"]

    for _ in range(2):
        removed = client.delete(f"{url}/{ids[0]}", headers=headers)
        assert removed.status_code == 200 and len(removed.json()["data"]["images"]) == 4


def test_takedown_hides_blocks_reactivation_and_restore_k4(
    client: TestClient, engine: Engine
) -> None:
    _, business, headers = seller(engine)
    product = make_product(engine, business)
    admin = verifier(engine)
    base = f"{API}/admin/products/{product.id}"
    finance = auth(engine, make_user(engine, Role.KEUANGAN))
    for who in (headers, finance):
        response = client.post(f"{base}/takedown", headers=who, json={"reason": "terlarang"})
        assert response.status_code == 403
    assert client.post(f"{base}/takedown", headers=admin, json={}).status_code == 422

    for _ in range(2):
        taken = client.post(f"{base}/takedown", headers=admin, json={"reason": "terlarang"})
        assert taken.status_code == 200
    assert public_ids(client) == []
    mine = f"{API}/me/products/{product.id}"
    assert client.get(mine, headers=headers).json()["data"]["taken_down_reason"] == "terlarang"
    client.patch(mine, headers=headers, json={"status": "nonaktif"})
    blocked = client.patch(mine, headers=headers, json={"status": "aktif"})
    assert blocked.status_code == 409 and "terlarang" in blocked.json()["error"]["message"]
    assert client.post(f"{mine}/duplicate", headers=headers).status_code == 409
    listed = client.get(f"{API}/admin/products", headers=admin, params={"taken_down": True})
    assert [item["business"]["slug"] for item in listed.json()["data"]] == [business.slug]
    assert client.get(base, headers=admin).status_code == 200

    assert client.post(f"{base}/restore", headers=admin).status_code == 200
    assert client.patch(mine, headers=headers, json={"status": "aktif"}).status_code == 200
    assert public_ids(client) == [product.id]
    with Session(engine) as session:
        actions = session.scalars(select(AuditLog.action).order_by(AuditLog.id)).all()
    assert actions == ["product.taken_down", "product.restored"]


def test_category_admin_and_in_use(client: TestClient, engine: Engine) -> None:
    admin = verifier(engine)
    url = f"{API}/admin/categories"
    buyer = auth(engine, make_user(engine))
    assert client.post(url, headers=buyer, json={"name": "Makanan"}).status_code == 403
    assert client.get(url, headers=buyer).status_code == 403

    created = client.post(url, headers=admin, json={"name": "Makanan Halal"})
    assert created.status_code == 201
    category = created.json()["data"]
    assert category["slug"] == "makanan-halal"
    assert client.post(url, headers=admin, json={"name": "makanan halal"}).status_code == 409
    one = f"{url}/{category['id']}"
    renamed = client.patch(one, headers=admin, json={"name": "Kuliner"})
    assert renamed.json()["data"] == {**category, "name": "Kuliner"}
    assert client.get(f"{API}/categories").json()["data"] == [renamed.json()["data"]]

    used = make_category(engine)
    make_product(engine, seller(engine)[1], used, deleted_at=now_utc())
    blocked = client.delete(f"{url}/{used.id}", headers=admin)
    assert blocked.status_code == 409 and blocked.json()["error"]["code"] == "IN_USE"
    by_business = make_category(engine)
    seller(engine, category_id=by_business.id)
    assert client.delete(f"{url}/{by_business.id}", headers=admin).status_code == 409
    assert client.delete(one, headers=admin).status_code == 200
    assert client.delete(one, headers=admin).status_code == 404
