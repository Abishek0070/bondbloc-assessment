"""Receipt schema, normalization, and deterministic consistency checks."""
import json
import re
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, ValidationError

MONEY_TOLERANCE = Decimal("0.02")
HEADER_FIELDS = (
    "vendor", "date", "receipt_number", "currency", "subtotal", "tax", "discount", "total",
)
ITEM_FIELDS = ("name", "quantity", "unit_price", "amount")


class StrictModel(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", allow_inf_nan=False)


class Item(StrictModel):
    name: str | None
    quantity: float | None
    unit_price: float | None
    amount: float | None


class Receipt(StrictModel):
    vendor: str | None
    date: str | None
    receipt_number: str | None
    currency: str | None
    items: list[Item] | None
    subtotal: float | None
    tax: float | None
    discount: float | None
    total: float | None


def normalize_date(value):
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        try:
            return date.fromisoformat(value).isoformat()
        except ValueError:
            return None
    for pattern in ("%Y/%m/%d", "%d %b %Y", "%d %B %Y", "%b %d, %Y", "%B %d, %Y"):
        try:
            return datetime.strptime(value, pattern).date().isoformat()
        except ValueError:
            continue
    return None


def normalize(receipt):
    data = receipt.model_dump()
    for row in [data, *(data["items"] or [])]:
        for key, value in row.items():
            if isinstance(value, str):
                row[key] = " ".join(value.split()) or None
    if data["date"]:
        data["date"] = normalize_date(data["date"]) or data["date"]
    if data["currency"]:
        data["currency"] = data["currency"].upper()
    return data


def decimal(value):
    return Decimal(str(value))


def validate(data):
    """Report missing data and arithmetic discrepancies without changing values."""
    issues = []

    def flag(code, field, message):
        issues.append({"code": code, "field": field, "message": message})

    def compare(field, printed, computed, formula):
        if abs(decimal(printed) - computed) > MONEY_TOLERANCE:
            flag("inconsistent_amount", field, f"{formula} gives {computed}, extracted {printed}")

    for key in (*HEADER_FIELDS, "items"):
        if data[key] is None:
            flag("missing_value", key, "Missing or unreadable")
    if data["date"] and normalize_date(data["date"]) is None:
        flag("invalid_date", "date", "Invalid or ambiguous calendar date")
    if data["currency"] and not re.fullmatch(r"[A-Z]{3}", data["currency"]):
        flag("invalid_currency", "currency", "Expected a three-letter currency code")
    items = data["items"] or []
    for i, item in enumerate(items):
        for key in ITEM_FIELDS:
            if item[key] is None:
                flag("missing_value", f"items.{i}.{key}", "Missing or unreadable")
        quantity, unit_price, amount = (item[key] for key in ITEM_FIELDS[1:])
        if None not in (quantity, unit_price, amount):
            compare(f"items.{i}.amount", amount,
                    decimal(quantity) * decimal(unit_price), "Quantity x unit price")
    subtotal, tax, discount, total = (data[key] for key in ("subtotal", "tax", "discount", "total"))
    line_sum = None
    if items and all(item["amount"] is not None for item in items):
        line_sum = sum(decimal(item["amount"]) for item in items)
        if subtotal is not None:
            compare("subtotal", subtotal, line_sum, "Sum of line amounts")
    base = decimal(subtotal) if subtotal is not None else line_sum
    if base is not None and total is not None:
        adjustments = decimal(tax or 0) - decimal(discount or 0)
        formula = "Subtotal" if subtotal is not None else "Sum of line amounts"
        formula += " + tax - discount (unavailable adjustments assumed zero for this check)"
        compare("total", total, base + adjustments, formula)
    return issues


def parse_prediction(raw):
    """Keep the exact model text even when JSON or schema validation fails."""
    try:
        receipt = Receipt.model_validate_json(raw)
    except ValidationError as exc:
        issues = [
            {"code": issue["type"], "field": ".".join(map(str, issue["loc"])),
             "message": issue["msg"]}
            for issue in exc.errors(include_input=False, include_url=False)
        ]
        return {"raw": raw, "normalized": None, "validation_issues": issues}
    normalized = normalize(receipt)
    return {"raw": raw, "normalized": normalized, "validation_issues": validate(normalized)}
