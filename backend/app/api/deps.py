"""Shared FastAPI dependencies (auth, database, rate limiter)."""

import secrets

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKClientConnectionError
from jwt.exceptions import PyJWTError
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.logging_config import get_logger
from app.models.user import User
from app.neon_auth import (
    NeonAuthConfigurationError,
    NeonAuthUnavailable,
    verify_neon_token,
)
from app.security import decode_token, hash_password

bearer_scheme = HTTPBearer(auto_error=False)
logger = get_logger(__name__)
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=[f"{get_settings().rate_limit_per_minute}/minute"],
)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Authenticate Neon sessions and preserve existing app user records."""
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication token",
        )

    settings = get_settings()
    token = credentials.credentials

    if settings.legacy_auth_enabled:
        legacy_payload = decode_token(token, expected_type="access")
        if legacy_payload and legacy_payload.get("sub"):
            try:
                legacy_user_id = int(legacy_payload["sub"])
            except (TypeError, ValueError):
                legacy_user_id = 0
            legacy_user = db.query(User).filter(User.id == legacy_user_id).first()
            if legacy_user:
                return legacy_user

    if not settings.neon_auth_base_url or not settings.neon_auth_jwks_url:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Neon Auth is not configured for this backend.",
        )

    try:
        payload = verify_neon_token(
            token,
            settings.neon_auth_base_url,
            settings.neon_auth_jwks_url,
        )
    except (NeonAuthUnavailable, PyJWKClientConnectionError) as exc:
        logger.warning("neon_auth_jwks_unavailable")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service is temporarily unavailable.",
        ) from exc
    except NeonAuthConfigurationError as exc:
        logger.error("neon_auth_configuration_invalid")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Neon Auth is not configured correctly.",
        ) from exc
    except PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired Neon Auth session.",
        ) from exc

    subject = payload.get("sub")
    email_claim = payload.get("email")
    if not isinstance(subject, str) or not subject or not isinstance(email_claim, str):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Neon Auth session is missing required user information.",
        )

    email = email_claim.strip().lower()
    if not email or payload.get("emailVerified") is not True:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Verify your email before accessing saved leads and account data.",
        )

    user = db.query(User).filter(User.neon_auth_user_id == subject).first()
    if user:
        if user.email != email:
            email_owner = db.query(User).filter(User.email == email).first()
            if email_owner and email_owner.id != user.id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="This verified email is already linked to another account.",
                )
            user.email = email
            try:
                db.commit()
            except IntegrityError as exc:
                db.rollback()
                logger.warning("neon_auth_email_update_conflict")
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="This verified email is already linked to another account.",
                ) from exc
        return user

    user = db.query(User).filter(User.email == email).first()
    if user:
        if user.neon_auth_user_id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This account is already linked to another Neon Auth user.",
            )
        user.neon_auth_user_id = subject
    else:
        user = User(
            email=email,
            password_hash=hash_password(secrets.token_urlsafe(48)),
            neon_auth_user_id=subject,
        )
        db.add(user)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        linked_user = db.query(User).filter(User.neon_auth_user_id == subject).first()
        if linked_user:
            return linked_user
        logger.warning("neon_auth_user_link_conflict")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Could not link this Neon Auth user to an application account.",
        ) from exc

    db.refresh(user)
    return user
