"""Parser for Income Tax Department ITR-1 JSON files."""

from __future__ import annotations

import json
import logging
from collections.abc import Mapping
from decimal import Decimal
from pathlib import Path
from typing import Any

import parser as common
from models import ComputationReport, Property, ZERO

LOGGER = logging.getLogger(__name__)
ITRParseError = common.ITRParseError


def _payload(data: Mapping[str, Any]) -> Mapping[str, Any]:
    itr = data.get("ITR")
    if not isinstance(itr, Mapping) or not isinstance(itr.get("ITR1"), Mapping):
        raise ITRParseError("Expected an ITR-1 JSON file with root path ITR.ITR1.")
    return itr["ITR1"]


def _other_source_breakup(payload: Mapping[str, Any], total: Decimal) -> tuple[Decimal, Decimal, Decimal, Decimal]:
    """Split ITR-1 other-source rows into report categories."""

    income = payload.get("ITR1_IncomeDeductions", {})
    others = income.get("OthersInc", {}) if isinstance(income, Mapping) else {}
    details = others.get("OthersIncDtlsOthSrc", []) if isinstance(others, Mapping) else []
    if isinstance(details, Mapping):
        details = [details]
    savings = ZERO
    deposits = ZERO
    dividend = ZERO
    classified_other = ZERO
    if isinstance(details, list):
        for row in details:
            if not isinstance(row, Mapping):
                continue
            amount = common.to_decimal(
                row.get("OthSrcOthAmount", row.get("Amount", row.get("Income", 0)))
            )
            code = str(row.get("OthSrcNatureDesc", "")).upper()
            description = str(row.get("OthSrcOthNatOfInc", "")).upper()
            combined = f"{code} {description}"
            if code == "SAV" or "SAVING" in combined:
                savings += amount
            elif code in {"DIV", "DIVIDEND"} or "DIVIDEND" in combined:
                dividend += amount
            elif code in {"FD", "IFD", "DEP", "TERM"} or any(
                token in combined for token in ("FIXED DEPOSIT", "TERM DEPOSIT", "FD INTEREST")
            ):
                deposits += amount
            else:
                classified_other += amount
    classified = savings + deposits + dividend + classified_other
    if classified < total:
        classified_other += total - classified
    return savings, deposits, dividend, classified_other


def _house_property(payload: Mapping[str, Any], total: Decimal) -> list[Property]:
    """Build the single-property computation permitted by ITR-1."""

    income = payload.get("ITR1_IncomeDeductions", {})
    if not isinstance(income, Mapping):
        return []
    annual_value = common._money(income, "AnnualValue", "AnnualLetableValue", "GrossAnnualValue")
    municipal = common._money(income, "MunicipalTaxes", "LocalTaxes")
    unrealized = common._money(income, "RentNotRealized", "UnrealizedRent")
    nav = common._money(income, "NetAnnualValue", "BalanceALV")
    standard = common._money(income, "StandardDeduction", "ThirtyPercentOfBalance")
    interest = common._money(income, "InterestPayable", "IntOnBorwCap", "InterestUs24b")
    if not any((annual_value, municipal, unrealized, nav, standard, interest, total)):
        return []
    if not nav and annual_value:
        nav = annual_value - municipal - unrealized
    if not standard and nav > 0:
        standard = nav * Decimal("0.30")
    return [
        Property(
            number=1,
            address="Single house property reported in ITR-1",
            ownership_percent=Decimal("100"),
            occupancy="As reported in ITR-1",
            annual_lettable_value=annual_value,
            municipal_taxes=municipal,
            unrealized_rent=unrealized,
            net_annual_value=nav,
            standard_deduction=standard,
            interest_24b=interest,
            income=total,
        )
    ]


def parse_itr1_data(data: Mapping[str, Any], source_filename: str = "") -> ComputationReport:
    """Map a decoded ITR-1 utility JSON object to shared report models."""

    payload = _payload(data)
    report = common.parse_itr_data(data, source_filename)
    income_data = payload.get("ITR1_IncomeDeductions", {})
    if not isinstance(income_data, Mapping):
        income_data = {}

    income = report.income
    income.salary = common._money(income_data, "IncomeFromSal", "IncomeFromSalary", "Salaries")
    income.house_property = common._money(
        income_data,
        "TotalIncomeChargeableUnHP",
        "IncomeFromHP",
        "IncomeUnderHeadHouseProperty",
    )
    income.capital_gains = ZERO
    income.short_term_capital_gain = ZERO
    income.long_term_capital_gain = ZERO
    income.other_sources = common._money(income_data, "IncomeOthSrc", "IncomeFromOtherSources")
    savings, deposits, dividend, other = _other_source_breakup(payload, income.other_sources)
    income.savings_interest = savings
    income.fd_interest = deposits
    income.dividend = dividend
    income.other_income = other
    income.gross_total_income = common._money(income_data, "GrossTotIncome", "GrossTotalIncome")
    income.total_income = common._money(income_data, "TotalIncome")
    income.rounded_total_income = income.total_income

    deductions = income_data.get("DeductUndChapVIA", {})
    if not isinstance(deductions, Mapping):
        deductions = income_data
    income.deduction_80c = common._money(deductions, "Section80C")
    income.deduction_80ccd = (
        common._money(deductions, "Section80CCDEmployeeOrSE")
        + common._money(deductions, "Section80CCD1B")
        + common._money(deductions, "Section80CCDEmployer")
    )
    income.deduction_80d = common._money(deductions, "Section80D")
    income.deduction_80g = common._money(deductions, "Section80G")
    income.deduction_80tta = common._money(deductions, "Section80TTA")
    income.deduction_80ttb = common._money(deductions, "Section80TTB")
    income.total_deductions = common._money(deductions, "TotalChapVIADeductions")

    report.properties = _house_property(payload, income.house_property)

    tax_data = payload.get("ITR1_TaxComputation", {})
    if not isinstance(tax_data, Mapping):
        tax_data = {}
    tax = report.tax
    tax.normal_income_tax = common._money(tax_data, "TotalTaxPayable", "TaxAtNormalRates")
    tax.special_rate_tax = ZERO
    tax.surcharge = common._money(tax_data, "Surcharge")
    tax.cess = common._money(tax_data, "EducationCess", "HealthEducationCess")
    tax.gross_tax_liability = common._money(tax_data, "GrossTaxLiability")
    if not tax.gross_tax_liability:
        tax.gross_tax_liability = tax.normal_income_tax + tax.surcharge + tax.cess
    tax.rebate_87a = common._money(tax_data, "Rebate87A")
    tax.net_tax = common._money(tax_data, "NetTaxLiability", "TaxPayableOnRebate")
    interest = tax_data.get("IntrstPay", {})
    if not isinstance(interest, Mapping):
        interest = tax_data
    tax.interest_234a = common._money(interest, "IntrstPayUs234A", "Interest234A")
    tax.interest_234b = common._money(interest, "IntrstPayUs234B", "Interest234B")
    tax.interest_234c = common._money(interest, "IntrstPayUs234C", "Interest234C")
    tax.late_fee_234f = common._money(interest, "LateFilingFee234F", "LateFee234F")
    tax.total_tax_liability = common._money(tax_data, "TotTaxPlusIntrstPay", "TotalTaxLiability")

    if report.assessee.residential_status == "Not available":
        report.assessee.residential_status = "Resident (ITR-1 eligibility)"
    report.important_values["ITR form"] = "ITR-1"
    report.important_values["House properties parsed"] = len(report.properties)
    report.important_values["Other-source detail rows parsed"] = sum(
        1
        for _ in (
            income_data.get("OthersInc", {}).get("OthersIncDtlsOthSrc", [])
            if isinstance(income_data.get("OthersInc"), Mapping)
            else []
        )
    )
    return report


def parse_itr1_json(path: str | Path) -> ComputationReport:
    """Read and parse an Income Tax Department ITR-1 JSON file."""

    source = Path(path)
    if not source.exists():
        raise FileNotFoundError(f"ITR-1 JSON file not found: {source}")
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
        raise ITRParseError("The ITR-1 JSON root must be an object.")
    LOGGER.info("Parsing ITR-1 JSON: %s", source)
    return parse_itr1_data(data, source.name)


parse_itr_data = parse_itr1_data
parse_itr_json = parse_itr1_json

__all__ = ["ITRParseError", "parse_itr1_data", "parse_itr1_json", "parse_itr_data", "parse_itr_json"]
