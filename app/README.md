# ITR Computation applications

```text
app/
|-- android/  Native Kotlin + Jetpack Compose client
|-- backend/  FastAPI API around the parser and ReportLab engine
`-- web/      Responsive React + TypeScript client
```

The Android and web clients inspect a selected return first, show only masked
identity data and validation results, then send the file to the generation
endpoint. ITR-1, ITR-2, ITR-3 and ITR-4 are supported by the computation engine.

For local development, start the API from `app/backend/README.md`, run the web
client with `npm run dev`, or open `app/android` in Android Studio. Production
deployments must use HTTPS and follow `docs/SECURITY.md` and `app/PRIVACY.md`.
