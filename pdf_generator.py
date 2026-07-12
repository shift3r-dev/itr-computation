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

NAVY = colors.HexColor("#243746")
SLATE = colors.HexColor("#4B5D6B")
MID_GREY = colors.HexColor("#D9DEE2")
LIGHT_GREY = colors.HexColor("#F3F5F6")
ALT_GREY = colors.HexColor("#FAFBFB")
LINE_GREY = colors.HexColor("#AEB7BE")
WHITE = colors.white
GREEN = colors.HexColor("#1F6D55")
RED = colors.HexColor("#9B3C3C")


def _register_currency_font() -> str:
    """Register a Helvetica-like Unicode font for the rupee glyph."""

    candidates = (
        Path("C:/Windows/Fonts/arial.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        Path("/Library/Fonts/Arial Unicode.ttf"),
    )
    for candidate in candidates:
        if candidate.exists():
            try:
                pdfmetrics.registerFont(TTFont("Helvetica-Rupee", str(candidate)))
                return "Helvetica-Rupee"
            except Exception:  # pragma: no cover - platform/font dependent
                LOGGER.warning("Could not register currency font %s", candidate, exc_info=True)
    LOGGER.warning("No Unicode currency font found; falling back to 'Rs.' labels.")
    return "Helvetica"


CURRENCY_FONT = _register_currency_font()
CURRENCY_SYMBOL = "₹" if CURRENCY_FONT != "Helvetica" else "Rs. "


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
                fontSize=8.5,
                leading=11,
                textColor=NAVY,
                spaceAfter=2,
            ),
            "small": ParagraphStyle(
                "ReportSmall",
                parent=base["BodyText"],
                fontName="Helvetica",
                fontSize=7.2,
                leading=9,
                textColor=SLATE,
            ),
            "label": ParagraphStyle(
                "ReportLabel",
                parent=base["BodyText"],
                fontName="Helvetica-Bold",
                fontSize=8.2,
                leading=10,
                textColor=NAVY,
            ),
            "amount": ParagraphStyle(
                "ReportAmount",
                parent=base["BodyText"],
                fontName=CURRENCY_FONT,
                fontSize=8.4,
                leading=10,
                alignment=TA_RIGHT,
                textColor=NAVY,
            ),
            "heading1": ParagraphStyle(
                "ReportHeading1",
                parent=base["Heading1"],
                fontName="Helvetica-Bold",
                fontSize=10,
                leading=13,
                textColor=NAVY,
                spaceBefore=7,
                spaceAfter=5,
                keepWithNext=True,
            ),
            "heading2": ParagraphStyle(
                "ReportHeading2",
                parent=base["Heading2"],
                fontName="Helvetica-Bold",
                fontSize=9,
                leading=11,
                textColor=NAVY,
                spaceBefore=5,
                spaceAfter=4,
                keepWithNext=True,
            ),
            "cover_title": ParagraphStyle(
                "CoverTitle",
                parent=base["Title"],
                fontName="Helvetica-Bold",
                fontSize=22,
                leading=28,
                alignment=TA_CENTER,
                textColor=NAVY,
            ),
            "cover_subtitle": ParagraphStyle(
                "CoverSubtitle",
                parent=base["BodyText"],
                fontName="Helvetica",
                fontSize=11,
                leading=16,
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
                fontSize=10,
                leading=13,
                textColor=NAVY,
                spaceAfter=5,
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

    def _amount(self, value: Any) -> Paragraph:
        return Paragraph(format_amount(value, CURRENCY_SYMBOL), self.styles["amount"])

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
        if doc.page > 1:
            canvas.setFillColor(NAVY)
            canvas.rect(16 * mm, height - 18 * mm, width - 32 * mm, 8 * mm, fill=1, stroke=0)
            canvas.setFillColor(WHITE)
            canvas.setFont("Helvetica-Bold", 8.5)
            canvas.drawString(19 * mm, height - 13.2 * mm, "COMPUTATION OF TOTAL INCOME & TAX LIABILITY")
            canvas.setFont("Helvetica", 7.5)
            form_name = str(doc.report.important_values.get("ITR form", "ITR"))
            canvas.drawRightString(
                width - 19 * mm,
                height - 13.2 * mm,
                f"{form_name} | AY {doc.report.assessee.assessment_year}",
            )
        canvas.setStrokeColor(LINE_GREY)
        canvas.setLineWidth(0.35)
        canvas.line(16 * mm, 15.5 * mm, width - 16 * mm, 15.5 * mm)
        canvas.setFillColor(SLATE)
        canvas.setFont("Helvetica", 5.7)
        canvas.drawString(16 * mm, 11.7 * mm, "Prepared from Income Tax Return JSON.")
        canvas.drawString(
            16 * mm,
            8.7 * mm,
            "This report is for informational purposes only and is not a certificate issued by the Income Tax Department or a Chartered Accountant.",
        )
        canvas.setFont("Helvetica", 6.4)
        canvas.drawRightString(width - 16 * mm, 11.7 * mm, f"Page {doc.page}")
        canvas.restoreState()

    def _section_band(self, letter: str, title: str) -> Table:
        table = Table(
            [[self._p(letter, "label"), self._p(title.upper(), "label")]],
            colWidths=[12 * mm, 158 * mm],
        )
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), MID_GREY),
                    ("BOX", (0, 0), (-1, -1), 0.55, NAVY),
                    ("INNERGRID", (0, 0), (-1, -1), 0.3, LINE_GREY),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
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
            ("BOX", (0, 0), (-1, -1), 0.45, LINE_GREY),
            ("INNERGRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#DDE2E5")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]
        for index in range(len(rows)):
            style.append(("BACKGROUND", (0, index), (-1, index), ALT_GREY if index % 2 else WHITE))
        for index in total_rows:
            style.extend(
                [
                    ("BACKGROUND", (0, index), (-1, index), MID_GREY),
                    ("FONTNAME", (0, index), (0, index), "Helvetica-Bold"),
                    ("LINEABOVE", (0, index), (-1, index), 0.7, NAVY),
                    ("LINEBELOW", (0, index), (-1, index), 0.7, NAVY),
                ]
            )
            data[index][0] = self._p(rows[index][0], "label")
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
        data = [[self._p(c1, "label"), self._p(c2), self._p(c3, "label"), self._p(c4)] for c1, c2, c3, c4 in rows]
        table = Table(data, colWidths=[31 * mm, 55 * mm, 34 * mm, 50 * mm])
        table.setStyle(
            TableStyle(
                [
                    ("GRID", (0, 0), (-1, -1), 0.35, LINE_GREY),
                    ("BACKGROUND", (0, 0), (0, -1), LIGHT_GREY),
                    ("BACKGROUND", (2, 0), (2, -1), LIGHT_GREY),
                    ("SPAN", (1, 4), (3, 4)),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                    ("TOPPADDING", (0, 0), (-1, -1), 4.5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5),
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
        data = []
        for label, value in items:
            data.append([self._p(label, "small"), self._amount(value)])
        table = Table(data, colWidths=[35 * mm, 48 * mm] * 2)
        arranged = Table(
            [[data[0], data[1]], [data[2], data[3]]],
            colWidths=[84 * mm, 84 * mm],
        )
        arranged.setStyle(
            TableStyle(
                [
                    ("BOX", (0, 0), (-1, -1), 0.45, LINE_GREY),
                    ("INNERGRID", (0, 0), (-1, -1), 0.35, LINE_GREY),
                    ("BACKGROUND", (0, 0), (-1, -1), LIGHT_GREY),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 7),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        return arranged

    def _cover(self, report: ComputationReport) -> list[Flowable]:
        a = report.assessee
        form_name = str(report.important_values.get("ITR form", "ITR"))
        return [
            Spacer(1, 36 * mm),
            HRFlowable(width="28%", thickness=3, color=NAVY, hAlign="CENTER"),
            Spacer(1, 12 * mm),
            Paragraph("COMPUTATION OF TOTAL INCOME<br/>&amp; TAX LIABILITY", self.styles["cover_title"]),
            Spacer(1, 6 * mm),
            Paragraph(
                f"{self._safe(form_name)} &nbsp;|&nbsp; Assessment Year {self._safe(a.assessment_year)}",
                self.styles["cover_subtitle"],
            ),
            Spacer(1, 20 * mm),
            Table(
                [
                    [self._p("NAME OF ASSESSEE", "small")],
                    [Paragraph(self._safe(a.name), ParagraphStyle("CoverName", parent=self.styles["cover_subtitle"], fontName="Helvetica-Bold", fontSize=16, leading=20))],
                    [self._p(f"PAN: {a.pan}", "cover_subtitle")],
                ],
                colWidths=[135 * mm],
                style=TableStyle(
                    [
                        ("BOX", (0, 0), (-1, -1), 0.6, LINE_GREY),
                        ("BACKGROUND", (0, 0), (-1, 0), LIGHT_GREY),
                        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                        ("TOPPADDING", (0, 0), (-1, -1), 8),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                    ]
                ),
                hAlign="CENTER",
            ),
            Spacer(1, 30 * mm),
            Paragraph("Prepared from the electronic Income Tax Return JSON", self.styles["cover_subtitle"]),
            Spacer(1, 4 * mm),
            Paragraph(
                "Suitable for financial review and record-keeping, subject to verification against the filed return and supporting documents.",
                self.styles["small"],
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
            Paragraph("TABLE OF CONTENTS", self.styles["toc_title"]),
            Spacer(1, 5 * mm),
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
        story: list[Flowable] = [
            Paragraph("COMPUTATION STATEMENT", self.styles["heading1"]),
            self._identity_table(report),
            Spacer(1, 4 * mm),
            self._summary_cards(report),
            Spacer(1, 5 * mm),
            self._section_band("A", "Income from House Property"),
        ]
        if report.properties:
            for prop in report.properties:
                story.extend(self._property_block(prop))
        else:
            story.extend([Spacer(1, 2 * mm), self._p("No property detail schedule was found in the source JSON.", "small"), Spacer(1, 2 * mm)])
        story.extend(
            [
                self._financial_table([("Total Income from House Property", i.house_property)], total_rows=(0,)),
                Spacer(1, 4 * mm),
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
                Spacer(1, 4 * mm),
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
                Spacer(1, 4 * mm),
                self._section_band("D", "Gross Total Income"),
                Spacer(1, 2 * mm),
                self._financial_table(
                    [
                        ("Income from Salary", i.salary),
                        ("Income from House Property", i.house_property),
                        ("Capital Gains", i.capital_gains),
                        ("Other Sources", i.other_sources),
                        ("Gross Total Income", i.gross_total_income),
                    ],
                    total_rows=(4,),
                ),
                Spacer(1, 4 * mm),
                KeepTogether(
                    [
                        self._section_band("E", "Chapter VI-A Deductions"),
                        Spacer(1, 2 * mm),
                        self._financial_table(
                            [
                                ("80C", i.deduction_80c),
                                ("80CCD", i.deduction_80ccd),
                                ("80D", i.deduction_80d),
                                ("80G", i.deduction_80g),
                                ("80TTA", i.deduction_80tta),
                                ("80TTB", i.deduction_80ttb),
                                ("Total Deductions", i.total_deductions),
                            ],
                            total_rows=(6,),
                        ),
                    ]
                ),
                Spacer(1, 4 * mm),
                self._section_band("F", "Total Income"),
                Spacer(1, 2 * mm),
                self._financial_table(
                    [("Total Income", i.total_income), ("Rounded off u/s 288A", i.rounded_total_income)],
                    total_rows=(1,),
                ),
                Spacer(1, 4 * mm),
                KeepTogether(
                    [
                        self._section_band("G", "Tax Computation"),
                        Spacer(1, 2 * mm),
                        self._financial_table(
                            [
                                ("Tax on Normal Income", t.normal_income_tax),
                                ("Tax on Special Rate Income", t.special_rate_tax),
                                ("Surcharge", t.surcharge),
                                ("Health & Education Cess", t.cess),
                                ("Gross Tax Liability", t.gross_tax_liability),
                                ("Less: Rebate u/s 87A", -abs(t.rebate_87a)),
                                ("Net Tax", t.net_tax),
                                ("Interest u/s 234A", t.interest_234a),
                                ("Interest u/s 234B", t.interest_234b),
                                ("Interest u/s 234C", t.interest_234c),
                                ("Late Fee u/s 234F", t.late_fee_234f),
                                ("Total Tax Liability", t.total_tax_liability),
                            ],
                            total_rows=(4, 6, 11),
                        ),
                    ]
                ),
                Spacer(1, 4 * mm),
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
                Spacer(1, 6 * mm),
                Paragraph("PROPERTY SUMMARY", self.styles["heading1"]),
            ]
        )
        property_rows = [
            [self._p("No.", "label"), self._p("Address", "label"), self._p("Occupancy", "label"), self._p("Ownership", "label"), self._p("Income", "label")]
        ]
        for prop in report.properties:
            property_rows.append(
                [self._p(prop.number), self._p(prop.address), self._p(prop.occupancy), self._p(format_percentage(prop.ownership_percent)), self._amount(prop.income)]
            )
        if len(property_rows) == 1:
            property_rows.append([self._p("-"), self._p("No property schedule found"), self._p("-"), self._p("-"), self._amount(0)])
        property_table = Table(property_rows, colWidths=[12 * mm, 76 * mm, 31 * mm, 22 * mm, 29 * mm], repeatRows=1)
        property_table.setStyle(self._summary_table_style())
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
                PageBreak(),
                Paragraph("APPENDIX - IMPORTANT VALUES EXTRACTED", self.styles["heading1"]),
                self._appendix_table(report),
                Spacer(1, 8 * mm),
                Paragraph("IMPORTANT NOTICE", self.styles["heading1"]),
                self._notice_box(),
            ]
        )
        return story

    @staticmethod
    def _summary_table_style() -> TableStyle:
        return TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), MID_GREY),
                ("BOX", (0, 0), (-1, -1), 0.45, LINE_GREY),
                ("INNERGRID", (0, 0), (-1, -1), 0.25, LINE_GREY),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )

    def _appendix_table(self, report: ComputationReport) -> Table:
        rows = [[self._p("Field", "label"), self._p("Extracted value", "label")]]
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
                    ("BACKGROUND", (0, 0), (-1, -1), LIGHT_GREY),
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
