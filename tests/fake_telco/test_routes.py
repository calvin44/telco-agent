import pytest
from fastapi.testclient import TestClient

from fake_telco.app import app
from telco_agent.main import app as agent_app

client = TestClient(app)


def test_get_customer() -> None:
    response = client.get("/crm/customers/C002")
    assert response.status_code == 200
    assert response.json() == {
        "customer_id": "C002",
        "name": "Sarah Mitchell",
        "phone": "+6281200000002",
        "plan": {"name": "Flex 30GB", "monthly_price_idr": 150000},
        "status": "active",
    }


@pytest.mark.parametrize("path", ["/crm/customers/C999", "/billing/customers/C999/bills"])
def test_unknown_customer_is_404(path: str) -> None:
    response = client.get(path)
    assert response.status_code == 404
    assert response.json() == {"detail": "Customer C999 not found"}


def test_bills_default_to_two_newest_first() -> None:
    bills = client.get("/billing/customers/C001/bills").json()
    assert [b["period"] for b in bills] == ["2026-11", "2026-10"]


@pytest.mark.parametrize(
    ("months", "periods"),
    [
        (1, ["2026-11"]),
        (3, ["2026-11", "2026-10", "2026-09"]),
        (6, ["2026-11", "2026-10", "2026-09"]),  # only 3 issued: all of them
    ],
)
def test_bills_months_limit(months: int, periods: list[str]) -> None:
    response = client.get("/billing/customers/C001/bills", params={"months": months})
    assert response.status_code == 200
    assert [b["period"] for b in response.json()] == periods


@pytest.mark.parametrize("months", ["0", "7", "-1", "abc"])
def test_bills_months_out_of_range_is_422(months: str) -> None:
    response = client.get("/billing/customers/C001/bills", params={"months": months})
    assert response.status_code == 422


def test_agent_app_does_not_expose_backend_routes() -> None:
    paths = [getattr(route, "path", "") for route in agent_app.routes]
    assert not [p for p in paths if p.startswith(("/crm", "/billing"))]
