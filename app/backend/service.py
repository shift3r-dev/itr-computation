"""Framework-independent ITR inspection and PDF-generation service."""

from __future__ import annotations

import json
import sys
import tempfile
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from itr1_parser import parse_itr1_data  # noqa: E402
from itr2_parser import parse_itr2_data  # noqa: E402
from itr3_parser import parse_itr3_data  # noqa: E402
from itr4_parser import parse_itr4_data  # noqa: E402
from models import ComputationReport  # noqa: E402
from parser import ITRParseError  # noqa: E402
from pdf_generator import generate_pdf  # noqa: E402
from schema_registry import (  # noqa: E402
    KNOWN_FORMS,
    OFFICIAL_SCHEMA_SOURCES,
    SUPPORTED_FORMS,
    ValidationResult,
    detect_form as detect_form_name,
    validate_return,
)

MAX_JSON_BYTES = 10 * 1024 * 1024


@dataclass(frozen=True, slots=True)
class GeneratedComputation:
    """Generated PDF and safe response metadata."""

    content: bytes
    form_name: str
    assessment_year: str
    filename: str


@dataclass(frozen=True, slots=True)
class ReturnInspection:
    """Safe, masked metadata displayed before PDF generation."""

    form_name: str
    assessment_year: str
    taxpayer_name: str
    masked_pan: str
    status: str
    residential_status: str
    tax_regime: str
    valid: bool
    schema_validated: bool
    errors: tuple[str, ...]
    warnings: tuple[str, ...]
    schedules: tuple[str, ...]
    gross_total_income: str
    total_income: str
    total_tax_liability: str
    refund_due: str
    tax_payable: str

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-safe dictionary."""

        return asdict(self)


PARSERS = {
    "ITR-1": parse_itr1_data,
    "ITR-2": parse_itr2_data,
    "ITR-3": parse_itr3_data,
    "ITR-4": parse_itr4_data,
}


def _decode_json(json_bytes: bytes) -> Mapping[str, Any]:
    if not json_bytes:
        raise ITRParseError("The uploaded JSON file is empty.")
    if len(json_bytes) > MAX_JSON_BYTES:
        raise ITRParseError(f"The uploaded JSON exceeds the {MAX_JSON_BYTES // (1024 * 1024)} MB limit.")
    try:
        decoded = json_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ITRParseError("The uploaded file must be UTF-8 encoded JSON.") from exc
    try:
        data = json.loads(decoded)
    except json.JSONDecodeError as exc:
        raise ITRParseError(f"Invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}") from exc
    if not isinstance(data, Mapping):
        raise ITRParseError("The JSON root must be an object.")
    return data


def detect_form(data: Mapping[str, Any]) -> str:
    """Detect an official return form and normalize errors for API callers."""

    try:
        return detect_form_name(data)
    except ValueError as exc:
        raise ITRParseError(str(exc)) from exc


def parse_return(data: Mapping[str, Any], source_filename: str) -> ComputationReport:
    """Dispatch to the appropriate form-specific parser."""

    form_name = detect_form(data)
    parser = PARSERS.get(form_name)
    if parser is None:
        raise ITRParseError(
            f"{form_name} is recognized, but detailed computation currently supports ITR-1 to ITR-4."
        )
    return parser(data, source_filename)


def _mask_pan(pan: str) -> str:
    if len(pan) < 6 or pan == "Not available":
        return "Not available"
    return f"{pan[:2]}*****{pan[-3:]}"


def inspect_return(json_bytes: bytes, source_filename: str = "return.json") -> ReturnInspection:
    """Validate and inspect an ITR without retaining or returning sensitive raw data."""

    data = _decode_json(json_bytes)
    validation: ValidationResult = validate_return(data)
    if validation.form_name not in PARSERS:
        return ReturnInspection(
            form_name=validation.form_name,
            assessment_year=validation.assessment_year,
            taxpayer_name="Not available",
            masked_pan="Not available",
            status="Not available",
            residential_status="Not available",
            tax_regime="Not available",
            valid=False,
            schema_validated=validation.schema_validated,
            errors=tuple(validation.errors),
            warnings=tuple(validation.warnings),
            schedules=(),
            gross_total_income="0",
            total_income="0",
            total_tax_liability="0",
            refund_due="0",
            tax_payable="0",
        )
    report = parse_return(data, source_filename)
    errors = tuple(validation.errors)
    warnings = tuple([*validation.warnings, *report.warnings])
    return ReturnInspection(
        form_name=validation.form_name,
        assessment_year=report.assessee.assessment_year,
        taxpayer_name=report.assessee.name,
        masked_pan=_mask_pan(report.assessee.pan),
        status=report.assessee.status,
        residential_status=report.assessee.residential_status,
        tax_regime=report.assessee.tax_regime,
        valid=not errors,
        schema_validated=validation.schema_validated,
        errors=errors,
        warnings=warnings,
        schedules=tuple(schedule.name for schedule in report.schedules),
        gross_total_income=str(report.income.gross_total_income),
        total_income=str(report.income.rounded_total_income),
        total_tax_liability=str(report.tax.total_tax_liability),
        refund_due=str(report.refund.refund_due),
        tax_payable=str(report.refund.tax_payable),
    )


def generate_computation_pdf(json_bytes: bytes, source_filename: str = "return.json") -> GeneratedComputation:
    """Validate uploaded JSON, generate a PDF, and return it entirely in memory."""

    data = _decode_json(json_bytes)
    form_name = detect_form(data)
    report = parse_return(data, source_filename)
    safe_form = form_name.lower().replace("-", "")
    safe_year = report.assessee.assessment_year.replace("/", "-")
    filename = f"{safe_form}_computation_ay_{safe_year}.pdf"

    with tempfile.TemporaryDirectory(prefix="itr-computation-") as temp_dir:
        output = Path(temp_dir) / filename
        generate_pdf(report, output)
        content = output.read_bytes()
    if not content.startswith(b"%PDF-"):
        raise RuntimeError("The computation engine did not produce a valid PDF.")
    return GeneratedComputation(
        content=content,
        form_name=form_name,
        assessment_year=report.assessee.assessment_year,
        filename=filename,
    )


def supported_forms_metadata() -> dict[str, Any]:
    """Return public capability and official-schema metadata."""

    return {
        "supported": list(SUPPORTED_FORMS),
        "recognized": list(KNOWN_FORMS),
        "schema_reference_assessment_year": "2025-26",
        "official_schema_sources": OFFICIAL_SCHEMA_SOURCES,
    }
