"""Version-tolerant parser for official Income Tax Department ITR-3 JSON."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from models import ComputationReport
from parser import ITRParseError, parse_itr_data as _parse_common_data


def parse_itr3_data(data: Mapping[str, Any], source_filename: str = "") -> ComputationReport:
    """Parse ITR-3 including business/profession and balance-sheet summaries."""

    itr = data.get("ITR")
    if not isinstance(itr, Mapping) or not isinstance(itr.get("ITR3"), Mapping):
        raise ITRParseError("Expected an ITR-3 JSON file with root path ITR.ITR3.")
    report = _parse_common_data(data, source_filename)
    report.important_values["ITR form"] = "ITR-3"
    report.important_values["Business / profession income"] = str(report.business.business_income)
    return report


def parse_itr3_json(path: str | Path) -> ComputationReport:
    """Read and parse an ITR-3 JSON file."""

    source = Path(path)
    try:
        data = json.loads(source.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        raise FileNotFoundError(f"ITR-3 JSON file not found: {source}") from None
    except json.JSONDecodeError as exc:
        raise ITRParseError(
            f"Invalid JSON in {source} at line {exc.lineno}, column {exc.colno}: {exc.msg}"
        ) from exc
    except OSError as exc:
        raise ITRParseError(f"Unable to read {source}: {exc}") from exc
    if not isinstance(data, Mapping):
        raise ITRParseError("The ITR-3 JSON root must be an object.")
    return parse_itr3_data(data, source.name)


parse_itr_data = parse_itr3_data
parse_itr_json = parse_itr3_json

__all__ = ["ITRParseError", "parse_itr3_data", "parse_itr3_json", "parse_itr_data", "parse_itr_json"]

