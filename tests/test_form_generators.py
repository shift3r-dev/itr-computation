"""Tests for the named ITR-1 and ITR-2 parser interfaces."""

from decimal import Decimal

from itr1_parser import ITRParseError, parse_itr1_data
from itr2_parser import parse_itr2_data
from itr3_parser import parse_itr3_data
from itr4_parser import parse_itr4_data


def _itr1_payload() -> dict:
    return {
        "ITR": {
            "ITR1": {
                "Form_ITR1": {"FormName": "ITR-1", "AssessmentYear": "2026"},
                "PersonalInfo": {
                    "Status": "I",
                    "AssesseeName": {"FirstName": "TEST", "SurNameOrOrgName": "ASSESSEE"},
                    "PAN": "ABCDE1234F",
                },
                "FilingStatus": {"OptOutNewTaxRegime": "N", "ReturnFileSec": 11},
                "ITR1_IncomeDeductions": {
                    "IncomeFromSal": 500000,
                    "TotalIncomeChargeableUnHP": -25000,
                    "OthersInc": {
                        "OthersIncDtlsOthSrc": [
                            {"OthSrcNatureDesc": "SAV", "OthSrcOthAmount": 6000},
                            {
                                "OthSrcNatureDesc": "OTH",
                                "OthSrcOthNatOfInc": "Tuition income",
                                "OthSrcOthAmount": 12000,
                            },
                        ]
                    },
                    "IncomeOthSrc": 18000,
                    "GrossTotIncome": 493000,
                    "DeductUndChapVIA": {"Section80C": 50000, "TotalChapVIADeductions": 50000},
                    "TotalIncome": 443000,
                },
                "ITR1_TaxComputation": {
                    "TotalTaxPayable": 15000,
                    "Rebate87A": 15000,
                    "NetTaxLiability": 0,
                    "TotTaxPlusIntrstPay": 0,
                },
                "TaxPaid": {"TaxesPaid": {"TDS": 20000, "TotalTaxesPaid": 20000}},
                "Refund": {"RefundDue": 20000},
            }
        }
    }


def test_itr1_parser_maps_simplified_income_and_other_sources() -> None:
    report = parse_itr1_data(_itr1_payload(), "itr1.json")
    assert report.important_values["ITR form"] == "ITR-1"
    assert report.income.salary == Decimal("500000")
    assert report.income.house_property == Decimal("-25000")
    assert report.income.savings_interest == Decimal("6000")
    assert report.income.other_income == Decimal("12000")
    assert report.income.deduction_80c == Decimal("50000")
    assert report.tax.normal_income_tax == Decimal("15000")
    assert report.refund.refund_due == Decimal("20000")


def test_form_specific_parsers_reject_wrong_form() -> None:
    try:
        parse_itr2_data(_itr1_payload())
    except ITRParseError:
        return
    raise AssertionError("ITR-2 parser accepted an ITR-1 payload")


def test_itr3_parser_extracts_business_income() -> None:
    payload = {
        "ITR": {
            "ITR3": {
                "Form_ITR3": {"FormName": "ITR-3", "AssessmentYear": "2025"},
                "PartA_GEN1": {
                    "PersonalInfo": {"PAN": "ABCDE1234F", "AssesseeName": "BUSINESS TEST"}
                },
                "ITR3ScheduleBP": {"IncChrgUnHdProftGain": 725000},
                "PartB-TI": {"ProfBusGain": 725000, "GrossTotalIncome": 725000, "TotalIncome": 725000},
            }
        }
    }
    report = parse_itr3_data(payload)
    assert report.income.business_income == Decimal("725000")
    assert report.business.business_income == Decimal("725000")
    assert report.important_values["ITR form"] == "ITR-3"


def test_itr4_parser_extracts_presumptive_income() -> None:
    payload = {
        "ITR": {
            "ITR4": {
                "Form_ITR4": {"FormName": "ITR-4", "AssessmentYear": "2025"},
                "PersonalInfo": {"PAN": "ABCDE1234F", "AssesseeName": "PRESUMPTIVE TEST"},
                "ScheduleBP": {
                    "PersumptiveInc44AD": {
                        "GrsTotalTrnOver": 2000000,
                        "TotPersumptiveInc44AD": 160000,
                    }
                },
                "IncomeDeductions": {
                    "IncomeFromBusinessProf": 160000,
                    "GrossTotIncome": 160000,
                    "TotalIncome": 160000,
                },
            }
        }
    }
    report = parse_itr4_data(payload)
    assert report.business.turnover == Decimal("2000000")
    assert report.business.presumptive_44ad == Decimal("160000")
    assert report.income.business_income == Decimal("160000")
