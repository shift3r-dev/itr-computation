"""Domain models for an ITR-2 computation report.

The PDF layer depends exclusively on these dataclasses.  Keeping the model free
of Income Tax Department schema details makes the renderer testable and allows
the parser to support multiple ITR utility versions.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any


ZERO = Decimal("0")


@dataclass(slots=True)
class Assessee:
    """Identity and filing-period details for the assessee."""

    name: str = "Not available"
    pan: str = "Not available"
    assessment_year: str = "Not available"
    financial_year: str = "Not available"
    status: str = "Individual"
    residential_status: str = "Not available"
    address: str = "Not available"
    date_of_birth: str = "Not available"
    tax_regime: str = "Not available"


@dataclass(slots=True)
class Property:
    """Computation details for one house property."""

    number: int = 1
    address: str = "Not available"
    ownership_percent: Decimal = Decimal("100")
    occupancy: str = "Not available"
    annual_lettable_value: Decimal = ZERO
    municipal_taxes: Decimal = ZERO
    unrealized_rent: Decimal = ZERO
    net_annual_value: Decimal = ZERO
    standard_deduction: Decimal = ZERO
    interest_24b: Decimal = ZERO
    income: Decimal = ZERO


@dataclass(slots=True)
class IncomeSummary:
    """Income heads, deductions and taxable income totals."""

    salary: Decimal = ZERO
    house_property: Decimal = ZERO
    short_term_capital_gain: Decimal = ZERO
    long_term_capital_gain: Decimal = ZERO
    capital_gains: Decimal = ZERO
    savings_interest: Decimal = ZERO
    fd_interest: Decimal = ZERO
    dividend: Decimal = ZERO
    other_income: Decimal = ZERO
    other_sources: Decimal = ZERO
    gross_total_income: Decimal = ZERO
    deduction_80c: Decimal = ZERO
    deduction_80ccd: Decimal = ZERO
    deduction_80d: Decimal = ZERO
    deduction_80g: Decimal = ZERO
    deduction_80tta: Decimal = ZERO
    deduction_80ttb: Decimal = ZERO
    total_deductions: Decimal = ZERO
    total_income: Decimal = ZERO
    rounded_total_income: Decimal = ZERO


@dataclass(slots=True)
class TaxComputation:
    """Tax, interest, fees and final liability."""

    normal_income_tax: Decimal = ZERO
    special_rate_tax: Decimal = ZERO
    surcharge: Decimal = ZERO
    cess: Decimal = ZERO
    gross_tax_liability: Decimal = ZERO
    rebate_87a: Decimal = ZERO
    net_tax: Decimal = ZERO
    interest_234a: Decimal = ZERO
    interest_234b: Decimal = ZERO
    interest_234c: Decimal = ZERO
    late_fee_234f: Decimal = ZERO
    total_tax_liability: Decimal = ZERO


@dataclass(slots=True)
class RefundSummary:
    """Taxes paid and resulting refund or demand."""

    advance_tax: Decimal = ZERO
    self_assessment_tax: Decimal = ZERO
    tds: Decimal = ZERO
    tcs: Decimal = ZERO
    total_taxes_paid: Decimal = ZERO
    refund_due: Decimal = ZERO
    tax_payable: Decimal = ZERO


@dataclass(slots=True)
class LossSummary:
    """Losses eligible to be carried forward."""

    house_property_loss: Decimal = ZERO
    short_term_capital_loss: Decimal = ZERO
    long_term_capital_loss: Decimal = ZERO
    business_loss: Decimal = ZERO


@dataclass(slots=True)
class ComputationReport:
    """Complete, renderer-ready computation report."""

    assessee: Assessee = field(default_factory=Assessee)
    properties: list[Property] = field(default_factory=list)
    income: IncomeSummary = field(default_factory=IncomeSummary)
    tax: TaxComputation = field(default_factory=TaxComputation)
    refund: RefundSummary = field(default_factory=RefundSummary)
    losses: LossSummary = field(default_factory=LossSummary)
    important_values: dict[str, Any] = field(default_factory=dict)
    source_filename: str = ""
    warnings: list[str] = field(default_factory=list)
