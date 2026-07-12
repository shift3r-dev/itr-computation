"""FastAPI HTTP interface for mobile PDF generation."""

from __future__ import annotations

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse, Response

from app.backend.service import MAX_JSON_BYTES, generate_computation_pdf
from parser import ITRParseError

app = FastAPI(
    title="ITR Computation API",
    version="1.0.0",
    description="Generates CA-style ITR-1 and ITR-2 computation PDFs without retaining uploaded data.",
)


@app.middleware("http")
async def privacy_headers(request, call_next):  # type: ignore[no-untyped-def]
    """Prevent browsers and intermediaries from storing sensitive responses."""

    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


@app.get("/health", response_class=JSONResponse)
async def health() -> dict[str, str]:
    """Return a non-sensitive health response."""

    return {"status": "ok", "service": "itr-computation"}


@app.post("/v1/generate", response_class=Response)
async def generate(file: UploadFile = File(..., description="Income Tax Department ITR-1 or ITR-2 JSON")) -> Response:
    """Generate and return a computation PDF for one uploaded JSON file."""

    content = await file.read(MAX_JSON_BYTES + 1)
    await file.close()
    if len(content) > MAX_JSON_BYTES:
        raise HTTPException(status_code=413, detail="JSON upload exceeds the 10 MB limit.")
    try:
        generated = generate_computation_pdf(content, file.filename or "return.json")
    except ITRParseError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Unable to generate the computation PDF.") from exc
    return Response(
        content=generated.content,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{generated.filename}"',
            "X-ITR-Form": generated.form_name,
            "X-Assessment-Year": generated.assessment_year,
        },
    )
