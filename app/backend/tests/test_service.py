"""Integration tests for the framework-independent mobile backend service."""

from __future__ import annotations

import json
import unittest

from app.backend.service import detect_form, generate_computation_pdf
from parser import ITRParseError


def itr1_fixture() -> dict:
    return {
        "ITR": {
            "ITR1": {
                "Form_ITR1": {"FormName": "ITR-1", "AssessmentYear": "2026"},
                "PersonalInfo": {
                    "Status": "I",
                    "AssesseeName": {"FirstName": "MOBILE", "SurNameOrOrgName": "TEST"},
                    "PAN": "ABCDE1234F",
                },
                "FilingStatus": {"OptOutNewTaxRegime": "N"},
                "ITR1_IncomeDeductions": {
                    "IncomeOthSrc": 5000,
                    "GrossTotIncome": 5000,
                    "TotalIncome": 5000,
                },
                "ITR1_TaxComputation": {"TotTaxPlusIntrstPay": 0},
                "TaxPaid": {"TaxesPaid": {"TotalTaxesPaid": 0}},
                "Refund": {"RefundDue": 0},
            }
        }
    }


class ServiceTests(unittest.TestCase):
    def test_detects_itr1(self) -> None:
        self.assertEqual(detect_form(itr1_fixture()), "ITR-1")

    def test_generates_pdf_without_persistent_input(self) -> None:
        generated = generate_computation_pdf(json.dumps(itr1_fixture()).encode(), "fixture.json")
        self.assertEqual(generated.form_name, "ITR-1")
        self.assertTrue(generated.content.startswith(b"%PDF-"))
        self.assertGreater(len(generated.content), 10_000)

    def test_rejects_unsupported_form(self) -> None:
        with self.assertRaises(ITRParseError):
            generate_computation_pdf(b'{"ITR":{"ITR3":{}}}')


if __name__ == "__main__":
    unittest.main()
