"""The fake telco backend: CRM and billing routes over the seed data.

Run: uv run uvicorn fake_telco.app:app --port 8001 --reload
"""

from typing import Annotated

from fastapi import FastAPI, HTTPException, Query

from fake_telco.data import load_seed
from fake_telco.models import Bill, Customer, CustomerRecord

app = FastAPI(title="fake-telco")


def _record(customer_id: str) -> CustomerRecord:
    record = load_seed().get(customer_id)
    if record is None:
        raise HTTPException(status_code=404, detail=f"Customer {customer_id} not found")
    return record


@app.get("/crm/customers/{customer_id}")
def get_customer(customer_id: str) -> Customer:
    return _record(customer_id).profile


@app.get("/billing/customers/{customer_id}/bills")
def get_bills(
    customer_id: str,
    months: Annotated[int, Query(ge=1, le=6, description="How many recent bills to return.")] = 2,
) -> list[Bill]:
    """Return the customer's most recent issued bills, newest first."""
    bills = sorted(_record(customer_id).bills, key=lambda bill: bill.period, reverse=True)
    return bills[:months]
