from collections import Counter

import pytest
from pydantic import ValidationError

from fake_telco.data import load_seed
from fake_telco.models import Bill, LineItem


def _by_category(bill: Bill) -> Counter[str]:
    totals: Counter[str] = Counter()
    for item in bill.line_items:
        totals[item.category] += item.amount_idr
    return totals


def _latest_two(customer_id: str) -> tuple[Bill, Bill]:
    bills = sorted(load_seed()[customer_id].bills, key=lambda b: b.period)
    return bills[-1], bills[-2]


def _changed(latest: Bill, previous: Bill) -> dict[str, int]:
    """Category -> change in amount from the previous bill to the latest one."""
    now, before = _by_category(latest), _by_category(previous)
    changes = {cat: now[cat] - before[cat] for cat in now.keys() | before.keys()}
    return {cat: delta for cat, delta in changes.items() if delta != 0}


def test_four_customers_with_unique_ids() -> None:
    seed = load_seed()
    assert sorted(seed) == ["C001", "C002", "C003", "C004"]


@pytest.mark.parametrize("customer_id", ["C001", "C002", "C003", "C004"])
def test_three_consecutive_bills_with_correct_totals(customer_id: str) -> None:
    bills = sorted(load_seed()[customer_id].bills, key=lambda b: b.period)
    assert [b.period for b in bills] == ["2026-09", "2026-10", "2026-11"]
    assert len({b.bill_id for b in bills}) == 3
    for bill in bills:
        assert bill.total_idr == sum(item.amount_idr for item in bill.line_items)
        assert all(i.amount_idr < 0 for i in bill.line_items if i.category == "discount")


def test_c001_bill_rose_because_of_data_overage() -> None:
    latest, previous = _latest_two("C001")
    assert _changed(latest, previous) == {"data_overage": 60_000}
    assert latest.total_idr - previous.total_idr == 60_000


def test_c002_bill_rose_because_of_roaming() -> None:
    latest, previous = _latest_two("C002")
    assert _changed(latest, previous) == {"roaming": 350_000}
    assert latest.total_idr - previous.total_idr == 350_000


def test_c003_bill_rose_because_promo_discount_expired() -> None:
    latest, previous = _latest_two("C003")
    assert any(i.category == "discount" for i in previous.line_items)
    assert not any(i.category == "discount" for i in latest.line_items)
    assert _changed(latest, previous) == {"discount": 50_000}
    assert latest.total_idr - previous.total_idr == 50_000


def test_c004_bill_rose_because_of_new_vas() -> None:
    latest, previous = _latest_two("C004")
    assert not any(i.category == "vas" for i in previous.line_items)
    assert _changed(latest, previous) == {"vas": 39_000}
    assert latest.total_idr - previous.total_idr == 39_000


@pytest.mark.parametrize(
    ("category", "amount"), [("discount", 1_000), ("roaming", -1_000), ("base_plan", 0)]
)
def test_line_item_sign_rules_are_enforced(category: str, amount: int) -> None:
    with pytest.raises(ValidationError):
        LineItem.model_validate({"category": category, "description": "x", "amount_idr": amount})


def test_bill_total_must_match_line_items() -> None:
    with pytest.raises(ValidationError, match="total"):
        Bill.model_validate(
            {
                "bill_id": "B-X",
                "period": "2026-11",
                "issued_date": "2026-12-01",
                "line_items": [{"category": "base_plan", "description": "x", "amount_idr": 100}],
                "total_idr": 999,
            }
        )
