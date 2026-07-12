"""Version-tolerant parser for official Income Tax Department ITR-4 JSON."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from models import ComputationReport
from parser import ITRParseError, parse_itr_data as _parse_common_data


def parse_itr4_data(data: Mapping[str, Any], source_filename: str = "") -> ComputationReport:
    """Parse ITR-4 including sections 44AD, 44ADA and 44AE summaries."""

    itr = data.get("ITR")
    if not isinstance(itr, Mapping) or not isinstance(itr.get("ITR4"), Mapping):
        raise ITRParseError("Expected an ITR-4 JSON file with root path ITR.ITR4.")
    report = _parse_common_data(data, source_filename)
    report.important_values["ITR form"] = "ITR-4"
    report.important_values["Presumptive income u/s 44AD"] = str(report.business.presumptive_44ad)
    report.important_values["Presumptive income u/s 44ADA"] = str(report.business.presumptive_44ada)
    report.important_values["Presumptive income u/s 44AE"] = str(report.business.presumptive_44ae)
    return report


def parse_itr4_json(path: str | Path) -> ComputationReport:
    """Read and parse an ITR-4 JSON file."""

    source = Path(path)
    try:
        data = json.loads(source.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        raise FileNotFoundError(f"ITR-4 JSON file not found: {source}") from None
    except json.JSONDecodeError as exc:
        raise ITRParseError(
            f"Invalid JSON in {source} at line {exc.lineno}, column {exc.colno}: {exc.msg}"
        ) from exc
    except OSError as exc:
        raise ITRParseError(f"Unable to read {source}: {exc}") from exc
    if not isinstance(data, Mapping):
        raise ITRParseError("The ITR-4 JSON root must be an object.")
    return parse_itr4_data(data, source.name)


parse_itr_data = parse_itr4_data
parse_itr_json = parse_itr4_json

__all__ = ["ITRParseError", "parse_itr4_data", "parse_itr4_json", "parse_itr_data", "parse_itr_json"]
