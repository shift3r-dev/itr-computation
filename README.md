# ITR Computation Platform

Generates professionally formatted **Computation of Total Income & Tax
Liability** PDFs from Income Tax Department JSON exports. The shared parser and
ReportLab renderer power the command-line tools, FastAPI service, responsive web
client, and native Android app.

## Supported returns

| Form | Coverage | Named command |
| --- | --- | --- |
| ITR-1 | Salary, one house property, other sources, deductions and tax | `python itr1_generator.py input.json output.pdf` |
| ITR-2 | Multiple properties, capital gains, losses and special-rate tax | `python itr2_generator.py input.json output.pdf` |
| ITR-3 | ITR-2 schedules plus business/profession and balance-sheet summary | `python itr3_generator.py input.json output.pdf` |
| ITR-4 | Presumptive income under sections 44AD, 44ADA and 44AE | `python itr4_generator.py input.json output.pdf` |

Automatic form detection:

```powershell
python main.py input.json output.pdf
```

ITR-5, ITR-6 and ITR-7 are recognized and rejected with a clear unsupported-form
message; their entity-specific computation engines are not represented as if
they were individual-return computations.

## Applications

- `app/web` - React, TypeScript and Material UI responsive web application.
- `app/android` - Kotlin and Jetpack Compose Android client.
- `app/backend` - FastAPI API with anonymous inspection and generation;
  dormant account/history modules are disabled until a later pricing phase.
- `schemas/ay2025_26` - locally versioned official ITR-1 through ITR-4 schemas.

See [deployment](docs/DEPLOYMENT.md), [schema coverage](docs/ITR_SCHEMA_COVERAGE.md)
and [security](docs/SECURITY.md) for production guidance. The
[product roadmap](docs/ROADMAP.md) separates implemented launch scope from later
features that require external providers or additional domain models.

## Verification

```powershell
python -m pytest tests app/backend/tests
cd app/web
npm ci
npm run build
```

> This is an independent computation aid. It is not affiliated with, endorsed
> by, or an official service of the Income Tax Department, Government of India.
> Generated reports must be reconciled to the filed return and supporting tax
> records before relying on them.
