"""Load and validate the seed data shipped with the fake backend."""

from functools import lru_cache
from importlib.resources import files

from pydantic import TypeAdapter

from fake_telco.models import CustomerRecord

_RECORDS = TypeAdapter(list[CustomerRecord])


@lru_cache
def load_seed() -> dict[str, CustomerRecord]:
    """Return all customer records keyed by customer_id (validated once, cached)."""
    raw = files("fake_telco").joinpath("seed.json").read_text(encoding="utf-8")
    records = _RECORDS.validate_json(raw)
    by_id = {record.profile.customer_id: record for record in records}
    if len(by_id) != len(records):
        raise ValueError("seed.json contains duplicate customer_id values")
    return by_id
