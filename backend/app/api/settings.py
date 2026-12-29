"""Settings routes: provider catalog, encrypted API keys, and suppression list."""

from typing import Dict, List

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database import get_db
from app.models.suppression import SuppressionEntry
from app.models.user import User, UserProviderKey
from app.providers.registry import list_providers
from app.schemas.settings import (
    ProviderInfoOut,
    ProviderKeyOut,
    ProviderKeyUpsertRequest,
    SuppressionCreateRequest,
    SuppressionOut,
)
from app.security import decrypt_secret, encrypt_secret

router = APIRouter(tags=["Settings"])


def _mask_key(secret: str) -> str:
    if len(secret) <= 8:
        return "****"
    return f"{secret[:4]}...{secret[-4:]}"


@router.get("/providers", response_model=List[ProviderInfoOut])
def get_available_providers(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[ProviderInfoOut]:
    """List all registered lead providers and whether each is configured for the user."""
    rows = (
        db.query(UserProviderKey)
        .filter(UserProviderKey.user_id == current_user.id)
        .all()
    )
    key_map: Dict[str, str] = {
        row.provider_name: decrypt_secret(row.encrypted_api_key) for row in rows
    }
    return list_providers(configured_keys=key_map)


@router.get("/settings/provider-keys", response_model=List[ProviderKeyOut])
def list_provider_keys(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[ProviderKeyOut]:
    """List masked provider API keys stored encrypted for the current user."""
    rows = (
        db.query(UserProviderKey)
        .filter(UserProviderKey.user_id == current_user.id)
        .all()
    )
    return [
        ProviderKeyOut(
            provider_name=row.provider_name,
            masked_key=_mask_key(decrypt_secret(row.encrypted_api_key)),
            updated_at=row.updated_at,
        )
        for row in rows
    ]


@router.put("/settings/provider-keys", response_model=ProviderKeyOut)
def upsert_provider_key(
    payload: ProviderKeyUpsertRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ProviderKeyOut:
    """Encrypt (Fernet) and store a provider API key for the authenticated user."""
    provider_name = payload.provider_name.strip().lower()
    encrypted = encrypt_secret(payload.api_key.strip())

    row = (
        db.query(UserProviderKey)
        .filter(
            UserProviderKey.user_id == current_user.id,
            UserProviderKey.provider_name == provider_name,
        )
        .first()
    )
    if row:
        row.encrypted_api_key = encrypted
    else:
        row = UserProviderKey(
            user_id=current_user.id,
            provider_name=provider_name,
            encrypted_api_key=encrypted,
        )
        db.add(row)

    db.commit()
    db.refresh(row)
    return ProviderKeyOut(
        provider_name=row.provider_name,
        masked_key=_mask_key(payload.api_key.strip()),
        updated_at=row.updated_at,
    )


@router.delete("/settings/provider-keys/{provider_name}", status_code=status.HTTP_204_NO_CONTENT)
def delete_provider_key(
    provider_name: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    """Delete a stored provider API key."""
    row = (
        db.query(UserProviderKey)
        .filter(
            UserProviderKey.user_id == current_user.id,
            UserProviderKey.provider_name == provider_name.strip().lower(),
        )
        .first()
    )
    if row:
        db.delete(row)
        db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/settings/suppression", response_model=List[SuppressionOut])
def list_suppression_entries(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[SuppressionOut]:
    """List all GDPR/DPDP suppression entries for the authenticated user."""
    rows = (
        db.query(SuppressionEntry)
        .filter(SuppressionEntry.user_id == current_user.id)
        .order_by(SuppressionEntry.created_at.desc())
        .all()
    )
    return [SuppressionOut.model_validate(row) for row in rows]


@router.post(
    "/settings/suppression",
    response_model=SuppressionOut,
    status_code=status.HTTP_201_CREATED,
)
def add_suppression_entry(
    payload: SuppressionCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SuppressionOut:
    """Add an email or profile URL to the user's suppression / opt-out list."""
    entry = SuppressionEntry(
        user_id=current_user.id,
        email=payload.email,
        linkedin_url=payload.linkedin_url,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return SuppressionOut.model_validate(entry)


@router.delete("/settings/suppression/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_suppression_entry(
    entry_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    """Remove an entry from the suppression list."""
    row = (
        db.query(SuppressionEntry)
        .filter(
            SuppressionEntry.id == entry_id,
            SuppressionEntry.user_id == current_user.id,
        )
        .first()
    )
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Suppression entry not found.",
        )
    db.delete(row)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
