"""Data models for the fake telco's CRM and billing records."""

from datetime import date
from typing import Literal, Self

from pydantic import BaseModel, Field, model_validator

Category = Literal["base_plan", "data_overage", "roaming", "vas", "discount"]
CustomerStatus = Literal["active", "suspended", "terminated"]


class Plan(BaseModel):
    name: str
    monthly_price_idr: int = Field(gt=0)


class Customer(BaseModel):
    customer_id: str
    name: str
    phone: str
    plan: Plan
    status: CustomerStatus


class LineItem(BaseModel):
    category: Category
    description: str
    amount_idr: int

    @model_validator(mode="after")
    def _check_sign(self) -> Self:
        if self.category == "discount" and self.amount_idr >= 0:
            raise ValueError("discount amounts must be negative")
        if self.category != "discount" and self.amount_idr <= 0:
            raise ValueError(f"{self.category} amounts must be positive")
        return self


class Bill(BaseModel):
    bill_id: str
    period: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$", description="Billing month, YYYY-MM.")
    issued_date: date
    line_items: list[LineItem] = Field(min_length=1)
    total_idr: int

    @model_validator(mode="after")
    def _check_total(self) -> Self:
        expected = sum(item.amount_idr for item in self.line_items)
        if self.total_idr != expected:
            raise ValueError(f"bill {self.bill_id}: total {self.total_idr} != sum {expected}")
        return self


class CustomerRecord(BaseModel):
    """One customer's profile plus their issued bills (any order in the seed file)."""

    profile: Customer
    bills: list[Bill]
