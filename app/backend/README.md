# ITR Computation API

FastAPI service for inspecting ITR JSON and generating CA-style computation PDFs.
ITR-1 through ITR-4 are supported. Raw JSON is never persisted by the service.

## Local run

From the repository root:

```powershell
python -m venv app/backend/.venv
app\backend\.venv\Scripts\python -m pip install -r app/backend/requirements.txt
Copy-Item app/backend/.env.example .env
app\backend\.venv\Scripts\python -m uvicorn app.backend.api:app --host 0.0.0.0 --port 8080 --no-access-log
```

Useful endpoints:

- `GET /health` - readiness check.
- `GET /v1/forms` - supported-form metadata.
- `POST /v1/inspect` - masked metadata and schema validation.
- `POST /v1/generate` - generated PDF.
- `/v1/auth/*` and `/v1/history/*` - optional account and saved-PDF workflow.

```powershell
curl.exe -X POST http://localhost:8080/v1/inspect -F "file=@input.json;type=application/json"
curl.exe -X POST http://localhost:8080/v1/generate -F "file=@input.json;type=application/json" -o computation.pdf
```

## Storage behavior

Generation is stateless by default. A PDF is retained only when an authenticated
caller explicitly passes `save_history=true` and private S3/R2 storage is fully
configured. JSON payloads are never written to the database or object store.

See `docs/DEPLOYMENT.md` for Render and Vercel configuration.
