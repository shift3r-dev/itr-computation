"""Auto-detecting command-line generator for ITR-1 and ITR-2 JSON files."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from itr1_parser import parse_itr1_json
from itr2_parser import parse_itr2_json
from itr3_parser import parse_itr3_json
from itr4_parser import parse_itr4_json
from parser import ITRParseError
from pdf_generator import generate_pdf
from schema_registry import detect_form as detect_form_data


def build_argument_parser() -> argparse.ArgumentParser:
    """Create the auto-detecting CLI parser."""

    parser = argparse.ArgumentParser(description="Generate a CA-style PDF from an ITR-1 or ITR-2 JSON file.")
    parser.add_argument("input_json", type=Path, help="Path to an ITR-1 or ITR-2 JSON file")
    parser.add_argument("output_pdf", type=Path, help="Path for the generated PDF")
    parser.add_argument("--verbose", action="store_true", help="Enable detailed logging")
    return parser


def detect_form(path: Path) -> str:
    """Return ``ITR1`` through ``ITR4`` from an official JSON file."""

    if not path.exists():
        raise FileNotFoundError(f"ITR JSON file not found: {path}")
    try:
        import json

        with path.open("r", encoding="utf-8-sig") as handle:
            data = json.load(handle)
    except json.JSONDecodeError as exc:
        raise ITRParseError(
            f"Invalid JSON in {path} at line {exc.lineno}, column {exc.colno}: {exc.msg}"
        ) from exc
    try:
        return detect_form_data(data).replace("-", "")
    except (TypeError, ValueError) as exc:
        raise ITRParseError(str(exc)) from exc


def main(argv: list[str] | None = None) -> int:
    """Auto-detect the ITR form and generate its computation PDF."""

    args = build_argument_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s: %(message)s",
    )
    try:
        form = detect_form(args.input_json)
        logging.getLogger(__name__).info("Detected %s", form.replace("ITR", "ITR-"))
        parsers = {
            "ITR1": parse_itr1_json,
            "ITR2": parse_itr2_json,
            "ITR3": parse_itr3_json,
            "ITR4": parse_itr4_json,
        }
        if form not in parsers:
            raise ITRParseError(f"{form.replace('ITR', 'ITR-')} is recognized but not yet supported.")
        report = parsers[form](args.input_json)
        output = generate_pdf(report, args.output_pdf)
    except (FileNotFoundError, ITRParseError, OSError, ValueError) as exc:
        logging.getLogger(__name__).error("%s", exc)
        return 2
    except Exception:
        logging.getLogger(__name__).exception("Unexpected error while generating the report")
        return 1
    logging.getLogger(__name__).info("PDF generated successfully: %s", output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
