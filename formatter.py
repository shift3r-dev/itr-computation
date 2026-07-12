"""Formatting helpers shared by the parser and PDF generator."""

from __future__ import annotations

import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any


def to_decimal(value: Any, default: Decimal = Decimal("0")) -> Decimal:
    """Convert common ITR numeric representations to ``Decimal`` safely."""

    if value is None or isinstance(value, bool):
        return default
    if isinstance(value, Decimal):
        return value
    if isinstance(value, (int, float)):
        return Decimal(str(value))
    if isinstance(value, str):
        cleaned = value.strip().replace(",", "").replace("\u20b9", "")
        cleaned = re.sub(r"^(?:Rs\.?|INR)\s*", "", cleaned, flags=re.I)
        if cleaned.startswith("(") and cleaned.endswith(")"):
            cleaned = f"-{cleaned[1:-1]}"
        try:
            return Decimal(cleaned) if cleaned else default
        except InvalidOperation:
            return default
    return default


def indian_grouping(number: int) -> str:
    """Format an integer with Indian digit grouping."""

    digits = str(abs(number))
    if len(digits) <= 3:
        return digits
    tail = digits[-3:]
    head = digits[:-3]
    groups: list[str] = []
    while head:
        groups.insert(0, head[-2:])
        head = head[:-2]
    return ",".join([*groups, tail])


def format_amount(value: Any, symbol: str = "\u20b9") -> str:
    """Return whole-rupee accounting format with bracketed negatives."""

    amount = to_decimal(value).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    rendered = f"{symbol}{indian_grouping(int(abs(amount)))}"
    return f"({rendered})" if amount < 0 else rendered


def format_plain_amount(value: Any) -> str:
    """Return Indian-grouped whole rupees without a currency symbol."""

    amount = to_decimal(value).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    rendered = indian_grouping(int(abs(amount)))
    return f"({rendered})" if amount < 0 else rendered


def format_percentage(value: Any) -> str:
    """Render a percentage without insignificant trailing zeros."""

    amount = to_decimal(value)
    text = f"{amount.normalize():f}" if amount else "0"
    return f"{text}%"


def format_date(value: Any) -> str:
    """Normalize ISO-like dates to ``DD/MM/YYYY`` where possible."""

    if value in (None, ""):
        return "Not available"
    if isinstance(value, (date, datetime)):
        return value.strftime("%d/%m/%Y")
    text = str(value).strip()
    for pattern in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%Y%m%d"):
        try:
            return datetime.strptime(text[:10], pattern).strftime("%d/%m/%Y")
        except ValueError:
            continue
    return text


def assessment_to_financial_year(assessment_year: str) -> str:
    """Derive the preceding financial year from an assessment year string."""

    years = re.findall(r"(?:19|20)\d{2}", assessment_year)
    if years:
        start = int(years[0]) - 1
        return f"{start}-{str(start + 1)[-2:]}"
    match = re.search(r"((?:19|20)\d{2})\s*[-/]\s*(\d{2,4})", assessment_year)
    if match:
        start = int(match.group(1)) - 1
        return f"{start}-{str(start + 1)[-2:]}"
    return "Not available"
