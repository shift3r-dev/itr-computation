"""Command-line generator for ITR-3 computation PDFs."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from itr3_parser import ITRParseError, parse_itr3_json
from pdf_generator import generate_pdf


def main(argv: list[str] | None = None) -> int:
    """Generate a professional ITR-3 computation PDF."""

    parser = argparse.ArgumentParser(description="Generate a computation PDF from ITR-3 JSON.")
    parser.add_argument("input_json", type=Path)
    parser.add_argument("output_pdf", type=Path)
    args = parser.parse_args(argv)
    try:
        output = generate_pdf(parse_itr3_json(args.input_json), args.output_pdf)
    except (FileNotFoundError, ITRParseError, OSError, ValueError) as exc:
        logging.getLogger(__name__).error("%s", exc)
        return 2
    logging.getLogger(__name__).info("ITR-3 PDF generated: %s", output)
    return 0


if __name__ == "__main__":
    sys.exit(main())

