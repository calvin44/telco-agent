"""Typed HTTP client for the telco CRM and billing backend.

These models are the agent's view of the backend's API contract. They are deliberately
separate from the fake backend's own models: the agent never imports `fake_telco`, so a real
backend can replace it by changing `telco_backend_base_url`.

Callers must pass a customer_id taken from the verified session, never one supplied by the model.
"""

from datetime import date
from types import TracebackType
from typing import Literal, Self
from urllib.parse import quote

import httpx2
from pydantic import BaseModel, TypeAdapter, ValidationError

from telco_agent.config import get_settings

Category = Literal["base_plan", "data_overage", "roaming", "vas", "discount"]

MIN_MONTHS = 1
MAX_MONTHS = 6
DEFAULT_TIMEOUT_SECONDS = 5.0


class Plan(BaseModel):
    name: str
    monthly_price_idr: int


class Customer(BaseModel):
    customer_id: str
    name: str
    phone: str
    plan: Plan
    status: Literal["active", "suspended", "terminated"]


class LineItem(BaseModel):
    category: Category
    description: str
    amount_idr: int


class Bill(BaseModel):
    bill_id: str
    period: str
    issued_date: date
    line_items: list[LineItem]
    total_idr: int


_BILLS = TypeAdapter(list[Bill])


def _segment(value: str) -> str:
    """Percent-encode a value for use as one URL path segment (no `/`, `..` tricks)."""
    return quote(value, safe="")


class TelcoBackendError(Exception):
    """The backend could not be reached, failed, or returned an unexpected response."""


class CustomerNotFoundError(TelcoBackendError):
    """The backend has no customer with this id."""

    def __init__(self, customer_id: str) -> None:
        super().__init__(f"Customer {customer_id} not found")
        self.customer_id = customer_id


class TelcoBackendClient:
    """Client for the CRM (`/crm/...`) and billing (`/billing/...`) routes.

    Pass `http` to supply your own `httpx2.Client` (tests pass a FastAPI `TestClient`);
    otherwise one is created for `base_url` (default: `Settings.telco_backend_base_url`).
    """

    def __init__(self, base_url: str | None = None, *, http: httpx2.Client | None = None) -> None:
        if http is None:
            http = httpx2.Client(
                base_url=base_url or get_settings().telco_backend_base_url,
                timeout=DEFAULT_TIMEOUT_SECONDS,
            )
        self._http = http

    def get_customer(self, customer_id: str) -> Customer:
        response = self._get(f"/crm/customers/{_segment(customer_id)}", customer_id)
        try:
            return Customer.model_validate_json(response.content)
        except ValidationError as e:
            raise TelcoBackendError(f"Unexpected customer response: {e}") from e

    def get_bills(self, customer_id: str, months: int = 2) -> list[Bill]:
        """Return up to `months` most recent issued bills, newest first."""
        if not MIN_MONTHS <= months <= MAX_MONTHS:
            raise ValueError(f"months must be between {MIN_MONTHS} and {MAX_MONTHS}")
        response = self._get(
            f"/billing/customers/{_segment(customer_id)}/bills",
            customer_id,
            params={"months": months},
        )
        try:
            return _BILLS.validate_json(response.content)
        except ValidationError as e:
            raise TelcoBackendError(f"Unexpected bills response: {e}") from e

    def _get(
        self, path: str, customer_id: str, params: dict[str, int] | None = None
    ) -> httpx2.Response:
        try:
            response = self._http.get(path, params=params)
        except httpx2.HTTPError as e:
            raise TelcoBackendError(f"Telco backend request failed: {type(e).__name__}") from e
        if response.status_code == 404:
            raise CustomerNotFoundError(customer_id)
        if response.is_error:
            raise TelcoBackendError(
                f"Telco backend returned HTTP {response.status_code} for {path}"
            )
        return response

    def close(self) -> None:
        self._http.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.close()
