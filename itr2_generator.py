"""Command-line generator for ITR-2 computation PDFs."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from itr2_parser import ITRParseError, parse_itr2_json
from pdf_generator import generate_pdf


def build_argument_parser() -> argparse.ArgumentParser:
    """Create the ITR-2 command-line parser."""

    parser = argparse.ArgumentParser(description="Generate a CA-style computation PDF from an ITR-2 JSON file.")
    parser.add_argument("input_json", type=Path, help="Path to the Income Tax Department ITR-2 JSON file")
    parser.add_argument("output_pdf", type=Path, help="Path for the generated ITR-2 PDF")
    parser.add_argument("--verbose", action="store_true", help="Enable detailed logging")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Generate an ITR-2 computation PDF."""

    args = build_argument_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s: %(message)s",
    )
    try:
        report = parse_itr2_json(args.input_json)
        output = generate_pdf(report, args.output_pdf)
    except (FileNotFoundError, ITRParseError, OSError, ValueError) as exc:
        logging.getLogger(__name__).error("%s", exc)
        return 2
    except Exception:
        logging.getLogger(__name__).exception("Unexpected error while generating the ITR-2 report")
        return 1
    logging.getLogger(__name__).info("ITR-2 PDF generated successfully: %s", output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
