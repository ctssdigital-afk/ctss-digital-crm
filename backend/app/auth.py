import logging
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from fastapi import Depends, HTTPException, Request, status
from google.auth.exceptions import TransportError
from google.auth.transport.requests import Request as GoogleRequest
from google.oauth2 import id_token
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import AdminUser

logger = logging.getLogger(__name__)
SESSION_COOKIE_NAME = "ctss_admin_session"
SESSION_ISSUER = "ctss-admin"
ALLOWED_GOOGLE_ISSUERS = {"accounts.google.com", "https://accounts.google.com"}


def verify_google_id_token(credential: str, audience: str) -> dict[str, Any]:
    return id_token.verify_oauth2_token(credential, GoogleRequest(), audience)


def create_session_token(email: str) -> str:
    settings = get_settings()
    if len(settings.session_jwt_secret.encode("utf-8")) < 32:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Admin session signing needs a secret of at least 32 bytes",
        )
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {
            "sub": email,
            "iss": SESSION_ISSUER,
            "iat": now,
            "exp": now + timedelta(minutes=settings.session_jwt_expiry_minutes),
        },
        settings.session_jwt_secret,
        algorithm="HS256",
    )


def require_trusted_origin(request: Request) -> None:
    if request.headers.get("origin") not in get_settings().cors_origin_list:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Untrusted request origin")


def require_admin(request: Request, db: Session = Depends(get_db)) -> str:
    token = request.cookies.get(SESSION_COOKIE_NAME)
    settings = get_settings()
    if not token or not settings.session_jwt_secret:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Admin sign-in required")
    if len(settings.session_jwt_secret.encode("utf-8")) < 32:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Admin session signing needs a secret of at least 32 bytes",
        )
    try:
        payload = jwt.decode(
            token,
            settings.session_jwt_secret,
            algorithms=["HS256"],
            issuer=SESSION_ISSUER,
        )
    except jwt.InvalidTokenError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid admin session") from exc

    email = payload.get("sub")
    if not isinstance(email, str):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid admin session")
    admin = db.get(AdminUser, email)
    if admin is None or not admin.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Admin access is inactive")
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        require_trusted_origin(request)
    return email


def verify_google_claims(credential: str, client_id: str) -> dict[str, Any]:
    try:
        claims = verify_google_id_token(credential, client_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Google ID token") from exc
    except TransportError as exc:
        logger.exception("Could not retrieve Google token verification keys")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google token verification is temporarily unavailable",
        ) from exc

    if claims.get("iss") not in ALLOWED_GOOGLE_ISSUERS:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Google token issuer")
    if claims.get("email_verified") is not True:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Google email is not verified")
    email = claims.get("email")
    if not isinstance(email, str) or not email.strip():
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Google token has no email")
    claims["email"] = email.strip().lower()
    return claims
