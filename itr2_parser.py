"""Named ITR-2 parser interface with form validation."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from models import ComputationReport
from parser import ITRParseError, parse_itr_data as _parse_common_data


def _is_itr2(data: Mapping[str, Any]) -> bool:
    itr = data.get("ITR")
    return isinstance(itr, Mapping) and "ITR2" in itr


def parse_itr2_data(data: Mapping[str, Any], source_filename: str = "") -> ComputationReport:
    """Parse a decoded ITR-2 object after validating its form root."""

    if not _is_itr2(data):
        raise ITRParseError("Expected an ITR-2 JSON file with root path ITR.ITR2.")
    return _parse_common_data(data, source_filename)


def parse_itr2_json(path: str | Path) -> ComputationReport:
    """Read and parse an Income Tax Department ITR-2 JSON file."""

    source = Path(path)
    if not source.exists():
        raise FileNotFoundError(f"ITR-2 JSON file not found: {source}")
    try:
        with source.open("r", encoding="utf-8-sig") as handle:
            data = json.load(handle)
    except json.JSONDecodeError as exc:
        raise ITRParseError(
            f"Invalid JSON in {source} at line {exc.lineno}, column {exc.colno}: {exc.msg}"
        ) from exc
    except OSError as exc:
        raise ITRParseError(f"Unable to read {source}: {exc}") from exc
    if not isinstance(data, Mapping):
        raise ITRParseError("The ITR-2 JSON root must be an object.")
    return parse_itr2_data(data, source.name)


# Conventional aliases for callers that use a form-specific parser module.
parse_itr_data = parse_itr2_data
parse_itr_json = parse_itr2_json

__all__ = ["ITRParseError", "parse_itr2_data", "parse_itr2_json", "parse_itr_data", "parse_itr_json"]
