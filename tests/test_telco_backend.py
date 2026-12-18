"""TelcoBackendClient against the real fake backend app, in-process (no network)."""

from collections import Counter
from collections.abc import Callable, Iterator

import httpx2
import pytest
from fastapi.testclient import TestClient

from fake_telco.app import app as fake_app
from telco_agent.telco_backend import (
    Bill,
    Customer,
    CustomerNotFoundError,
    TelcoBackendClient,
    TelcoBackendError,
)


@pytest.fixture
def backend() -> Iterator[TelcoBackendClient]:
    with TelcoBackendClient(http=TestClient(fake_app)) as client:
        yield client


def _mock_client(handler: Callable[[httpx2.Request], httpx2.Response]) -> TelcoBackendClient:
    http = httpx2.Client(base_url="http://backend.test", transport=httpx2.MockTransport(handler))
    return TelcoBackendClient(http=http)


def _by_category(bill: Bill) -> Counter[str]:
    totals: Counter[str] = Counter()
    for item in bill.line_items:
        totals[item.category] += item.amount_idr
    return totals


def test_get_customer_returns_typed_model(backend: TelcoBackendClient) -> None:
    customer = backend.get_customer("C003")
    assert isinstance(customer, Customer)
    assert customer.name == "Chen Mei Ling"
    assert customer.plan.monthly_price_idr == 150_000


def test_get_bills_returns_typed_models_newest_first(backend: TelcoBackendClient) -> None:
    bills = backend.get_bills("C001")
    assert all(isinstance(b, Bill) for b in bills)
    assert [b.period for b in bills] == ["2026-11", "2026-10"]


@pytest.mark.parametrize(
    ("customer_id", "expected_change"),
    [
        ("C001", {"data_overage": 60_000}),
        ("C002", {"roaming": 350_000}),
        ("C003", {"discount": 50_000}),  # the -50.000 promo line is gone
        ("C004", {"vas": 39_000}),
    ],
)
def test_cause_of_increase_is_visible_through_client(
    backend: TelcoBackendClient, customer_id: str, expected_change: dict[str, int]
) -> None:
    latest, previous = backend.get_bills(customer_id, months=2)
    now, before = _by_category(latest), _by_category(previous)
    changes = {c: now[c] - before[c] for c in now.keys() | before.keys() if now[c] != before[c]}
    assert changes == expected_change
    assert latest.total_idr - previous.total_idr == sum(expected_change.values())


@pytest.mark.parametrize("method", ["get_customer", "get_bills"])
def test_unknown_customer_raises_not_found(backend: TelcoBackendClient, method: str) -> None:
    with pytest.raises(CustomerNotFoundError) as exc_info:
        getattr(backend, method)("C999")
    assert exc_info.value.customer_id == "C999"


@pytest.mark.parametrize("months", [0, 7])
def test_months_out_of_range_rejected_without_request(months: int) -> None:
    calls: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        calls.append(request)
        return httpx2.Response(200, json=[])

    with pytest.raises(ValueError, match="months"):
        _mock_client(handler).get_bills("C001", months=months)
    assert calls == []


def test_customer_id_is_encoded_as_one_path_segment() -> None:
    seen: list[str] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request.url.raw_path.decode())
        return httpx2.Response(404)

    with pytest.raises(CustomerNotFoundError):
        _mock_client(handler).get_customer("C001/../../admin")
    assert seen == ["/crm/customers/C001%2F..%2F..%2Fadmin"]


def test_transport_error_raises_backend_error() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("connection refused", request=request)

    with pytest.raises(TelcoBackendError) as exc_info:
        _mock_client(handler).get_customer("C001")
    assert isinstance(exc_info.value.__cause__, httpx2.ConnectError)


def test_server_error_raises_backend_error() -> None:
    client = _mock_client(lambda request: httpx2.Response(500, json={"detail": "boom"}))
    with pytest.raises(TelcoBackendError, match="HTTP 500"):
        client.get_bills("C001")


def test_unexpected_response_shape_raises_backend_error() -> None:
    client = _mock_client(lambda request: httpx2.Response(200, json={"unexpected": True}))
    with pytest.raises(TelcoBackendError, match="Unexpected customer response"):
        client.get_customer("C001")
