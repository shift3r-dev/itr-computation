"""Framework-independent ITR JSON to PDF service."""

from __future__ import annotations

import json
import sys
import tempfile
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from itr1_parser import parse_itr1_data  # noqa: E402
from itr2_parser import parse_itr2_data  # noqa: E402
from parser import ITRParseError  # noqa: E402
from pdf_generator import generate_pdf  # noqa: E402

MAX_JSON_BYTES = 10 * 1024 * 1024


@dataclass(frozen=True, slots=True)
class GeneratedComputation:
    """Generated PDF and safe response metadata."""

    content: bytes
    form_name: str
    assessment_year: str
    filename: str


def detect_form(data: Mapping[str, Any]) -> str:
    """Detect the official return form from the JSON root."""

    itr = data.get("ITR")
    if not isinstance(itr, Mapping):
        raise ITRParseError("Expected an object at root path ITR.")
    if isinstance(itr.get("ITR1"), Mapping):
        return "ITR-1"
    if isinstance(itr.get("ITR2"), Mapping):
        return "ITR-2"
    raise ITRParseError("Unsupported return form. Only ITR-1 and ITR-2 are supported.")


def generate_computation_pdf(json_bytes: bytes, source_filename: str = "return.json") -> GeneratedComputation:
    """Validate uploaded JSON, generate a PDF, and return it entirely in memory."""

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

    form_name = detect_form(data)
    report = (
        parse_itr1_data(data, source_filename)
        if form_name == "ITR-1"
        else parse_itr2_data(data, source_filename)
    )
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
