"""ReportLab renderer for CA-style computation reports."""

from __future__ import annotations

import html
import logging
from pathlib import Path
from typing import Any, Iterable, Sequence

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Flowable,
    Frame,
    HRFlowable,
    KeepTogether,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus.tableofcontents import TableOfContents

from formatter import format_amount, format_percentage
from models import ComputationReport, Property

LOGGER = logging.getLogger(__name__)

NAVY = colors.HexColor("#17324D")
NAVY_SOFT = colors.HexColor("#294B67")
SAFFRON = colors.HexColor("#D97706")
SAFFRON_LIGHT = colors.HexColor("#FFF3E4")
SLATE = colors.HexColor("#526575")
MID_GREY = colors.HexColor("#DCE5EB")
LIGHT_GREY = colors.HexColor("#F1F5F8")
ALT_GREY = colors.HexColor("#F8FAFC")
LINE_GREY = colors.HexColor("#C7D2DB")
WHITE = colors.white
GREEN = colors.HexColor("#176B4D")
GREEN_LIGHT = colors.HexColor("#E8F5EF")
RED = colors.HexColor("#9B3C3C")


def _register_currency_fonts() -> tuple[str, str]:
    """Register Helvetica-like Unicode fonts for the rupee glyph."""

    candidates = (
        (Path("C:/Windows/Fonts/arial.ttf"), Path("C:/Windows/Fonts/arialbd.ttf")),
        (
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        ),
        (Path("/Library/Fonts/Arial Unicode.ttf"), Path("/Library/Fonts/Arial Bold.ttf")),
    )
    for regular, bold in candidates:
        if regular.exists():
            try:
                pdfmetrics.registerFont(TTFont("Helvetica-Rupee", str(regular)))
                if bold.exists():
                    pdfmetrics.registerFont(TTFont("Helvetica-Rupee-Bold", str(bold)))
                    return "Helvetica-Rupee", "Helvetica-Rupee-Bold"
                return "Helvetica-Rupee", "Helvetica-Rupee"
            except Exception:  # pragma: no cover - platform/font dependent
                LOGGER.warning("Could not register currency font %s", regular, exc_info=True)
    LOGGER.warning("No Unicode currency font found; falling back to 'Rs.' labels.")
    return "Helvetica", "Helvetica-Bold"


CURRENCY_FONT, CURRENCY_FONT_BOLD = _register_currency_fonts()
CURRENCY_SYMBOL = "\u20b9" if CURRENCY_FONT != "Helvetica" else "Rs. "


class ComputationDocTemplate(BaseDocTemplate):
    """Document template that populates PDF outlines and the table of contents."""

    def __init__(self, filename: str, report: ComputationReport, **kwargs: Any) -> None:
        super().__init__(filename, **kwargs)
        self.report = report
        self._bookmark_index = 0

    def beforeDocument(self) -> None:  # noqa: N802 - ReportLab API
        """Reset deterministic bookmark keys before each ``multiBuild`` pass."""

        self._bookmark_index = 0

    def afterFlowable(self, flowable: Flowable) -> None:  # noqa: N802 - ReportLab API
        if not isinstance(flowable, Paragraph):
            return
        style_name = flowable.style.name
        levels = {"ReportHeading1": 0, "ReportHeading2": 1}
        if style_name not in levels:
            return
        self._bookmark_index += 1
        key = f"heading-{self._bookmark_index}"
        text = flowable.getPlainText()
        self.canv.bookmarkPage(key)
        self.canv.addOutlineEntry(text, key, level=levels[style_name], closed=False)
        self.notify("TOCEntry", (levels[style_name], text, self.page, key))


class PDFGenerator:
    """Generate a professional A4 computation PDF from domain models."""

    def __init__(self) -> None:
        self.styles = self._build_styles()

    def _build_styles(self) -> dict[str, ParagraphStyle]:
        base = getSampleStyleSheet()
        return {
            "body": ParagraphStyle(
                "ReportBody",
                parent=base["BodyText"],
                fontName="Helvetica",
                fontSize=8.3,
                leading=10.8,
                textColor=NAVY,
                spaceAfter=2,
            ),
            "small": ParagraphStyle(
                "ReportSmall",
                parent=base["BodyText"],
                fontName="Helvetica",
                fontSize=7.1,
                leading=9.2,
                textColor=SLATE,
            ),
            "label": ParagraphStyle(
                "ReportLabel",
                parent=base["BodyText"],
                fontName="Helvetica-Bold",
                fontSize=8.1,
                leading=10.2,
                textColor=NAVY,
            ),
            "band": ParagraphStyle(
                "ReportBand",
                parent=base["BodyText"],
                fontName="Helvetica-Bold",
                fontSize=8.3,
                leading=10.5,
                textColor=WHITE,
            ),
            "band_letter": ParagraphStyle(
                "ReportBandLetter",
                parent=base["BodyText"],
                fontName="Helvetica-Bold",
                fontSize=9,
                leading=10.5,
                alignment=TA_CENTER,
                textColor=WHITE,
            ),
            "amount": ParagraphStyle(
                "ReportAmount",
                parent=base["BodyText"],
                fontName=CURRENCY_FONT,
                fontSize=8.5,
                leading=10.3,
                alignment=TA_RIGHT,
                textColor=NAVY,
            ),
            "amount_bold": ParagraphStyle(
                "ReportAmountBold",
                parent=base["BodyText"],
                fontName=CURRENCY_FONT_BOLD,
                fontSize=8.7,
                leading=10.5,
                alignment=TA_RIGHT,
                textColor=NAVY,
            ),
            "card_label": ParagraphStyle(
                "SummaryCardLabel",
                parent=base["BodyText"],
                fontName="Helvetica-Bold",
                fontSize=6.6,
                leading=8,
                textColor=SLATE,
            ),
            "card_amount": ParagraphStyle(
                "SummaryCardAmount",
                parent=base["BodyText"],
                fontName=CURRENCY_FONT_BOLD,
                fontSize=12.5,
                leading=15,
                alignment=TA_RIGHT,
                textColor=NAVY,
            ),
            "heading1": ParagraphStyle(
                "ReportHeading1",
                parent=base["Heading1"],
                fontName="Helvetica-Bold",
                fontSize=11,
                leading=14,
                textColor=NAVY,
                spaceBefore=8,
                spaceAfter=6,
                keepWithNext=True,
            ),
            "heading2": ParagraphStyle(
                "ReportHeading2",
                parent=base["Heading2"],
                fontName="Helvetica-Bold",
                fontSize=9.2,
                leading=11.5,
                textColor=NAVY,
                spaceBefore=5,
                spaceAfter=4,
                keepWithNext=True,
            ),
            "cover_title": ParagraphStyle(
                "CoverTitle",
                parent=base["Title"],
                fontName="Helvetica-Bold",
                fontSize=24,
                leading=30,
                alignment=TA_LEFT,
                textColor=WHITE,
            ),
            "cover_subtitle": ParagraphStyle(
                "CoverSubtitle",
                parent=base["BodyText"],
                fontName="Helvetica",
                fontSize=10.5,
                leading=15,
                alignment=TA_LEFT,
                textColor=colors.HexColor("#DCE8F1"),
            ),
            "cover_eyebrow": ParagraphStyle(
                "CoverEyebrow",
                parent=base["BodyText"],
                fontName="Helvetica-Bold",
                fontSize=8,
                leading=10,
                alignment=TA_LEFT,
                textColor=colors.HexColor("#FFD7A1"),
                spaceAfter=8,
            ),
            "cover_name": ParagraphStyle(
                "CoverName",
                parent=base["BodyText"],
                fontName="Helvetica-Bold",
                fontSize=16,
                leading=20,
                alignment=TA_LEFT,
                textColor=NAVY,
            ),
            "cover_note": ParagraphStyle(
                "CoverNote",
                parent=base["BodyText"],
                fontName="Helvetica",
                fontSize=8.2,
                leading=12,
                alignment=TA_CENTER,
                textColor=SLATE,
            ),
            "toc": ParagraphStyle(
                "TOCEntry",
                parent=base["BodyText"],
                fontName="Helvetica",
                fontSize=9,
                leading=14,
                leftIndent=8,
                firstLineIndent=-8,
                textColor=NAVY,
            ),
            "toc_title": ParagraphStyle(
                "TOCTitle",
                parent=base["Heading1"],
                fontName="Helvetica-Bold",
                fontSize=13,
                leading=16,
                textColor=NAVY,
                spaceAfter=8,
            ),
            "right": ParagraphStyle(
                "ReportRight",
                parent=base["BodyText"],
                fontName="Helvetica",
                fontSize=8.5,
                leading=10,
                alignment=TA_RIGHT,
                textColor=NAVY,
            ),
        }

    @staticmethod
    def _safe(value: Any) -> str:
        return html.escape(str(value if value not in (None, "") else "Not available"))

    def _p(self, value: Any, style: str = "body") -> Paragraph:
        return Paragraph(self._safe(value), self.styles[style])

    def _amount(self, value: Any, *, bold: bool = False) -> Paragraph:
        style = "amount_bold" if bold else "amount"
        return Paragraph(format_amount(value, CURRENCY_SYMBOL), self.styles[style])

    def _page_frame(self) -> Frame:
        return Frame(
            16 * mm,
            17 * mm,
            A4[0] - 32 * mm,
            A4[1] - 34 * mm,
            leftPadding=0,
            rightPadding=0,
            topPadding=12 * mm,
            bottomPadding=9 * mm,
            id="report-frame",
        )

    def _draw_page(self, canvas: Any, doc: ComputationDocTemplate) -> None:
        canvas.saveState()
        width, height = A4
        if doc.page == 1:
            canvas.setFillColor(NAVY)
            canvas.rect(0, height - 126 * mm, width, 126 * mm, fill=1, stroke=0)
            canvas.setFillColor(NAVY_SOFT)
            canvas.circle(width - 15 * mm, height - 11 * mm, 46 * mm, fill=1, stroke=0)
            canvas.setFillColor(SAFFRON)
            canvas.rect(16 * mm, height - 30 * mm, 2.2 * mm, 11 * mm, fill=1, stroke=0)
            canvas.setFillColor(colors.HexColor("#DCE8F1"))
            canvas.setFont("Helvetica-Bold", 7)
            canvas.drawString(21 * mm, height - 24.8 * mm, "INCOME TAX COMPUTATION REPORT")
        else:
            canvas.setFillColor(NAVY)
            canvas.roundRect(
                16 * mm,
                height - 18.5 * mm,
                width - 32 * mm,
                9 * mm,
                1.5 * mm,
                fill=1,
                stroke=0,
            )
            canvas.setFillColor(SAFFRON)
            canvas.roundRect(
                16 * mm,
                height - 18.5 * mm,
                3 * mm,
                9 * mm,
                1.2 * mm,
                fill=1,
                stroke=0,
            )
            canvas.setFillColor(WHITE)
            canvas.setFont("Helvetica-Bold", 8.2)
            canvas.drawString(22 * mm, height - 13.2 * mm, "TOTAL INCOME & TAX LIABILITY")
            canvas.setFont("Helvetica", 7.5)
            form_name = str(doc.report.important_values.get("ITR form", "ITR"))
            canvas.drawRightString(
                width - 19 * mm,
                height - 13.2 * mm,
                f"{form_name} | AY {doc.report.assessee.assessment_year}",
            )
        canvas.setStrokeColor(MID_GREY)
        canvas.setLineWidth(0.4)
        canvas.line(16 * mm, 15.5 * mm, width - 16 * mm, 15.5 * mm)
        canvas.setFillColor(SLATE)
        canvas.setFont("Helvetica-Bold", 5.8)
        canvas.drawString(16 * mm, 11.5 * mm, "PREPARED FROM ITR JSON")
        canvas.setFont("Helvetica", 5.5)
        canvas.drawString(16 * mm, 8.4 * mm, "Informational report - verify with the filed return and supporting records.")
        canvas.setFillColor(NAVY)
        canvas.setFont("Helvetica-Bold", 6.4)
        canvas.drawRightString(width - 16 * mm, 10.2 * mm, f"PAGE {doc.page:02d}")
        canvas.restoreState()

    def _section_band(self, letter: str, title: str) -> Table:
        table = Table(
            [[self._p(letter, "band_letter"), self._p(title.upper(), "band")]],
            colWidths=[11 * mm, 159 * mm],
        )
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), NAVY),
                    ("BACKGROUND", (0, 0), (0, 0), SAFFRON),
                    ("BOX", (0, 0), (-1, -1), 0.5, NAVY),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 7),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                    ("TOPPADDING", (0, 0), (-1, -1), 5.5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5.5),
                ]
            )
        )
        return table

    def _financial_table(
        self,
        rows: Sequence[tuple[str, Any]],
        *,
        total_rows: Iterable[int] = (),
        note_rows: Iterable[int] = (),
    ) -> Table:
        data = [[self._p(label), self._amount(amount)] for label, amount in rows]
        table = Table(data, colWidths=[136 * mm, 34 * mm], repeatRows=0)
        style: list[tuple[Any, ...]] = [
            ("LINEABOVE", (0, 0), (-1, 0), 0.35, LINE_GREY),
            ("LINEBELOW", (0, 0), (-1, -1), 0.3, MID_GREY),
            ("LINEBEFORE", (0, 0), (0, -1), 0.35, LINE_GREY),
            ("LINEAFTER", (-1, 0), (-1, -1), 0.35, LINE_GREY),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 4.4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4.4),
        ]
        for index in range(len(rows)):
            style.append(("BACKGROUND", (0, index), (-1, index), ALT_GREY if index % 2 else WHITE))
        for index in total_rows:
            style.extend(
                [
                    ("BACKGROUND", (0, index), (-1, index), LIGHT_GREY),
                    ("LINEABOVE", (0, index), (-1, index), 0.8, NAVY),
                    ("LINEBELOW", (0, index), (-1, index), 0.8, NAVY),
                ]
            )
            data[index][0] = self._p(rows[index][0], "label")
            data[index][1] = self._amount(rows[index][1], bold=True)
        for index in note_rows:
            style.append(("TEXTCOLOR", (0, index), (-1, index), SLATE))
        table.setStyle(TableStyle(style))
        return table

    def _identity_table(self, report: ComputationReport) -> Table:
        a = report.assessee
        rows = [
            ("Assessment Year", a.assessment_year, "Financial Year", a.financial_year),
            ("Status", a.status, "Residential Status", a.residential_status),
            ("PAN", a.pan, "Date of Birth", a.date_of_birth),
            ("Name of Assessee", a.name, "Tax Regime", a.tax_regime),
            ("Address", a.address, "", ""),
        ]
        data = [[self._p("ASSESSEE PROFILE", "band"), "", "", ""]]
        data.extend(
            [self._p(c1, "label"), self._p(c2), self._p(c3, "label"), self._p(c4)]
            for c1, c2, c3, c4 in rows
        )
        table = Table(data, colWidths=[31 * mm, 55 * mm, 34 * mm, 50 * mm])
        table.setStyle(
            TableStyle(
                [
                    ("SPAN", (0, 0), (-1, 0)),
                    ("BACKGROUND", (0, 0), (-1, 0), NAVY_SOFT),
                    ("BOX", (0, 0), (-1, -1), 0.45, LINE_GREY),
                    ("INNERGRID", (0, 1), (-1, -1), 0.3, MID_GREY),
                    ("BACKGROUND", (0, 1), (0, -1), LIGHT_GREY),
                    ("BACKGROUND", (2, 1), (2, -1), LIGHT_GREY),
                    ("SPAN", (1, 5), (3, 5)),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        return table

    def _summary_cards(self, report: ComputationReport) -> Table:
        items = [
            ("Gross Total Income", report.income.gross_total_income),
            ("Total Income", report.income.rounded_total_income),
            ("Tax Liability", report.tax.total_tax_liability),
            ("Refund / (Demand)", report.refund.refund_due - report.refund.tax_payable),
        ]
        cards: list[Table] = []
        for index, (label, value) in enumerate(items):
            background = WHITE
            if index == 3:
                background = GREEN_LIGHT if report.refund.refund_due else SAFFRON_LIGHT
            amount = Paragraph(
                format_amount(value, CURRENCY_SYMBOL),
                self.styles["card_amount"],
            )
            card = Table(
                [[self._p(label.upper(), "card_label")], [amount]],
                colWidths=[81 * mm],
            )
            card.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, -1), background),
                        ("LINEABOVE", (0, 0), (-1, 0), 2.2, SAFFRON),
                        ("BOX", (0, 0), (-1, -1), 0.4, LINE_GREY),
                        ("LEFTPADDING", (0, 0), (-1, -1), 8),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                        ("TOPPADDING", (0, 0), (-1, 0), 7),
                        ("BOTTOMPADDING", (0, 0), (-1, 0), 2),
                        ("TOPPADDING", (0, 1), (-1, 1), 2),
                        ("BOTTOMPADDING", (0, 1), (-1, 1), 7),
                    ]
                )
            )
            cards.append(card)
        arranged = Table(
            [[cards[0], cards[1]], [cards[2], cards[3]]],
            colWidths=[85 * mm, 85 * mm],
        )
        arranged.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 2),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 2),
                    ("TOPPADDING", (0, 0), (-1, -1), 2),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                ]
            )
        )
        return arranged

    def _cover(self, report: ComputationReport) -> list[Flowable]:
        a = report.assessee
        form_name = str(report.important_values.get("ITR form", "ITR"))
        identity_card = Table(
            [
                [self._p("NAME OF ASSESSEE", "card_label")],
                [Paragraph(self._safe(a.name), self.styles["cover_name"])],
                [self._p(f"PAN  {a.pan}", "label")],
            ],
            colWidths=[148 * mm],
            hAlign="LEFT",
        )
        identity_card.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), WHITE),
                    ("BOX", (0, 0), (-1, -1), 0.5, LINE_GREY),
                    ("LINEBEFORE", (0, 0), (0, -1), 3.2, SAFFRON),
                    ("LEFTPADDING", (0, 0), (-1, -1), 10),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                    ("TOPPADDING", (0, 0), (-1, 0), 9),
                    ("BOTTOMPADDING", (0, 0), (-1, 0), 2),
                    ("TOPPADDING", (0, 1), (-1, 1), 2),
                    ("BOTTOMPADDING", (0, 1), (-1, 1), 4),
                    ("TOPPADDING", (0, 2), (-1, 2), 3),
                    ("BOTTOMPADDING", (0, 2), (-1, 2), 9),
                ]
            )
        )
        metadata = Table(
            [
                [
                    self._p("ASSESSMENT YEAR", "card_label"),
                    self._p(a.assessment_year, "label"),
                    self._p("FINANCIAL YEAR", "card_label"),
                    self._p(a.financial_year, "label"),
                ],
                [
                    self._p("STATUS", "card_label"),
                    self._p(a.status, "label"),
                    self._p("TAX REGIME", "card_label"),
                    self._p(a.tax_regime, "label"),
                ],
            ],
            colWidths=[29 * mm, 45 * mm, 29 * mm, 45 * mm],
            hAlign="LEFT",
        )
        metadata.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), LIGHT_GREY),
                    ("BOX", (0, 0), (-1, -1), 0.4, LINE_GREY),
                    ("INNERGRID", (0, 0), (-1, -1), 0.3, MID_GREY),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 7),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        return [
            Spacer(1, 35 * mm),
            Paragraph(f"{self._safe(form_name)}  /  CONFIDENTIAL COMPUTATION", self.styles["cover_eyebrow"]),
            Paragraph("COMPUTATION OF TOTAL INCOME<br/>&amp; TAX LIABILITY", self.styles["cover_title"]),
            Spacer(1, 5 * mm),
            Paragraph(
                f"Assessment Year {self._safe(a.assessment_year)}",
                self.styles["cover_subtitle"],
            ),
            Spacer(1, 23 * mm),
            identity_card,
            Spacer(1, 5 * mm),
            metadata,
            Spacer(1, 22 * mm),
            Paragraph("PREPARED FROM THE ELECTRONIC INCOME TAX RETURN JSON", self.styles["cover_note"]),
            Spacer(1, 3 * mm),
            Paragraph(
                "Suitable for financial review and record-keeping, subject to verification against the filed return and supporting documents.",
                self.styles["cover_note"],
            ),
            PageBreak(),
        ]

    def _toc(self) -> list[Flowable]:
        toc = TableOfContents()
        toc.levelStyles = [
            self.styles["toc"],
            ParagraphStyle("TOCSubEntry", parent=self.styles["toc"], leftIndent=20, firstLineIndent=-8, fontSize=8),
        ]
        return [
            Paragraph("REPORT CONTENTS", self.styles["toc_title"]),
            HRFlowable(width="100%", thickness=2.2, color=SAFFRON, hAlign="LEFT"),
            Spacer(1, 6 * mm),
            toc,
            PageBreak(),
        ]

    def _property_block(self, prop: Property) -> list[Flowable]:
        info = Table(
            [
                [self._p("Property No.", "label"), self._p(prop.number), self._p("Ownership", "label"), self._p(format_percentage(prop.ownership_percent))],
                [self._p("Property Address", "label"), self._p(prop.address), self._p("Occupancy", "label"), self._p(prop.occupancy)],
            ],
            colWidths=[30 * mm, 63 * mm, 24 * mm, 53 * mm],
        )
        info.setStyle(
            TableStyle(
                [
                    ("GRID", (0, 0), (-1, -1), 0.3, LINE_GREY),
                    ("BACKGROUND", (0, 0), (0, -1), LIGHT_GREY),
                    ("BACKGROUND", (2, 0), (2, -1), LIGHT_GREY),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        rows = [
            ("Annual Lettable Value", prop.annual_lettable_value),
            ("Less: Municipal Taxes", -abs(prop.municipal_taxes)),
            ("Less: Unrealized Rent", -abs(prop.unrealized_rent)),
            ("Net Annual Value", prop.net_annual_value),
            ("Less: Standard Deduction u/s 24(a)", -abs(prop.standard_deduction)),
            ("Less: Interest u/s 24(b)", -abs(prop.interest_24b)),
            ("Income from House Property", prop.income),
        ]
        return [
            Paragraph(f"Property {prop.number}", self.styles["heading2"]),
            info,
            Spacer(1, 2 * mm),
            self._financial_table(rows, total_rows=(3, 6)),
            Spacer(1, 3 * mm),
        ]

    def _report_body(self, report: ComputationReport) -> list[Flowable]:
        i, t, r, losses = report.income, report.tax, report.refund, report.losses
        deduction_rows = (
            [(detail.section, detail.amount) for detail in report.deduction_details]
            if report.deduction_details
            else [
                ("80C", i.deduction_80c),
                ("80CCD", i.deduction_80ccd),
                ("80D", i.deduction_80d),
                ("80G", i.deduction_80g),
                ("80TTA", i.deduction_80tta),
                ("80TTB", i.deduction_80ttb),
            ]
        )
        deduction_rows.append(("Total Deductions", i.total_deductions))
        tax_rows = [
            ("Tax on Normal Income", t.normal_income_tax),
            ("Tax on Special Rate Income", t.special_rate_tax),
            ("Surcharge", t.surcharge),
            ("Health & Education Cess", t.cess),
            ("Gross Tax Liability", t.gross_tax_liability),
            ("Less: Rebate u/s 87A", -abs(t.rebate_87a)),
        ]
        for label, amount in (
            ("Less: Relief u/s 89", t.relief_89),
            ("Less: Foreign Tax Relief u/s 90", t.relief_90),
            ("Less: Foreign Tax Relief u/s 91", t.relief_91),
            ("Less: Marginal Relief", t.marginal_relief),
            ("Less: AMT Credit", t.amt_credit),
        ):
            if amount:
                tax_rows.append((label, -abs(amount)))
        tax_rows.extend(
            [
                ("Net Tax", t.net_tax),
                ("Interest u/s 234A", t.interest_234a),
                ("Interest u/s 234B", t.interest_234b),
                ("Interest u/s 234C", t.interest_234c),
                ("Late Fee u/s 234F", t.late_fee_234f),
                ("Total Tax Liability", t.total_tax_liability),
            ]
        )
        tax_total_rows = tuple(
            index
            for index, (label, _) in enumerate(tax_rows)
            if label in {"Gross Tax Liability", "Net Tax", "Total Tax Liability"}
        )
        story: list[Flowable] = [
            Paragraph("COMPUTATION OVERVIEW", self.styles["heading1"]),
            self._identity_table(report),
            Spacer(1, 4 * mm),
            self._summary_cards(report),
            Spacer(1, 5 * mm),
            self._section_band("A", "Income from House Property"),
        ]
        if report.properties:
            for prop in report.properties:
                story.append(KeepTogether(self._property_block(prop)))
        else:
            story.extend([Spacer(1, 2 * mm), self._p("No property detail schedule was found in the source JSON.", "small"), Spacer(1, 2 * mm)])
        story.extend(
            [
                self._financial_table([("Total Income from House Property", i.house_property)], total_rows=(0,)),
                Spacer(1, 4 * mm),
            ]
        )
        form_name = str(report.important_values.get("ITR form", ""))
        has_business = form_name in {"ITR-3", "ITR-4"} or any(
            (
                i.business_income,
                report.business.turnover,
                report.business.gross_receipts,
                report.business.business_income,
            )
        )
        if has_business:
            business = report.business
            story.extend(
                [
                    KeepTogether(
                        [
                            self._section_band("BP", "Profits and Gains from Business / Profession"),
                            Spacer(1, 2 * mm),
                            self._financial_table(
                                [
                                    ("Gross Turnover", business.turnover),
                                    ("Gross Professional Receipts", business.gross_receipts),
                                    ("Digital / Banking Receipts", business.digital_receipts),
                                    ("Cash Receipts", business.cash_receipts),
                                    ("Gross Profit", business.gross_profit),
                                    ("Less: Business Expenses", -abs(business.expenses)),
                                    ("Net Profit", business.net_profit),
                                    ("Presumptive Income u/s 44AD", business.presumptive_44ad),
                                    ("Presumptive Income u/s 44ADA", business.presumptive_44ada),
                                    ("Presumptive Income u/s 44AE", business.presumptive_44ae),
                                    ("Income from Business / Profession", i.business_income),
                                ],
                                total_rows=(6, 10),
                            ),
                        ]
                    ),
                    Spacer(1, 4 * mm),
                ]
            )
        story.extend(
            [
                KeepTogether(
                    [
                        self._section_band("B", "Capital Gains"),
                        Spacer(1, 2 * mm),
                        self._financial_table(
                            [
                                ("Short Term Capital Gain", i.short_term_capital_gain),
                                ("Long Term Capital Gain", i.long_term_capital_gain),
                                ("Short Term Capital Loss Carried Forward", losses.short_term_capital_loss),
                                ("Long Term Capital Loss Carried Forward", losses.long_term_capital_loss),
                                ("Total Capital Gains", i.capital_gains),
                            ],
                            total_rows=(4,),
                        ),
                    ]
                ),
                Spacer(1, 4 * mm),
                KeepTogether(
                    [
                        self._section_band("C", "Income from Other Sources"),
                        Spacer(1, 2 * mm),
                        self._financial_table(
                            [
                                ("Savings Interest", i.savings_interest),
                                ("FD Interest", i.fd_interest),
                                ("Dividend", i.dividend),
                                ("Other Income", i.other_income),
                                ("Gross Income from Other Sources", i.other_sources),
                            ],
                            total_rows=(4,),
                        ),
                    ]
                ),
                Spacer(1, 4 * mm),
                KeepTogether(
                    [
                        self._section_band("D", "Gross Total Income"),
                        Spacer(1, 2 * mm),
                        self._financial_table(
                            [
                                ("Income from Salary", i.salary),
                                ("Income from House Property", i.house_property),
                                ("Profits and Gains from Business / Profession", i.business_income),
                                ("Capital Gains", i.capital_gains),
                                ("Other Sources", i.other_sources),
                                ("Gross Total Income", i.gross_total_income),
                            ],
                            total_rows=(5,),
                        ),
                    ]
                ),
                Spacer(1, 4 * mm),
                KeepTogether(
                    [
                        self._section_band("E", "Chapter VI-A Deductions"),
                        Spacer(1, 2 * mm),
                        self._financial_table(
                            deduction_rows,
                            total_rows=(len(deduction_rows) - 1,),
                        ),
                    ]
                ),
                Spacer(1, 4 * mm),
                KeepTogether(
                    [
                        self._section_band("F", "Total Income"),
                        Spacer(1, 2 * mm),
                        self._financial_table(
                            [("Total Income", i.total_income), ("Rounded off u/s 288A", i.rounded_total_income)],
                            total_rows=(1,),
                        ),
                    ]
                ),
                Spacer(1, 4 * mm),
                KeepTogether(
                    [
                        self._section_band("G", "Tax Computation"),
                        Spacer(1, 2 * mm),
                        self._financial_table(
                            tax_rows,
                            total_rows=tax_total_rows,
                        ),
                    ]
                ),
                Spacer(1, 4 * mm),
                KeepTogether(
                    [
                        self._section_band("H", "Taxes Paid"),
                        Spacer(1, 2 * mm),
                        self._financial_table(
                            [
                                ("Advance Tax", r.advance_tax),
                                ("Self Assessment Tax", r.self_assessment_tax),
                                ("TDS", r.tds),
                                ("TCS", r.tcs),
                                ("Total Taxes Paid", r.total_taxes_paid),
                            ],
                            total_rows=(4,),
                        ),
                    ]
                ),
                Spacer(1, 4 * mm),
                KeepTogether(
                    [
                        self._section_band("I", "Refund / Demand"),
                        Spacer(1, 2 * mm),
                        self._financial_table(
                            [("Refund Due", r.refund_due), ("Tax Payable", r.tax_payable)],
                            total_rows=((0,) if r.refund_due else (1,)),
                        ),
                    ]
                ),
                Spacer(1, 4 * mm),
                KeepTogether(
                    [
                        self._section_band("J", "Loss Carried Forward"),
                        Spacer(1, 2 * mm),
                        self._financial_table(
                            [
                                ("House Property Loss", losses.house_property_loss),
                                ("Short Term Capital Loss", losses.short_term_capital_loss),
                                ("Long Term Capital Loss", losses.long_term_capital_loss),
                                ("Business Loss", losses.business_loss),
                            ]
                        ),
                    ]
                ),
                Spacer(1, 6 * mm),
                Paragraph("PROPERTY SUMMARY", self.styles["heading1"]),
            ]
        )
        property_rows = [
            [
                self._p("NO.", "band"),
                self._p("PROPERTY ADDRESS", "band"),
                self._p("OCCUPANCY", "band"),
                self._p("OWNERSHIP", "band"),
                self._p("INCOME", "band"),
            ]
        ]
        for prop in report.properties:
            property_rows.append(
                [self._p(prop.number), self._p(prop.address), self._p(prop.occupancy), self._p(format_percentage(prop.ownership_percent)), self._amount(prop.income)]
            )
        if len(property_rows) == 1:
            property_rows.append([self._p("-"), self._p("No property schedule found"), self._p("-"), self._p("-"), self._amount(0)])
        property_table = Table(property_rows, colWidths=[12 * mm, 76 * mm, 31 * mm, 22 * mm, 29 * mm], repeatRows=1)
        property_table.setStyle(self._summary_table_style())
        supplementary: list[Flowable] = []
        if report.tax_credits:
            supplementary.extend(
                [
                    Spacer(1, 6 * mm),
                    Paragraph("TAX CREDIT DETAILS", self.styles["heading1"]),
                    self._tax_credit_table(report),
                ]
            )
        if report.bank_accounts:
            supplementary.extend(
                [
                    Spacer(1, 6 * mm),
                    Paragraph("BANK ACCOUNTS", self.styles["heading1"]),
                    self._bank_account_table(report),
                ]
            )
        schedule_appendix: list[Flowable] = []
        if report.schedules:
            schedule_appendix.extend(
                [
                    Spacer(1, 7 * mm),
                    Paragraph("POPULATED SCHEDULE INVENTORY", self.styles["heading1"]),
                    self._schedule_inventory_table(report),
                ]
            )
        story.extend(
            [
                property_table,
                Spacer(1, 6 * mm),
                Paragraph("TAX SUMMARY", self.styles["heading1"]),
                self._financial_table(
                    [
                        ("Gross Total Income", i.gross_total_income),
                        ("Total Deductions", -abs(i.total_deductions)),
                        ("Rounded Total Income", i.rounded_total_income),
                        ("Total Tax Liability", t.total_tax_liability),
                        ("Total Taxes Paid", r.total_taxes_paid),
                    ],
                    total_rows=(2, 3, 4),
                ),
                Spacer(1, 6 * mm),
                Paragraph("REFUND SUMMARY", self.styles["heading1"]),
                self._financial_table(
                    [("Refund Due", r.refund_due), ("Tax Payable", r.tax_payable)],
                    total_rows=((0,) if r.refund_due else (1,)),
                ),
                *supplementary,
                PageBreak(),
                Paragraph("APPENDIX - IMPORTANT VALUES EXTRACTED", self.styles["heading1"]),
                self._appendix_table(report),
                *schedule_appendix,
                Spacer(1, 8 * mm),
                Paragraph("IMPORTANT NOTICE", self.styles["heading1"]),
                self._notice_box(),
            ]
        )
        return story

    def _tax_credit_table(self, report: ComputationReport) -> Table:
        rows = [
            [
                self._p("CATEGORY", "band"),
                self._p("DEDUCTOR / SOURCE", "band"),
                self._p("IDENTIFIER", "band"),
                self._p("GROSS AMOUNT", "band"),
                self._p("TAX CREDIT", "band"),
            ]
        ]
        rows.extend(
            [
                self._p(entry.category),
                self._p(entry.deductor),
                self._p(entry.identifier),
                self._amount(entry.gross_amount),
                self._amount(entry.tax_amount, bold=True),
            ]
            for entry in report.tax_credits
        )
        table = Table(rows, colWidths=[29 * mm, 55 * mm, 29 * mm, 28 * mm, 29 * mm], repeatRows=1)
        table.setStyle(self._summary_table_style())
        return table

    def _bank_account_table(self, report: ComputationReport) -> Table:
        rows = [
            [
                self._p("BANK", "band"),
                self._p("IFSC", "band"),
                self._p("ACCOUNT", "band"),
                self._p("TYPE", "band"),
                self._p("REFUND", "band"),
            ]
        ]
        rows.extend(
            [
                self._p(account.bank_name),
                self._p(account.ifsc),
                self._p(account.masked_account_number),
                self._p(account.account_type),
                self._p("Selected" if account.selected_for_refund else "-"),
            ]
            for account in report.bank_accounts
        )
        table = Table(rows, colWidths=[48 * mm, 33 * mm, 34 * mm, 31 * mm, 24 * mm], repeatRows=1)
        table.setStyle(self._summary_table_style())
        return table

    def _schedule_inventory_table(self, report: ComputationReport) -> Table:
        rows = [[self._p("SCHEDULE", "band"), self._p("POPULATED FIELDS", "band")]]
        rows.extend(
            [self._p(schedule.name), self._p(schedule.populated_fields, "right")]
            for schedule in report.schedules
        )
        table = Table(rows, colWidths=[135 * mm, 35 * mm], repeatRows=1)
        table.setStyle(self._summary_table_style())
        return table

    @staticmethod
    def _summary_table_style() -> TableStyle:
        return TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY_SOFT),
                ("BOX", (0, 0), (-1, -1), 0.45, LINE_GREY),
                ("INNERGRID", (0, 0), (-1, -1), 0.25, MID_GREY),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )

    def _appendix_table(self, report: ComputationReport) -> Table:
        rows = [[self._p("FIELD", "band"), self._p("EXTRACTED VALUE", "band")]]
        rows.extend([self._p(key), self._p(value)] for key, value in report.important_values.items())
        table = Table(rows, colWidths=[55 * mm, 115 * mm], repeatRows=1)
        table.setStyle(self._summary_table_style())
        return table

    def _notice_box(self) -> Table:
        notice = (
            "Prepared from Income Tax Return JSON. This report is for informational purposes only and is not a "
            "certificate issued by the Income Tax Department or a Chartered Accountant. Values should be checked "
            "against the filed return, acknowledgements, Form 26AS/AIS and supporting records before reliance."
        )
        table = Table([[self._p(notice, "small")]], colWidths=[170 * mm])
        table.setStyle(
            TableStyle(
                [
                    ("BOX", (0, 0), (-1, -1), 0.6, LINE_GREY),
                    ("BACKGROUND", (0, 0), (-1, -1), SAFFRON_LIGHT),
                    ("LINEBEFORE", (0, 0), (0, -1), 3, SAFFRON),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (-1, -1), 8),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ]
            )
        )
        return table

    def generate(self, report: ComputationReport, output_path: str | Path) -> Path:
        """Build the final PDF and return its resolved path."""

        output = Path(output_path)
        output.parent.mkdir(parents=True, exist_ok=True)
        doc = ComputationDocTemplate(
            str(output),
            report,
            pagesize=A4,
            rightMargin=16 * mm,
            leftMargin=16 * mm,
            topMargin=17 * mm,
            bottomMargin=17 * mm,
            title="Computation of Total Income & Tax Liability",
            author="Generated from ITR JSON",
            subject=f"Income tax computation for AY {report.assessee.assessment_year}",
        )
        doc.addPageTemplates([PageTemplate(id="report", frames=[self._page_frame()], onPage=self._draw_page)])
        story = [*self._cover(report), *self._toc(), *self._report_body(report)]
        LOGGER.info("Generating computation PDF: %s", output)
        doc.multiBuild(story)
        return output.resolve()


def generate_pdf(report: ComputationReport, output_path: str | Path) -> Path:
    """Convenience wrapper around :class:`PDFGenerator`."""

    return PDFGenerator().generate(report, output_path)
