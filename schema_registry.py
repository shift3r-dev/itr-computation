"""Official ITR schema registry, form detection and human-readable validation."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

SCHEMA_ROOT = Path(__file__).resolve().parent / "schemas" / "ay2025_26"
SUPPORTED_FORMS = ("ITR-1", "ITR-2", "ITR-3", "ITR-4")
KNOWN_FORMS = (*SUPPORTED_FORMS, "ITR-5", "ITR-6", "ITR-7")
OFFICIAL_SCHEMA_SOURCES = {
    "ITR-1": "https://www.incometax.gov.in/iec/foportal/sites/default/files/2026-01/ITR-1_2025_Main_V1.2.json",
    "ITR-2": "https://www.incometax.gov.in/iec/foportal/sites/default/files/2026-01/ITR-2_2025_Main_V1.2.json",
    "ITR-3": "https://www.incometax.gov.in/iec/foportal/sites/default/files/2026-01/ITR-3_2025_Main_V1.3.json",
    "ITR-4": "https://www.incometax.gov.in/iec/foportal/sites/default/files/2026-01/ITR-4_2025_Main_V1.3_0.json",
}
SCHEMA_FILES = {
    "ITR-1": SCHEMA_ROOT / "itr1.schema.json",
    "ITR-2": SCHEMA_ROOT / "itr2.schema.json",
    "ITR-3": SCHEMA_ROOT / "itr3.schema.json",
    "ITR-4": SCHEMA_ROOT / "itr4.schema.json",
}


@dataclass(slots=True)
class ValidationResult:
    """Result of structural and optional official-schema validation."""

    form_name: str
    assessment_year: str
    valid: bool
    schema_validated: bool = False
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _walk(value: Any):  # type: ignore[no-untyped-def]
    if isinstance(value, Mapping):
        for key, child in value.items():
            yield str(key), child
            yield from _walk(child)
    elif isinstance(value, list):
        for child in value:
            yield from _walk(child)


def detect_form(data: Mapping[str, Any]) -> str:
    """Detect ITR-1 through ITR-7 from official or vendor-compatible roots."""

    itr = data.get("ITR")
    if isinstance(itr, Mapping):
        for key, value in itr.items():
            match = re.fullmatch(r"ITR[-_ ]?([1-7])", str(key), re.I)
            if match and isinstance(value, Mapping):
                return f"ITR-{match.group(1)}"
    for key, value in _walk(data):
        if re.sub(r"[^a-z0-9]", "", key.lower()) not in {"formname", "itrform"}:
            continue
        match = re.search(r"ITR\s*[-_ ]?\s*([1-7])", str(value), re.I)
        if match:
            return f"ITR-{match.group(1)}"
    raise ValueError("Unsupported JSON: expected an Income Tax Return root for ITR-1 through ITR-7.")


def assessment_year_token(data: Mapping[str, Any]) -> str:
    """Return the four-digit assessment-year start token when available."""

    for key, value in _walk(data):
        if re.sub(r"[^a-z0-9]", "", key.lower()) not in {"assessmentyear", "assmntyr", "ay"}:
            continue
        match = re.search(r"(?:19|20)\d{2}", str(value))
        if match:
            return match.group(0)
    return "Not available"


def _format_error(error: Any) -> str:
    path = ".".join(str(part) for part in error.absolute_path)
    location = path or "document root"
    return f"{location}: {error.message}"


def validate_return(data: Mapping[str, Any], *, max_errors: int = 25) -> ValidationResult:
    """Validate structure and apply the vendored official AY 2025-26 schema."""

    try:
        form_name = detect_form(data)
    except ValueError as exc:
        return ValidationResult(
            form_name="Unknown",
            assessment_year="Not available",
            valid=False,
            errors=[str(exc)],
        )
    assessment_year = assessment_year_token(data)
    result = ValidationResult(form_name=form_name, assessment_year=assessment_year, valid=True)
    if form_name not in SUPPORTED_FORMS:
        result.valid = False
        result.errors.append(
            f"{form_name} is recognized but detailed computation currently supports ITR-1 to ITR-4."
        )
        return result
    if assessment_year != "2025":
        result.warnings.append(
            "Strict official-schema validation was skipped because the bundled reference schema is for "
            "AY 2025-26; tolerant extraction will still be used."
        )
        return result
    schema_path = SCHEMA_FILES[form_name]
    try:
        from jsonschema import Draft4Validator
    except ImportError:
        result.warnings.append("The optional jsonschema package is unavailable; structural checks only were run.")
        return result
    schema = json.loads(schema_path.read_text(encoding="utf-8-sig"))
    validator = Draft4Validator(schema)
    errors = sorted(validator.iter_errors(data), key=lambda item: list(item.absolute_path))
    result.schema_validated = True
    result.errors.extend(_format_error(error) for error in errors[:max_errors])
    if len(errors) > max_errors:
        result.errors.append(f"{len(errors) - max_errors} additional schema errors were omitted.")
    result.valid = not result.errors
    return result

