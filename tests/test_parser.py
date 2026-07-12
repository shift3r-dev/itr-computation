"""Focused parser tests using a compact ITR-like payload."""

from decimal import Decimal

from formatter import format_amount
from parser import parse_itr_data


def test_parser_handles_optional_and_nested_schedules() -> None:
    payload = {
        "ITR": {
            "FormName": "ITR-2",
            "AssessmentYear": "2025-26",
            "PersonalInfo": {
                "AssesseeName": "Asha Mehta",
                "PAN": "ABCDE1234F",
                "DateOfBirth": "1984-09-15",
                "ResidentialStatus": "Resident",
                "Address": {"FlatDoorBuilding": "12 Lake View", "City": "Pune", "PinCode": "411001"},
            },
            "ScheduleHP": {
                "HousePropertyDetails": [
                    {
                        "PropertyType": "Let Out",
                        "OwnershipPercent": 50,
                        "Address": "8 Park Road, Pune",
                        "GrossAnnualValue": 360000,
                        "MunicipalTaxes": 20000,
                        "InterestUs24b": 120000,
                    }
                ]
            },
            "IncomeFromSalary": 900000,
            "ShortTermCapitalGain": 30000,
            "SavingsAccountInterest": 9000,
            "Deduction80C": 150000,
            "Deduction80D": 25000,
            "TaxOnNormalIncome": 65000,
            "HealthEducationCess": 2600,
            "TotalTDS": 80000,
        }
    }
    report = parse_itr_data(payload, "sample.json")
    assert report.assessee.pan == "ABCDE1234F"
    assert report.assessee.financial_year == "2024-25"
    assert len(report.properties) == 1
    assert report.properties[0].net_annual_value == Decimal("340000")
    assert report.properties[0].standard_deduction == Decimal("102000.00")
    assert report.income.house_property == Decimal("118000.00")
    assert report.refund.refund_due == Decimal("12400")


def test_indian_accounting_format() -> None:
    assert format_amount(444500) == "₹4,44,500"
    assert format_amount(-12500) == "(₹12,500)"


def test_current_itr2_utility_field_names() -> None:
    payload = {
        "ITR": {
            "ITR2": {
                "PartA_GEN1": {
                    "PersonalInfo": {
                        "Status": "I",
                        "AssesseeName": {"FirstName": "RAVI", "SurNameOrOrgName": "KUMAR"},
                    },
                    "FilingStatus": {
                        "ResidentialStatus": "RES",
                        "OptOutNewTaxRegime": "N",
                        "ReturnFileSec": 11,
                    },
                },
                "Form_ITR2": {"AssessmentYear": "2026", "FormName": "ITR-2"},
                "ScheduleHP": {
                    "PropertyDetails": [
                        {
                            "ifLetOut": "L",
                            "AsseseeShareProperty": 100,
                            "Rentdetails": {
                                "AnnualLetableValue": 158000,
                                "LocalTaxes": 45000,
                                "BalanceALV": 113000,
                                "ThirtyPercentOfBalance": 33900,
                                "IncomeOfHP": 79100,
                            },
                        }
                    ],
                    "TotalIncomeChargeableUnHP": 79100,
                },
                "ScheduleOS": {"IntrstFrmSavingBank": 2521, "TotOthSrcNoRaceHorse": 2521},
                "PartB-TI": {"GrossTotalIncome": 81621, "TotalIncome": 81620},
                "PartB_TTI": {
                    "Refund": {"RefundDue": 6900},
                    "TaxPaid": {"TaxesPaid": {"TCS": 6903, "TotalTaxesPaid": 6903}},
                },
                "ScheduleCFL": {
                    "TotalLossCFSummary": {
                        "LossSummaryDetail": {"TotalSTCGPTILossCF": 5427, "TotalLTCGPTILossCF": 37207}
                    }
                },
            }
        }
    }
    report = parse_itr_data(payload)
    assert report.assessee.name == "RAVI KUMAR"
    assert report.assessee.assessment_year == "2026-27"
    assert report.assessee.financial_year == "2025-26"
    assert report.assessee.status == "Individual"
    assert report.assessee.residential_status == "Resident"
    assert report.assessee.tax_regime == "New Tax Regime"
    assert report.properties[0].annual_lettable_value == Decimal("158000")
    assert report.properties[0].municipal_taxes == Decimal("45000")
    assert report.properties[0].occupancy == "Let Out"
    assert report.income.savings_interest == Decimal("2521")
    assert report.refund.refund_due == Decimal("6900")
    assert report.losses.short_term_capital_loss == Decimal("5427")
    assert report.losses.long_term_capital_loss == Decimal("37207")
