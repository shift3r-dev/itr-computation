"""FastAPI interface for secure ITR inspection and computation generation."""

from __future__ import annotations

import os
import hashlib
import re
import time
from collections import defaultdict, deque
from collections.abc import Callable
from functools import cache
from typing import Any

from fastapi import Depends, FastAPI, File, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from sqlalchemy import delete, func, or_, select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.backend.api_models import (
    ComputationUpdate,
    FeedbackRequest,
    LoginRequest,
    RefreshRequest,
    SignupRequest,
    TokenResponse,
)
from app.backend.auth import (
    current_user,
    decode_token,
    hash_password,
    issue_tokens,
    optional_user,
    verify_password,
)
from app.backend.db import Computation, Feedback, RefreshSession, User, get_db, init_db
from app.backend.service import (
    MAX_JSON_BYTES,
    generate_computation_pdf,
    inspect_return,
    supported_forms_metadata,
)
from parser import ITRParseError
from app.backend.storage import StorageUnavailable, storage

NON_AFFILIATION_NOTICE = (
    "This software is an independent utility and is not affiliated with or endorsed by the "
    "Income Tax Department of India."
)

app = FastAPI(
    title="ITR Computation Platform API",
    version="2.0.0",
    description=(
        "Inspects ITR-1/2/3/4 JSON and generates professional computation PDFs without retaining "
        "uploads by default. " + NON_AFFILIATION_NOTICE
    ),
)

allowed_origins = [
    origin.strip()
    for origin in os.getenv("CORS_ALLOWED_ORIGINS", "http://localhost:5173").split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Accept", "Content-Type", "Authorization"],
)


@cache
def _ensure_database() -> None:
    """Cache successful initialization only, so a later request can retry."""
    init_db()


@app.on_event("startup")
def startup() -> None:
    """Anonymous inspection and PDF generation do not require a database."""
    if ACCOUNTS_ENABLED:
        _ensure_database()


_request_windows: dict[str, deque[float]] = defaultdict(deque)
RATE_LIMIT = int(os.getenv("RATE_LIMIT_PER_MINUTE", "30"))
ACCOUNTS_ENABLED = os.getenv("ACCOUNTS_ENABLED", "false").lower() == "true"


def _require_accounts() -> None:
    """Reject dormant account/history endpoints during the anonymous launch."""

    if not ACCOUNTS_ENABLED:
        raise HTTPException(status_code=404, detail="User accounts are not enabled.")


def _check_rate_limit(request: Request) -> None:
    """Apply a privacy-preserving in-memory per-IP request limit."""

    client = request.client.host if request.client else "unknown"
    now = time.monotonic()
    window = _request_windows[client]
    while window and now - window[0] >= 60:
        window.popleft()
    if len(window) >= RATE_LIMIT:
        raise HTTPException(status_code=429, detail="Too many requests. Please retry in one minute.")
    window.append(now)


async def _read_upload(file: UploadFile) -> bytes:
    """Read one bounded JSON upload and close it immediately."""

    filename = file.filename or "return.json"
    if not filename.lower().endswith(".json"):
        await file.close()
        raise HTTPException(status_code=415, detail="Select an Income Tax Department .json file.")
    content = await file.read(MAX_JSON_BYTES + 1)
    await file.close()
    if len(content) > MAX_JSON_BYTES:
        raise HTTPException(status_code=413, detail="JSON upload exceeds the 10 MB limit.")
    return content


@app.middleware("http")
async def security_headers(request: Request, call_next: Callable[..., Any]) -> Response:
    """Prevent storage, framing and content-type confusion for sensitive responses."""

    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
    return response


@app.get("/", response_class=JSONResponse)
async def index() -> dict[str, Any]:
    """Return public service identity without sensitive operational details."""

    return {
        "service": "itr-computation",
        "version": "2.0.0",
        "accounts_enabled": ACCOUNTS_ENABLED,
        "notice": NON_AFFILIATION_NOTICE,
        **supported_forms_metadata(),
    }


@app.get("/health", response_class=JSONResponse)
async def health() -> dict[str, str]:
    """Return a non-sensitive health response."""

    return {"status": "ok", "service": "itr-computation"}


@app.get("/v1/forms", response_class=JSONResponse)
async def forms() -> dict[str, Any]:
    """Return supported and recognized ITR form metadata."""

    return supported_forms_metadata()


def _normalize_email(email: str) -> str:
    value = email.strip().lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
        raise HTTPException(status_code=422, detail="Enter a valid email address.")
    return value


@app.post("/v1/auth/signup", response_model=TokenResponse, status_code=201)
async def signup(payload: SignupRequest, request: Request, db: Session = Depends(get_db)) -> TokenResponse:
    """Create an email account and issue a rotated token pair."""

    _require_accounts()
    _check_rate_limit(request)
    email = _normalize_email(payload.email)
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    user = User(
        email=email,
        display_name=payload.display_name.strip(),
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    access, refresh = issue_tokens(db, user)
    return TokenResponse(access_token=access, refresh_token=refresh)


@app.post("/v1/auth/login", response_model=TokenResponse)
async def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)) -> TokenResponse:
    """Authenticate without revealing whether an email is registered."""

    _require_accounts()
    _check_rate_limit(request)
    email = _normalize_email(payload.email)
    user = db.scalar(select(User).where(User.email == email))
    if not user or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    access, refresh = issue_tokens(db, user)
    return TokenResponse(access_token=access, refresh_token=refresh)


@app.post("/v1/auth/refresh", response_model=TokenResponse)
async def refresh_tokens(
    payload: RefreshRequest, request: Request, db: Session = Depends(get_db)
) -> TokenResponse:
    """Rotate a refresh token and revoke the previously used session."""

    _require_accounts()
    _check_rate_limit(request)
    claims = decode_token(payload.refresh_token, "refresh")
    token_hash = hashlib.sha256(payload.refresh_token.encode()).hexdigest()
    session = db.scalar(select(RefreshSession).where(RefreshSession.token_hash == token_hash))
    if not session:
        raise HTTPException(status_code=401, detail="Refresh session is no longer active.")
    user = db.get(User, claims.get("sub"))
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User account is unavailable.")
    db.delete(session)
    db.commit()
    access, refresh = issue_tokens(db, user)
    return TokenResponse(access_token=access, refresh_token=refresh)


@app.post("/v1/auth/logout", status_code=204)
async def logout(payload: RefreshRequest, db: Session = Depends(get_db)) -> Response:
    """Revoke one refresh session."""

    _require_accounts()
    token_hash = hashlib.sha256(payload.refresh_token.encode()).hexdigest()
    session = db.scalar(select(RefreshSession).where(RefreshSession.token_hash == token_hash))
    if session:
        db.delete(session)
        db.commit()
    return Response(status_code=204)


@app.get("/v1/auth/me", response_class=JSONResponse)
async def me(user: User = Depends(current_user)) -> dict[str, Any]:
    """Return non-sensitive account details."""

    return {
        "id": user.id,
        "email": user.email,
        "display_name": user.display_name,
        "is_admin": user.is_admin,
        "created_at": user.created_at.isoformat(),
    }


@app.delete("/v1/auth/account", status_code=204)
async def delete_account(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Permanently delete an account and all associated stored reports."""

    computations = list(
        db.scalars(select(Computation).where(Computation.user_id == user.id))
    )
    try:
        for computation in computations:
            if computation.object_key:
                storage.delete(computation.object_key)
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail="Stored reports could not be deleted. Please retry before deleting the account.",
        ) from exc

    db.execute(delete(Computation).where(Computation.user_id == user.id))
    db.execute(delete(RefreshSession).where(RefreshSession.user_id == user.id))
    db.execute(delete(Feedback).where(Feedback.user_id == user.id))
    db.delete(user)
    db.commit()
    return Response(status_code=204)


@app.post("/v1/inspect", response_class=JSONResponse)
async def inspect(request: Request, file: UploadFile = File(...)) -> dict[str, Any]:
    """Return masked taxpayer metadata and human-readable validation results."""

    _check_rate_limit(request)
    content = await _read_upload(file)
    try:
        return inspect_return(content, file.filename or "return.json").to_dict()
    except ITRParseError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/v1/generate", response_class=Response)
async def generate(
    request: Request,
    file: UploadFile = File(...),
    save_history: bool = Query(default=False),
    display_name: str | None = Query(default=None, max_length=180),
    db: Session = Depends(get_db),
) -> Response:
    """Generate and return a professional PDF from ITR-1 through ITR-4 JSON."""

    _check_rate_limit(request)
    content = await _read_upload(file)
    try:
        generated = generate_computation_pdf(content, file.filename or "return.json")
    except ITRParseError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Unable to generate the computation PDF.") from exc
    if save_history:
        if not ACCOUNTS_ENABLED:
            raise HTTPException(status_code=400, detail="Cloud history is not enabled.")
        user = optional_user(request, db)
        if not user:
            raise HTTPException(status_code=401, detail="Sign in to save computation history.")
        try:
            object_key = storage.put_pdf(user.id, generated.content)
        except StorageUnavailable as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        inspection = inspect_return(content, file.filename or "return.json")
        db.add(
            Computation(
                user_id=user.id,
                display_name=(display_name or generated.filename).strip(),
                form_name=generated.form_name,
                assessment_year=generated.assessment_year,
                taxpayer_name=inspection.taxpayer_name,
                masked_pan=inspection.masked_pan,
                pdf_size=len(generated.content),
                object_key=object_key,
            )
        )
        db.commit()
    return Response(
        content=generated.content,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{generated.filename}"',
            "X-ITR-Form": generated.form_name,
            "X-Assessment-Year": generated.assessment_year,
        },
    )


def _computation_dict(item: Computation) -> dict[str, Any]:
    return {
        "id": item.id,
        "display_name": item.display_name,
        "form_name": item.form_name,
        "assessment_year": item.assessment_year,
        "taxpayer_name": item.taxpayer_name,
        "masked_pan": item.masked_pan,
        "pdf_size": item.pdf_size,
        "favorite": item.favorite,
        "created_at": item.created_at.isoformat(),
        "download_available": bool(item.object_key),
    }


@app.get("/v1/history", response_class=JSONResponse)
async def history(
    search: str = Query(default="", max_length=120),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Search and paginate the authenticated user's saved reports."""

    filters = [Computation.user_id == user.id]
    if search.strip():
        pattern = f"%{search.strip()}%"
        filters.append(
            or_(
                Computation.display_name.ilike(pattern),
                Computation.taxpayer_name.ilike(pattern),
                Computation.masked_pan.ilike(pattern),
                Computation.assessment_year.ilike(pattern),
            )
        )
    query = select(Computation).where(*filters)
    query = query.order_by(Computation.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    items = list(db.scalars(query))
    total = db.scalar(select(func.count()).select_from(Computation).where(*filters)) or 0
    return {"items": [_computation_dict(item) for item in items], "page": page, "page_size": page_size, "total": total}


@app.patch("/v1/history/{computation_id}", response_class=JSONResponse)
async def update_history(
    computation_id: str,
    payload: ComputationUpdate,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    item = db.scalar(
        select(Computation).where(Computation.id == computation_id, Computation.user_id == user.id)
    )
    if not item:
        raise HTTPException(status_code=404, detail="Saved computation was not found.")
    if payload.display_name is not None:
        item.display_name = payload.display_name.strip()
    if payload.favorite is not None:
        item.favorite = payload.favorite
    db.commit()
    return _computation_dict(item)


@app.get("/v1/history/{computation_id}/download", response_class=Response)
async def download_history(
    computation_id: str,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> Response:
    item = db.scalar(
        select(Computation).where(Computation.id == computation_id, Computation.user_id == user.id)
    )
    if not item or not item.object_key:
        raise HTTPException(status_code=404, detail="Saved PDF was not found.")
    content = storage.get_pdf(item.object_key)
    filename = item.display_name if item.display_name.lower().endswith(".pdf") else f"{item.display_name}.pdf"
    filename = filename.replace('"', "")
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.delete("/v1/history/{computation_id}", status_code=204)
async def delete_history(
    computation_id: str,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> Response:
    item = db.scalar(
        select(Computation).where(Computation.id == computation_id, Computation.user_id == user.id)
    )
    if not item:
        raise HTTPException(status_code=404, detail="Saved computation was not found.")
    if item.object_key:
        storage.delete(item.object_key)
    db.delete(item)
    db.commit()
    return Response(status_code=204)


@app.post("/v1/feedback", status_code=201)
def feedback(
    payload: FeedbackRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    try:
        _ensure_database()
        user = optional_user(request, db)
        db.add(
            Feedback(
                user_id=user.id if user else None,
                rating=payload.rating,
                message=payload.message.strip(),
            )
        )
        db.commit()
    except OperationalError:
        db.rollback()
        raise HTTPException(status_code=503, detail="Feedback storage is temporarily unavailable.") from None
    return {"status": "received"}


@app.get("/v1/admin/statistics", response_class=JSONResponse)
async def admin_statistics(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict[str, int]:
    if not user.is_admin:
        raise HTTPException(status_code=403, detail="Administrator access is required.")
    return {
        "users": db.scalar(select(func.count()).select_from(User)) or 0,
        "saved_computations": db.scalar(select(func.count()).select_from(Computation)) or 0,
        "feedback_entries": db.scalar(select(func.count()).select_from(Feedback)) or 0,
    }
