# Product scope and roadmap

The checked-in application is a launchable core platform, not a claim that every
idea in the product brief is already production-operated.

## Implemented

- ITR-1 through ITR-4 schema-aware inspection, parsing and PDF generation.
- Professional multi-page ReportLab output, summary cards, schedules, tax
  credits, bank details, losses, business/presumptive income and appendix.
- Responsive React application with landing, upload, masked preview, dashboard,
  history, authentication, privacy, dark mode and error states.
- FastAPI inspection/generation API, email authentication, refresh rotation,
  pagination/search, favorites/rename/delete and optional private PDF storage.
- Native Android file selection, preflight preview, generation, open/save/share,
  dark theme, tablet-friendly Compose layout, default production API and icon.
- Render/Vercel/Docker configuration, CI, security headers, rate limiting and
  deployment/security documentation.

## Requires a later product phase

- Google OAuth, password-reset email and OTP delivery providers.
- Billing, enforced free-tier quotas, subscriptions, teams and enterprise API
  keys.
- Comparison reports, HTML reports, Excel/CSV/ZIP export, charts, bulk jobs,
  folders, client records, tags and notes.
- Full admin web interface, audit/event pipeline, Redis-backed distributed rate
  limiting, antivirus service and background-job workers.
- Android Room offline history, Hilt modularization, biometric/PIN lock,
  notifications and background uploads.
- Multiple PDF theme engines, QR verification service, signatures and
  watermark customization.
- Dedicated ITR-5, ITR-6 and ITR-7 computation models.

These items require policy choices, service accounts, billing/legal ownership or
new domain models. They should not be represented as complete until their
providers, retention rules and acceptance tests are defined.
