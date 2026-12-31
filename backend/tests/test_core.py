"""Money and state invariants of the shared core."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import Engine, select, text
from sqlalchemy.exc import IntegrityError

from app.core.db import write_session
from app.core.enums import Account, OrderStatus, RefundFault
from app.core.errors import AppError
from app.core.ratelimit import hit
from app.core.time import add_months_wib, add_working_days_wib, now_utc
from app.ledger import service as ledger
from app.models import LedgerEntry, Order, Payment, Payout
from app.order import state
from tests import factories as f


def paid(engine: Engine, status: OrderStatus = OrderStatus.DIKIRIM) -> tuple[Order, Payment]:
    seller, buyer = f.make_user(engine), f.make_user(engine)
    business = f.make_business(engine, seller)
    return f.make_paid_order(engine, buyer, business, f.make_product(engine, business), status)


def balances(engine: Engine) -> dict[str, int]:
    with write_session(engine) as session:
        return {account.value: ledger.balance(session, account) for account in Account}


def test_completion_splits_the_money_and_is_recorded_once(engine: Engine) -> None:
    order, _ = paid(engine)

    with write_session(engine) as session:
        row = session.get_one(Order, order.id)
        state.complete_order(session, row, actor_id=None)
        ledger.complete(session, row)

    assert balances(engine) == {"titipan": 0, "penjual": 105_000, "infaq": 5_000, "platform": 0}


@pytest.mark.parametrize(
    ("fault", "seller", "platform"),
    [(RefundFault.SELLER, -2_537, 0), (RefundFault.PLATFORM, 0, -2_537)],
)
def test_refund_charges_the_shortfall_to_the_party_at_fault(
    engine: Engine, fault: RefundFault, seller: int, platform: int
) -> None:
    order, payment = paid(engine, OrderStatus.KOMPLAIN)

    with write_session(engine) as session:
        refund = ledger.open_refund(session, session.get_one(Payment, payment.id), fault)
        refund.bank_fee = 2_500
        ledger.refund_sent(session, refund, order.business_id)

    assert balances(engine) == {
        "titipan": 0,
        "penjual": seller,
        "infaq": 0,
        "platform": platform,
    }


def test_payout_and_failed_payout_cancel_out(engine: Engine) -> None:
    order, _ = paid(engine)
    admin = f.make_user(engine)

    with write_session(engine) as session:
        state.complete_order(session, session.get_one(Order, order.id), actor_id=None)
        payout = Payout(
            business_id=order.business_id,
            amount=100_000,
            bank_fee=2_500,
            bank_snapshot={},
            admin_id=admin.id,
        )
        session.add(payout)
        session.flush()
        ledger.payout(session, payout)
        ledger.payout_reversal(session, payout)

    assert balances(engine)["penjual"] == 105_000


@pytest.mark.parametrize(
    "statement", ["UPDATE ledger_entries SET amount=0", "DELETE FROM order_events"]
)
def test_history_is_append_only(engine: Engine, statement: str) -> None:
    paid(engine)

    with pytest.raises(IntegrityError, match="append-only"), write_session(engine) as session:
        session.execute(text(statement))

    with write_session(engine) as session:
        assert session.scalars(select(LedgerEntry)).first() is not None


def test_illegal_and_lost_transitions_raise_conflict(engine: Engine) -> None:
    seller, buyer = f.make_user(engine), f.make_user(engine)
    business = f.make_business(engine, seller)
    order = f.make_order(engine, buyer, business, f.make_product(engine, business))

    with pytest.raises(AppError), write_session(engine) as session:
        state.transition(
            session, session.get_one(Order, order.id), OrderStatus.SELESAI, actor_id=None
        )

    with write_session(engine) as session:
        stale = session.get_one(Order, order.id)
        session.expunge(stale)
    with write_session(engine) as session:
        state.transition(
            session, session.get_one(Order, order.id), OrderStatus.BATAL, actor_id=None
        )
    with pytest.raises(AppError), write_session(engine) as session:
        state.transition(session, stale, OrderStatus.DITAWARKAN, actor_id=None)


def test_rate_limit_blocks_after_the_limit(engine: Engine) -> None:
    for _ in range(2):
        hit(engine, "k", 2, 60)

    with pytest.raises(AppError) as error:
        hit(engine, "k", 2, 60)

    assert error.value.status == 429
    assert error.value.headers and "Retry-After" in error.value.headers


def test_calendar_helpers_follow_jakarta() -> None:
    # 31 August 2026 20:00 UTC is already 1 September in Jakarta.
    value = datetime(2026, 8, 31, 20, 0, tzinfo=UTC)

    assert add_months_wib(value, 6) == datetime(2027, 3, 1, 16, 59, 59, tzinfo=UTC)
    friday = datetime(2026, 1, 2, 3, 0, tzinfo=UTC)
    assert add_working_days_wib(friday, 1) == datetime(2026, 1, 5, 16, 59, 59, tzinfo=UTC)
    assert add_working_days_wib(friday, 1, ["2026-01-05"]).date().isoformat() == "2026-01-06"
    assert now_utc() - value > timedelta(0)
