# ITR Computation API

The API accepts an official ITR-1 or ITR-2 JSON upload and returns the generated PDF. Uploads and PDFs are held only for the duration of the request.

## Local Python run

From the repository root:

```powershell
python -m venv app/backend/.venv
app\backend\.venv\Scripts\python -m pip install -r app/backend/requirements.txt
app\backend\.venv\Scripts\python -m uvicorn app.backend.api:app --host 0.0.0.0 --port 8080 --no-access-log
```

Health check: `http://localhost:8080/health`

Generate a PDF:

```powershell
curl.exe -X POST http://localhost:8080/v1/generate -F "file=@input.json;type=application/json" -o computation.pdf
```

## Docker

Run from `app/backend`:

```powershell
docker compose up --build
```

The container runs as a non-root user, uses a read-only filesystem with a memory-backed `/tmp`, disables Uvicorn access logging, and adds no-store response headers.

For Cloud Run or another container platform, build from the repository root:

```powershell
docker build -f app/backend/Dockerfile -t itr-computation-api .
```

Always terminate TLS at the hosting platform and avoid enabling request-body logging.
