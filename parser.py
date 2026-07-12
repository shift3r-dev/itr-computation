"""Resilient parser for Income Tax Department ITR-2 JSON files.

ITR utility releases vary in nesting and occasionally rename optional schedule
members.  This module therefore combines explicit aliases with normalized,
recursive lookup.  Unknown schedules are ignored and missing values become safe
defaults while being recorded as warnings.
"""

from __future__ import annotations

import json
import logging
import re
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

from formatter import assessment_to_financial_year, format_date, to_decimal
from models import (
    Assessee,
    BankAccount,
    BusinessSummary,
    ComputationReport,
    DeductionDetail,
    IncomeSummary,
    LossSummary,
    Property,
    RefundSummary,
    ScheduleInfo,
    TaxCreditEntry,
    TaxComputation,
)

LOGGER = logging.getLogger(__name__)

STATE_CODES = {
    "01": "Andaman and Nicobar Islands",
    "02": "Andhra Pradesh",
    "03": "Arunachal Pradesh",
    "04": "Assam",
    "05": "Bihar",
    "06": "Chandigarh",
    "07": "Chhattisgarh",
    "08": "Dadra and Nagar Haveli and Daman and Diu",
    "09": "Delhi",
    "10": "Goa",
    "11": "Gujarat",
    "12": "Haryana",
    "13": "Himachal Pradesh",
    "14": "Jammu and Kashmir",
    "15": "Jharkhand",
    "16": "Karnataka",
    "17": "Kerala",
    "18": "Ladakh",
    "19": "Lakshadweep",
    "20": "Madhya Pradesh",
    "21": "Maharashtra",
    "22": "Manipur",
    "23": "Meghalaya",
    "24": "Mizoram",
    "25": "Nagaland",
    "26": "Punjab",
    "27": "Odisha",
    "28": "Puducherry",
    "29": "Rajasthan",
    "30": "Sikkim",
    "31": "Tamil Nadu",
    "32": "Telangana",
    "33": "Tripura",
    "34": "Uttar Pradesh",
    "35": "Uttarakhand",
    "36": "West Bengal",
    "99": "Outside India",
}


class ITRParseError(ValueError):
    """Raised when a source file cannot be interpreted as an ITR JSON object."""


def _normalize(key: str) -> str:
    return re.sub(r"[^a-z0-9]", "", key.lower())


def _walk(value: Any) -> Iterable[tuple[str, Any]]:
    """Yield all mapping entries recursively in document order."""

    if isinstance(value, Mapping):
        for key, child in value.items():
            yield str(key), child
            yield from _walk(child)
    elif isinstance(value, list):
        for child in value:
            yield from _walk(child)


def _first(data: Any, *aliases: str, default: Any = None) -> Any:
    """Find a non-empty value using caller-specified alias priority."""

    entries = list(_walk(data))
    for alias in aliases:
        wanted = _normalize(alias)
        for key, value in entries:
            if _normalize(key) == wanted and value not in (None, "", [], {}):
                return value
    return default


def _sum_list_or_value(value: Any) -> Any:
    """Sum numeric leaves in a list, preserving scalar inputs."""

    if not isinstance(value, list):
        return value
    total = to_decimal(0)
    for item in value:
        if isinstance(item, Mapping):
            candidate = _first(
                item,
                "Amt",
                "Amount",
                "GrossAmount",
                "Income",
                "TaxDeducted",
                "TaxCollected",
                default=0,
            )
            total += to_decimal(candidate)
        else:
            total += to_decimal(item)
    return total


def _money(data: Any, *aliases: str) -> Any:
    return to_decimal(_sum_list_or_value(_first(data, *aliases, default=0)))


def _text(data: Any, *aliases: str, default: str = "Not available") -> str:
    value = _first(data, *aliases, default=default)
    if isinstance(value, (Mapping, list)):
        return default
    text = str(value).strip()
    return text or default


def _address(data: Any) -> str:
    direct = _first(data, "Address", "AddressDetail", "AssesseeAddress")
    if isinstance(direct, str) and direct.strip():
        return direct.strip()
    scope = direct if isinstance(direct, Mapping) else data
    state_code = _text(scope, "StateCode", "State", default="")
    country_code = _text(scope, "CountryCode", "Country", default="")
    state = STATE_CODES.get(state_code.zfill(2), state_code)
    country = "India" if country_code in {"91", "IND", "IN"} else country_code
    parts = [
        _text(scope, "ResidenceNo", "FlatDoorBuilding", "AddrDetail", default=""),
        _text(scope, "ResidenceName", "BuildingName", default=""),
        _text(scope, "RoadStreet", "RoadOrStreet", "Street", default=""),
        _text(scope, "LocalityOrArea", "Locality", default=""),
        _text(scope, "CityOrTownOrDistrict", "City", "District", default=""),
        state,
        _text(scope, "PinCode", "Pincode", "ZipCode", default=""),
        country,
    ]
    return ", ".join(dict.fromkeys(part for part in parts if part)) or "Not available"


def _assessment_year(data: Any) -> str:
    raw = _text(data, "AssessmentYear", "AssmntYr", "AY")
    if re.fullmatch(r"(?:19|20)\d{2}", raw):
        start = int(raw)
        return f"{start}-{str(start + 1)[-2:]}"
    match = re.search(r"((?:19|20)\d{2})\D*(\d{2,4})", raw)
    if not match:
        return raw
    start = match.group(1)
    end = match.group(2)
    end = end[-2:] if len(end) == 4 else end
    return f"{start}-{end}"


def _assessee_name(data: Any) -> str:
    """Compose the assessee name from current and legacy ITR representations."""

    value = _first(data, "AssesseeName", "Name", "FullName")
    if isinstance(value, str) and value.strip():
        return " ".join(value.split())
    if isinstance(value, Mapping):
        parts = [
            _text(value, "FirstName", default=""),
            _text(value, "MiddleName", default=""),
            _text(value, "SurNameOrOrgName", "LastName", default=""),
        ]
        composed = " ".join(part for part in parts if part)
        if composed:
            return composed
    return " ".join(_text(data, "AssesseeVerName", default="Not available").split())


def _status(data: Any) -> str:
    value = _text(data, "Status", "AssesseeStatus", default="Individual")
    return {
        "I": "Individual",
        "H": "HUF",
        "F": "Firm",
        "LLP": "Limited Liability Partnership",
        "AOP": "Association of Persons",
        "BOI": "Body of Individuals",
        "C": "Company",
        "T": "Trust",
    }.get(value.upper(), value)


def _residential_status(data: Any) -> str:
    value = _text(data, "ResidentialStatus", "ResidStatus")
    return {
        "RES": "Resident",
        "NRI": "Non-Resident",
        "NOR": "Resident but Not Ordinarily Resident",
        "RNOR": "Resident but Not Ordinarily Resident",
    }.get(value.upper(), value)


def _tax_regime(data: Any) -> str:
    direct = _text(data, "TaxRegime", "NewTaxRegime", default="")
    if direct:
        return direct
    opted_out = _text(data, "OptOutNewTaxRegime", default="")
    if opted_out.upper() == "N":
        return "New Tax Regime"
    if opted_out.upper() == "Y":
        return "Old Tax Regime"
    return "Not available"


def _filing_status(data: Any) -> str:
    value = _first(data, "ReturnFileSec", "ReturnType", default=None)
    if value in (None, "") or isinstance(value, (Mapping, list)):
        return "Not available"
    text = str(value).strip()
    return f"Return filing section code: {text}" if text.isdigit() else text


def _occupancy(data: Any) -> str:
    value = _text(
        data,
        "PropertyType",
        "TypeOfHouseProperty",
        "OccupancyStatus",
        "ifLetOut",
        "IsLetOut",
    )
    return {
        "L": "Let Out",
        "S": "Self Occupied",
        "SO": "Self Occupied",
        "D": "Deemed Let Out",
        "Y": "Let Out",
        "N": "Self Occupied",
        "TRUE": "Let Out",
        "FALSE": "Self Occupied",
    }.get(value.upper(), value)


def _property_nodes(data: Any) -> list[Mapping[str, Any]]:
    aliases = {
        "housepropertydetails",
        "housepropertydetail",
        "propertydetails",
        "propertydetail",
        "propertydetails",
        "hpdetails",
    }
    candidates: list[Mapping[str, Any]] = []
    seen: set[int] = set()
    for key, value in _walk(data):
        if _normalize(key) not in aliases:
            continue
        nodes = value if isinstance(value, list) else [value]
        for node in nodes:
            if isinstance(node, Mapping) and id(node) not in seen:
                candidates.append(node)
                seen.add(id(node))
    return candidates


def _parse_properties(data: Any) -> list[Property]:
    properties: list[Property] = []
    for index, node in enumerate(_property_nodes(data), start=1):
        annual_value = _money(
            node,
            "AnnualLettableValue",
            "AnnualLetableValue",
            "GrossAnnualValue",
            "GrossRentReceived",
            "AnnualValue",
        )
        municipal = _money(node, "MunicipalTaxes", "MunicipalTaxPaid", "LocalTaxes")
        unrealized = _money(node, "UnrealizedRent", "UnrealisedRent", "RentNotRealized")
        nav = _money(node, "NetAnnualValue", "BalanceALV")
        if not nav and annual_value:
            nav = annual_value - municipal - unrealized
        standard = _money(
            node,
            "StandardDeduction24a",
            "DeductionUs24a",
            "ThirtyPercentOfNAV",
            "ThirtyPercentOfBalance",
        )
        if not standard and nav > 0:
            standard = nav * to_decimal("0.30")
        interest = _money(
            node,
            "InterestPayableOnBorrowedCapital",
            "InterestOnBorrowedCapital",
            "InterestUs24b",
            "Interest24b",
            "IntOnBorwCap",
        )
        income = _money(node, "IncomeFromHouseProperty", "IncomeOfHP")
        if not income and any((annual_value, municipal, unrealized, interest)):
            income = nav - standard - interest
        properties.append(
            Property(
                number=index,
                address=_address(node),
                ownership_percent=to_decimal(
                    _first(
                        node,
                        "OwnershipPercent",
                        "AssesseeShare",
                        "AsseseeShareProperty",
                        "SharePercentage",
                        default=100,
                    )
                ),
                occupancy=_occupancy(node),
                annual_lettable_value=annual_value,
                municipal_taxes=municipal,
                unrealized_rent=unrealized,
                net_annual_value=nav,
                standard_deduction=standard,
                interest_24b=interest,
                income=income,
            )
        )
    return properties


def _parse_income(data: Any, properties: list[Property]) -> IncomeSummary:
    salary = _money(data, "IncomeFromSalary", "IncomeUnderHeadSalaries", "TotalIncomeOfSalary", "Salaries")
    hp = _money(data, "IncomeUnderHeadHouseProperty", "TotalIncomeOfHP", "TotalIncomeFromHouseProperty")
    if properties and not hp:
        hp = sum((prop.income for prop in properties), to_decimal(0))
    business = _money(
        data,
        "IncomeFromBusinessProf",
        "IncomeFromBusinessProfession",
        "ProfBusGain",
        "IncChrgUnHdProftGain",
        "IncomeChargeableUnderBus",
        "IncChargeableUnderBus",
    )
    stcg = _money(data, "ShortTermCapitalGain", "TotalShortTermCapitalGain", "STCG")
    ltcg = _money(data, "LongTermCapitalGain", "TotalLongTermCapitalGain", "LTCG")
    capital = _money(data, "IncomeFromCapitalGains", "TotalCapitalGains", "TotalCapGains")
    if not capital:
        capital = stcg + ltcg
    savings = _money(
        data,
        "SavingsAccountInterest",
        "InterestOnSavingsAccount",
        "SavingBankInterest",
        "IntrstFrmSavingBank",
    )
    fd_interest = _money(data, "FDInterest", "InterestOnDeposits", "DepositInterest", "IntrstFrmTermDeposit")
    dividend = _money(data, "DividendIncome", "GrossDividendIncome", "Dividend", "DividendGross")
    other_income = _money(data, "OtherIncome", "AnyOtherIncome", "MiscellaneousIncome")
    other_sources = _money(data, "IncomeFromOtherSources", "TotalIncomeFromOtherSources", "TotOthSrcNoRaceHorse")
    if not other_sources:
        other_sources = savings + fd_interest + dividend + other_income
    agricultural = _money(
        data,
        "AgricultureIncome",
        "AgriculturalIncome",
        "NetAgricultureIncome",
        "NetAgricultureIncomeOrOtherIncomeForRate",
    )
    exempt = _money(data, "TotalExemptIncome", "ExemptIncome", "TotExemptIncome")
    gross = _money(data, "GrossTotalIncome", "TotalGrossIncome", "GrossTotIncome")
    if not gross:
        gross = salary + hp + business + capital + other_sources
    deduction_80ccd = _money(data, "Deduction80CCD", "Section80CCD", "Sec80CCD")
    if not deduction_80ccd:
        deduction_80ccd = _money(data, "Section80CCD1B") + _money(data, "Section80CCDEmployer")
    deductions = {
        "80c": _money(data, "Deduction80C", "Section80C", "Sec80C"),
        "80ccd": deduction_80ccd,
        "80d": _money(data, "Deduction80D", "Section80D", "Sec80D"),
        "80g": _money(data, "Deduction80G", "Section80G", "Sec80G"),
        "80tta": _money(data, "Deduction80TTA", "Section80TTA", "Sec80TTA"),
        "80ttb": _money(data, "Deduction80TTB", "Section80TTB", "Sec80TTB"),
    }
    total_deductions = _money(data, "TotalDeductions", "TotalChapterVIA", "TotalChapVIADeductions")
    if not total_deductions:
        total_deductions = sum(deductions.values(), to_decimal(0))
    total_income = _money(data, "TotalIncome", "TaxableTotalIncome", "TotalIncomeBeforeRounding")
    if not total_income:
        total_income = gross - total_deductions
    rounded = _money(data, "RoundedTotalIncome", "TotalIncomeRoundedOff", "TotalIncomeUs288A")
    if not rounded:
        rounded = (total_income / to_decimal("10")).quantize(to_decimal("1")) * to_decimal("10")
    return IncomeSummary(
        salary=salary,
        house_property=hp,
        business_income=business,
        short_term_capital_gain=stcg,
        long_term_capital_gain=ltcg,
        capital_gains=capital,
        savings_interest=savings,
        fd_interest=fd_interest,
        dividend=dividend,
        other_income=other_income,
        other_sources=other_sources,
        agricultural_income=agricultural,
        exempt_income=exempt,
        gross_total_income=gross,
        deduction_80c=deductions["80c"],
        deduction_80ccd=deductions["80ccd"],
        deduction_80d=deductions["80d"],
        deduction_80g=deductions["80g"],
        deduction_80tta=deductions["80tta"],
        deduction_80ttb=deductions["80ttb"],
        total_deductions=total_deductions,
        total_income=total_income,
        rounded_total_income=rounded,
    )


def _parse_tax(data: Any) -> TaxComputation:
    normal = _money(data, "TaxOnNormalIncome", "TaxAtNormalRates", "TaxAtNormalRatesOnAggrInc")
    special = _money(data, "TaxOnSpecialRateIncome", "TaxAtSpecialRates")
    surcharge = _money(data, "Surcharge", "TotalSurcharge")
    cess = _money(data, "HealthEducationCess", "EducationCess", "Cess")
    gross = _money(data, "GrossTaxLiability", "TaxPayableOnTotalIncome")
    if not gross:
        gross = normal + special + surcharge + cess
    rebate = _money(data, "Rebate87A", "RebateUs87A", "RebateOnTax")
    relief_89 = _money(data, "Section89", "ReliefUs89", "Relief89")
    relief_90 = _money(data, "ReliefUs90", "Section90", "Relief90")
    relief_91 = _money(data, "ReliefUs91", "Section91", "Relief91")
    marginal_relief = _money(data, "MarginalRelief", "ReliefMarginal")
    amt_credit = _money(data, "AMTCredit", "TaxCreditUs115JD", "CreditUs115JD")
    net_tax = _money(data, "NetTax", "TaxAfterRebate")
    if not net_tax:
        net_tax = max(
            gross - rebate - relief_89 - relief_90 - relief_91 - marginal_relief - amt_credit,
            to_decimal(0),
        )
    interest_a = _money(data, "Interest234A", "IntrstPayUs234A")
    interest_b = _money(data, "Interest234B", "IntrstPayUs234B")
    interest_c = _money(data, "Interest234C", "IntrstPayUs234C")
    late_fee = _money(data, "LateFee234F", "FeeUs234F")
    total = _money(data, "TotalTaxLiability", "AggregateTaxInterestFee", "TotalTaxPayable")
    if not total:
        total = net_tax + interest_a + interest_b + interest_c + late_fee
    return TaxComputation(
        normal_income_tax=normal,
        special_rate_tax=special,
        surcharge=surcharge,
        cess=cess,
        gross_tax_liability=gross,
        rebate_87a=rebate,
        relief_89=relief_89,
        relief_90=relief_90,
        relief_91=relief_91,
        marginal_relief=marginal_relief,
        amt_credit=amt_credit,
        net_tax=net_tax,
        interest_234a=interest_a,
        interest_234b=interest_b,
        interest_234c=interest_c,
        late_fee_234f=late_fee,
        total_tax_liability=total,
    )


def _parse_refund(data: Any, tax: TaxComputation) -> RefundSummary:
    advance = _money(data, "AdvanceTax", "TotalAdvanceTax")
    self_assessment = _money(data, "SelfAssessmentTax", "TotalSelfAssessmentTax")
    tds = _money(data, "TotalTDS", "TDSClaimed", "TDS")
    tcs = _money(data, "TotalTCS", "TCSClaimed", "TCS")
    paid = _money(data, "TotalTaxesPaid", "TaxesPaid")
    if not paid:
        paid = advance + self_assessment + tds + tcs
    refund = _money(data, "RefundDue")
    payable = _money(data, "TaxPayable", "BalanceTaxPayable")
    balance = paid - tax.total_tax_liability
    if not refund and not payable:
        refund = max(balance, to_decimal(0))
        payable = max(-balance, to_decimal(0))
    return RefundSummary(
        advance_tax=advance,
        self_assessment_tax=self_assessment,
        tds=tds,
        tcs=tcs,
        total_taxes_paid=paid,
        refund_due=refund,
        tax_payable=payable,
    )


def _parse_losses(data: Any) -> LossSummary:
    return LossSummary(
        house_property_loss=_money(
            data,
            "HousePropertyLossCarryForward",
            "HousePropertyLoss",
            "TotalHPPTILossCF",
        ),
        short_term_capital_loss=_money(
            data,
            "ShortTermCapitalLossCarryForward",
            "ShortTermCapitalLoss",
            "TotalSTCGPTILossCF",
        ),
        long_term_capital_loss=_money(
            data,
            "LongTermCapitalLossCarryForward",
            "LongTermCapitalLoss",
            "TotalLTCGPTILossCF",
        ),
        business_loss=_money(data, "BusinessLossCarryForward", "BusinessLoss"),
    )


def _mapping_nodes(value: Any) -> Iterable[Mapping[str, Any]]:
    """Yield every nested mapping, including the supplied mapping itself."""

    if isinstance(value, Mapping):
        yield value
        for child in value.values():
            yield from _mapping_nodes(child)
    elif isinstance(value, list):
        for child in value:
            yield from _mapping_nodes(child)


def _parse_business(data: Any) -> BusinessSummary:
    """Extract ITR-3/4 business and presumptive-income particulars."""

    turnover = _money(
        data,
        "GrsTotalTrnOver",
        "GrossTurnover",
        "TotalTurnover",
        "TotalTurnoverGrsRcptGSTIN",
    )
    gross_receipts = _money(data, "GrsReceipt", "GrossReceipts", "GrossReceipt")
    digital_receipts = _money(
        data,
        "GrsTrnOverBank",
        "GrsTrnOverBank44ADA",
        "DigitalReceipts",
    )
    cash_receipts = _money(
        data,
        "GrsTotalTrnOverInCash",
        "GrsTotalTrnOverInCash44ADA",
        "CashReceipts",
    )
    presumptive_44ad = _money(data, "TotPersumptiveInc44AD", "PresumptiveIncome44AD")
    presumptive_44ada = _money(data, "TotPersumptiveInc44ADA", "PresumptiveIncome44ADA")
    presumptive_44ae = _money(
        data,
        "TotPersumInc44AE",
        "TotalPrsumptvIncUs44E",
        "PresumptiveIncome44AE",
    )
    business_income = _money(
        data,
        "IncomeFromBusinessProf",
        "ProfBusGain",
        "IncChrgUnHdProftGain",
        "IncomeChargeableUnderBus",
        "IncChargeableUnderBus",
        "TotalPersumptiveInc",
    )
    if not business_income:
        business_income = presumptive_44ad + presumptive_44ada + presumptive_44ae
    cash = _money(data, "CashInHand")
    bank = _money(data, "BalWithBanks", "BalanceWithBanks")
    return BusinessSummary(
        nature=_text(
            data,
            "NatureOfBusiness",
            "NatureOfProfession",
            "BusinessCode",
            "TradeName",
            default="Not available",
        ),
        turnover=turnover,
        gross_receipts=gross_receipts,
        digital_receipts=digital_receipts,
        cash_receipts=cash_receipts,
        gross_profit=_money(data, "GrossProfit"),
        expenses=_money(data, "TotalExpenses", "TotalExpenditure", "Expenses"),
        net_profit=_money(data, "NetProfit", "NetIncomeFrmSpecActivity"),
        presumptive_44ad=presumptive_44ad,
        presumptive_44ada=presumptive_44ada,
        presumptive_44ae=presumptive_44ae,
        business_income=business_income,
        gst_turnover=_money(data, "TurnoverGrsRcptForGSTIN", "GSTTurnover"),
        capital=_money(data, "PartnerMemberOwnCapital", "ProprietorCapital", "Capital"),
        secured_loans=_money(data, "SecuredLoans"),
        unsecured_loans=_money(data, "UnSecuredLoans", "UnsecuredLoans"),
        fixed_assets=_money(data, "FixedAssets"),
        inventories=_money(data, "Inventories", "ClosingStock"),
        debtors=_money(data, "SundryDebtors"),
        creditors=_money(data, "SundryCreditors"),
        cash_and_bank=cash + bank,
        total_assets=_money(data, "TotalAssets"),
        total_liabilities=_money(data, "TotCapLiabilities", "TotalLiabilities"),
    )


def _parse_bank_accounts(data: Any) -> list[BankAccount]:
    """Extract and de-duplicate bank accounts from refund schedules."""

    account_key_aliases = {
        "addtnlbankdetails",
        "additionalbankdetails",
        "bankaccountdetails",
        "bankdetails",
    }
    accounts: list[BankAccount] = []
    seen: set[tuple[str, str]] = set()
    for key, value in _walk(data):
        if _normalize(key) not in account_key_aliases:
            continue
        for node in _mapping_nodes(value):
            account_number = _text(
                node,
                "BankAccountNo",
                "AccountNumber",
                "AccountNo",
                default="",
            )
            ifsc = _text(node, "IFSCCode", "IFSC", default="")
            if not account_number and not ifsc:
                continue
            identity = (account_number, ifsc)
            if identity in seen:
                continue
            seen.add(identity)
            selected = _text(
                node,
                "UseForRefund",
                "RefundAccount",
                "BankAccountForRefund",
                default="N",
            ).upper() in {"Y", "YES", "TRUE", "1"}
            accounts.append(
                BankAccount(
                    bank_name=_text(node, "BankName", "NameOfBank"),
                    ifsc=ifsc or "Not available",
                    account_number=account_number or "Not available",
                    account_type=_text(node, "AccountType", "BankAccountType"),
                    selected_for_refund=selected,
                )
            )
    return accounts


def _parse_tax_credits(data: Any) -> list[TaxCreditEntry]:
    """Extract detailed TDS, TCS and tax-payment rows where available."""

    schedule_aliases = {
        "tdsonsalaries": "TDS - Salary",
        "scheduleTDS1".lower(): "TDS - Salary",
        "tdsonoththansals": "TDS - Other",
        "scheduleTDS2".lower(): "TDS - Other",
        "scheduletds3": "TDS - Other",
        "scheduletcs": "TCS",
        "taxpayments": "Tax payment",
        "scheduleit": "Tax payment",
    }
    credits: list[TaxCreditEntry] = []
    seen: set[tuple[str, str, str]] = set()
    for key, value in _walk(data):
        normalized = _normalize(key)
        category = schedule_aliases.get(normalized)
        if not category:
            continue
        for node in _mapping_nodes(value):
            tax_amount = _money(
                node,
                "TaxDeducted",
                "TaxCollected",
                "TDSClaimed",
                "TCSClaimed",
                "TaxPaid",
                "Amount",
            )
            if tax_amount <= 0:
                continue
            identifier = _text(
                node,
                "TAN",
                "TANOfDeductor",
                "BSRCode",
                "ChallanSerialNo",
                default="Not available",
            )
            deductor = _text(
                node,
                "EmployerOrDeductorOrCollectDetl",
                "NameOfDeductor",
                "DeductorName",
                "EmployerName",
                default="Not available",
            )
            identity = (category, identifier, str(tax_amount))
            if identity in seen:
                continue
            seen.add(identity)
            credits.append(
                TaxCreditEntry(
                    category=category,
                    deductor=deductor,
                    identifier=identifier,
                    gross_amount=_money(
                        node,
                        "GrossAmount",
                        "IncomeChargeable",
                        "GrossPayment",
                    ),
                    tax_amount=tax_amount,
                )
            )
    return credits


def _parse_deduction_details(data: Any) -> list[DeductionDetail]:
    """Extract non-zero Chapter VI-A section amounts without assuming schedules."""

    aliases = {
        "section80c": "80C",
        "deduction80c": "80C",
        "section80ccc": "80CCC",
        "section80ccd1": "80CCD(1)",
        "section80ccd1b": "80CCD(1B)",
        "section80ccd2": "80CCD(2)",
        "section80d": "80D",
        "deduction80d": "80D",
        "section80dd": "80DD",
        "section80ddb": "80DDB",
        "section80e": "80E",
        "section80ee": "80EE",
        "section80eea": "80EEA",
        "section80eeb": "80EEB",
        "section80g": "80G",
        "deduction80g": "80G",
        "section80gga": "80GGA",
        "section80ggc": "80GGC",
        "section80qqb": "80QQB",
        "section80rrb": "80RRB",
        "section80tta": "80TTA",
        "section80ttb": "80TTB",
        "section80u": "80U",
    }
    found: dict[str, Any] = {}
    for key, value in _walk(data):
        section = aliases.get(_normalize(key))
        if not section or isinstance(value, (Mapping, list)):
            continue
        amount = to_decimal(value)
        if amount > found.get(section, to_decimal(0)):
            found[section] = amount
    return [DeductionDetail(section=section, amount=amount) for section, amount in sorted(found.items())]


def _nonempty_scalar_count(value: Any) -> int:
    if isinstance(value, Mapping):
        return sum(_nonempty_scalar_count(child) for child in value.values())
    if isinstance(value, list):
        return sum(_nonempty_scalar_count(child) for child in value)
    return int(value not in (None, ""))


def _parse_schedule_inventory(data: Mapping[str, Any]) -> list[ScheduleInfo]:
    """List populated top-level schedules for transparency and future rendering."""

    itr = data.get("ITR")
    if not isinstance(itr, Mapping):
        return []
    payload = next((value for value in itr.values() if isinstance(value, Mapping)), itr)
    return [
        ScheduleInfo(name=str(name), populated_fields=_nonempty_scalar_count(value))
        for name, value in payload.items()
        if _nonempty_scalar_count(value) > 0
    ]


def parse_itr_data(data: Mapping[str, Any], source_filename: str = "") -> ComputationReport:
    """Map a decoded ITR JSON object to renderer-ready dataclasses."""

    if not isinstance(data, Mapping):
        raise ITRParseError("The ITR JSON root must be an object.")
    ay = _assessment_year(data)
    assessee = Assessee(
        name=_assessee_name(data),
        pan=_text(data, "PAN", "PANNo", "PermanentAccountNumber"),
        assessment_year=ay,
        financial_year=_text(data, "FinancialYear", "PreviousYear", default=assessment_to_financial_year(ay)),
        status=_status(data),
        residential_status=_residential_status(data),
        address=_address(data),
        date_of_birth=format_date(_first(data, "DateOfBirth", "DOB", default=None)),
        tax_regime=_tax_regime(data),
    )
    properties = _parse_properties(data)
    income = _parse_income(data, properties)
    tax = _parse_tax(data)
    refund = _parse_refund(data, tax)
    losses = _parse_losses(data)
    business = _parse_business(data)
    if not income.business_income and business.business_income:
        income.business_income = business.business_income
    bank_accounts = _parse_bank_accounts(data)
    tax_credits = _parse_tax_credits(data)
    deduction_details = _parse_deduction_details(data)
    schedules = _parse_schedule_inventory(data)
    warnings: list[str] = []
    for label, value in (("PAN", assessee.pan), ("assessee name", assessee.name), ("assessment year", ay)):
        if value == "Not available":
            warnings.append(f"Missing {label} in source JSON.")
    important = {
        "Source file": source_filename or "Not provided",
        "ITR form": _text(data, "FormName", "ITRForm", "Form", default="ITR-2"),
        "Filing status": _filing_status(data),
        "Tax regime": assessee.tax_regime,
        "Verification place": _text(data, "Place", "VerificationPlace"),
        "Employer count": len(_first(data, "SalaryDetails", "EmployerDetails", default=[]))
        if isinstance(_first(data, "SalaryDetails", "EmployerDetails", default=[]), list)
        else 0,
        "House properties parsed": len(properties),
        "Business / profession income": str(income.business_income),
        "Bank accounts parsed": len(bank_accounts),
        "Tax credit rows parsed": len(tax_credits),
        "Populated schedules": len(schedules),
        "Parser warnings": "; ".join(warnings) if warnings else "None",
    }
    return ComputationReport(
        assessee=assessee,
        properties=properties,
        income=income,
        tax=tax,
        refund=refund,
        losses=losses,
        business=business,
        bank_accounts=bank_accounts,
        tax_credits=tax_credits,
        deduction_details=deduction_details,
        schedules=schedules,
        important_values=important,
        source_filename=source_filename,
        warnings=warnings,
    )


def parse_itr_json(path: str | Path) -> ComputationReport:
    """Read and parse an ITR JSON file with actionable error messages."""

    source = Path(path)
    if not source.exists():
        raise FileNotFoundError(f"ITR JSON file not found: {source}")
    if not source.is_file():
        raise ITRParseError(f"ITR JSON path is not a file: {source}")
    try:
        with source.open("r", encoding="utf-8-sig") as handle:
            data = json.load(handle)
    except json.JSONDecodeError as exc:
        raise ITRParseError(
            f"Invalid JSON in {source} at line {exc.lineno}, column {exc.colno}: {exc.msg}"
        ) from exc
    except OSError as exc:
        raise ITRParseError(f"Unable to read {source}: {exc}") from exc
    LOGGER.info("Parsing ITR JSON: %s", source)
    return parse_itr_data(data, source.name)
