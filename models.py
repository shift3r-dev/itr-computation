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
    business_income: Decimal = ZERO
    short_term_capital_gain: Decimal = ZERO
    long_term_capital_gain: Decimal = ZERO
    capital_gains: Decimal = ZERO
    savings_interest: Decimal = ZERO
    fd_interest: Decimal = ZERO
    dividend: Decimal = ZERO
    other_income: Decimal = ZERO
    other_sources: Decimal = ZERO
    agricultural_income: Decimal = ZERO
    exempt_income: Decimal = ZERO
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
    relief_89: Decimal = ZERO
    relief_90: Decimal = ZERO
    relief_91: Decimal = ZERO
    marginal_relief: Decimal = ZERO
    amt_credit: Decimal = ZERO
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
class BusinessSummary:
    """Business, profession and presumptive-income details for ITR-3/4."""

    nature: str = "Not available"
    turnover: Decimal = ZERO
    gross_receipts: Decimal = ZERO
    digital_receipts: Decimal = ZERO
    cash_receipts: Decimal = ZERO
    gross_profit: Decimal = ZERO
    expenses: Decimal = ZERO
    net_profit: Decimal = ZERO
    presumptive_44ad: Decimal = ZERO
    presumptive_44ada: Decimal = ZERO
    presumptive_44ae: Decimal = ZERO
    business_income: Decimal = ZERO
    gst_turnover: Decimal = ZERO
    capital: Decimal = ZERO
    secured_loans: Decimal = ZERO
    unsecured_loans: Decimal = ZERO
    fixed_assets: Decimal = ZERO
    inventories: Decimal = ZERO
    debtors: Decimal = ZERO
    creditors: Decimal = ZERO
    cash_and_bank: Decimal = ZERO
    total_assets: Decimal = ZERO
    total_liabilities: Decimal = ZERO


@dataclass(slots=True)
class BankAccount:
    """Masked bank-account detail extracted from a refund schedule."""

    bank_name: str = "Not available"
    ifsc: str = "Not available"
    account_number: str = "Not available"
    account_type: str = "Not available"
    selected_for_refund: bool = False

    @property
    def masked_account_number(self) -> str:
        """Return only the last four account-number characters."""

        raw = self.account_number.strip()
        if raw in {"", "Not available"}:
            return "Not available"
        return f"XXXX{raw[-4:]}"


@dataclass(slots=True)
class TaxCreditEntry:
    """One TDS, TCS, advance-tax or self-assessment credit entry."""

    category: str = "Tax credit"
    deductor: str = "Not available"
    identifier: str = "Not available"
    gross_amount: Decimal = ZERO
    tax_amount: Decimal = ZERO


@dataclass(slots=True)
class DeductionDetail:
    """One Chapter VI-A deduction extracted from the return."""

    section: str = "Not available"
    description: str = ""
    amount: Decimal = ZERO


@dataclass(slots=True)
class ScheduleInfo:
    """Summary of a populated official ITR schedule."""

    name: str
    populated_fields: int = 0


@dataclass(slots=True)
class ComputationReport:
    """Complete, renderer-ready computation report."""

    assessee: Assessee = field(default_factory=Assessee)
    properties: list[Property] = field(default_factory=list)
    income: IncomeSummary = field(default_factory=IncomeSummary)
    tax: TaxComputation = field(default_factory=TaxComputation)
    refund: RefundSummary = field(default_factory=RefundSummary)
    losses: LossSummary = field(default_factory=LossSummary)
    business: BusinessSummary = field(default_factory=BusinessSummary)
    bank_accounts: list[BankAccount] = field(default_factory=list)
    tax_credits: list[TaxCreditEntry] = field(default_factory=list)
    deduction_details: list[DeductionDetail] = field(default_factory=list)
    schedules: list[ScheduleInfo] = field(default_factory=list)
    important_values: dict[str, Any] = field(default_factory=dict)
    source_filename: str = ""
    warnings: list[str] = field(default_factory=list)
