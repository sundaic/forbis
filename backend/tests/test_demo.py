"""`seed-demo`: local only, safe to run twice."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session

from app import cli
from app.core.config import get_settings
from app.models import Business, Product, ProductImage, StoredFile


def counts(engine: Engine) -> list[int]:
    with Session(engine) as session:
        return [
            session.scalar(select(func.count()).select_from(model)) or 0
            for model in (Business, Product, ProductImage, StoredFile)
        ]


def test_seed_demo_refuses_outside_local_and_is_idempotent(
    engine: Engine, client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ENV", "staging")
    get_settings.cache_clear()
    with pytest.raises(SystemExit):
        cli.main(["seed-demo"])
    assert counts(engine) == [0, 0, 0, 0]

    monkeypatch.setenv("ENV", "local")
    get_settings.cache_clear()
    cli.main(["seed-demo"])
    first = counts(engine)
    cli.main(["seed-demo"])
    assert counts(engine) == first

    products = client.get("/api/v1/products", params={"limit": 50}).json()["data"]
    assert len(products) == first[1] >= 24
    assert all(item["orderable"] and item["image_url"] for item in products)
    assert len({item["category"]["slug"] for item in products}) == 5
