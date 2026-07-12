# ITR schema coverage

The repository includes the official AY 2025-26 main schemas for ITR-1, ITR-2,
ITR-3 and ITR-4 under `schemas/ay2025_26`. `schema_registry.py` performs exact
schema validation for that assessment year and tolerant, alias-based extraction
for other versions so optional or newly introduced schedules do not crash the
report.

## Computation mapping

- Common: assessee identity, filing status, address, bank accounts, deductions,
  TDS/TCS/advance tax, interest, fees, refund/demand and schedule inventory.
- ITR-1: salary, one house property, other sources and Chapter VI-A deductions.
- ITR-2: multiple house properties, short/long-term capital gains, special-rate
  income and carried-forward losses.
- ITR-3: ITR-2 coverage plus business/profession totals, turnover/receipts,
  profit and key balance-sheet values.
- ITR-4: presumptive business/profession values under sections 44AD, 44ADA and
  44AE, GST/turnover and tax computation.

All unknown schedules are recorded in the PDF appendix instead of being silently
discarded. A schema warning is diagnostic: the parser still attempts safe
extraction and every report should be reconciled to the filed ITR, Form 26AS,
AIS/TIS and supporting schedules.

ITR-5, ITR-6 and ITR-7 are recognized but not generated. Those forms cover
different entity types and require dedicated partner/member, MAT/AMT, trust,
company and audit-report computation models rather than an unsafe generic
fallback.
