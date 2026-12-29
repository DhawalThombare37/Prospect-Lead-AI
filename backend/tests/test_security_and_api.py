"""Integration tests for auth, Fernet key encryption, searches, leads, and GDPR delete."""

import time
from types import SimpleNamespace
from unittest.mock import Mock

import jwt
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi.testclient import TestClient

from app.models.lead import Lead, LeadNote, LeadStatus
from app.models.user import User, UserProviderKey
from app.neon_auth import verify_neon_token
from app.security import create_access_token, decrypt_secret, encrypt_secret


def test_fernet_roundtrip() -> None:
    secret = "apollo_live_secret_123456"
    token = encrypt_secret(secret)
    assert token != secret
    assert decrypt_secret(token) == secret


def test_neon_token_checks_signature_issuer_and_audience(monkeypatch) -> None:
    private_key = Ed25519PrivateKey.generate()
    issuer = "https://auth.example.test"
    token = jwt.encode(
        {
            "sub": "neon-user-1",
            "email": "verified@example.com",
            "emailVerified": True,
            "iss": issuer,
            "aud": issuer,
            "exp": int(time.time()) + 60,
        },
        private_key,
        algorithm="EdDSA",
        headers={"kid": "test-key"},
    )
    client = SimpleNamespace(
        get_signing_key_from_jwt=Mock(
            return_value=SimpleNamespace(key=private_key.public_key())
        )
    )
    monkeypatch.setattr("app.neon_auth._get_jwks_client", lambda _url: client)

    claims = verify_neon_token(
        token,
        f"{issuer}/neondb/auth",
        f"{issuer}/neondb/auth/.well-known/jwks.json",
    )

    assert claims["sub"] == "neon-user-1"
    assert claims["emailVerified"] is True


def test_neon_verified_email_links_existing_user_without_losing_leads(
    client: TestClient, db_session, monkeypatch
) -> None:
    old_user = User(
        email="founder@example.com",
        password_hash="existing-password-hash",
    )
    db_session.add(old_user)
    db_session.commit()
    old_lead = Lead(
        user_id=old_user.id,
        full_name="Existing Prospect",
        source="github",
        status=LeadStatus.NEW,
    )
    db_session.add(old_lead)
    db_session.commit()
    existing_user_id = old_user.id
    existing_lead_id = old_lead.id

    monkeypatch.setattr(
        "app.api.deps.verify_neon_token",
        Mock(return_value={
            "sub": "neon-user-verified",
            "email": "FOUNDER@example.com",
            "emailVerified": True,
        }),
    )

    response = client.get(
        "/auth/me",
        headers={"Authorization": "Bearer neon-test-token"},
    )

    assert response.status_code == 200
    assert response.json()["id"] == existing_user_id
    assert db_session.query(User).filter_by(id=existing_user_id).one().neon_auth_user_id == (
        "neon-user-verified"
    )
    assert db_session.query(Lead).filter_by(id=existing_lead_id).count() == 1


def test_unverified_neon_email_cannot_claim_existing_account(
    client: TestClient, db_session, monkeypatch
) -> None:
    old_user = User(
        email="owner@example.com",
        password_hash="existing-password-hash",
    )
    db_session.add(old_user)
    db_session.commit()
    old_lead = Lead(
        user_id=old_user.id,
        full_name="Private Prospect",
        source="github",
        status=LeadStatus.NEW,
    )
    db_session.add(old_lead)
    db_session.commit()

    monkeypatch.setattr(
        "app.api.deps.verify_neon_token",
        Mock(return_value={
            "sub": "neon-user-unverified",
            "email": "owner@example.com",
            "emailVerified": False,
        }),
    )

    response = client.get(
        "/auth/me",
        headers={"Authorization": "Bearer neon-test-token"},
    )

    assert response.status_code == 403
    assert old_user.neon_auth_user_id is None
    assert db_session.query(Lead).filter_by(id=old_lead.id).count() == 1


def test_delete_lead_note_only_deletes_notes_for_owned_leads(
    client: TestClient, db_session, sample_user: User
) -> None:
    own_lead = Lead(
        user_id=sample_user.id,
        full_name="Owned Prospect",
        source="github",
        status=LeadStatus.NEW,
    )
    other_user = User(
        email="other@example.com",
        password_hash="existing-password-hash",
    )
    db_session.add_all([own_lead, other_user])
    db_session.commit()
    own_note = LeadNote(lead_id=own_lead.id, note="Remove this note")
    other_lead = Lead(
        user_id=other_user.id,
        full_name="Other Prospect",
        source="github",
        status=LeadStatus.NEW,
    )
    db_session.add_all([own_note, other_lead])
    db_session.commit()
    other_note = LeadNote(lead_id=other_lead.id, note="Keep this private note")
    db_session.add(other_note)
    db_session.commit()
    own_note_id = own_note.id
    other_note_id = other_note.id
    headers = {
        "Authorization": f"Bearer {create_access_token(sample_user.id, sample_user.email)}"
    }

    own_response = client.delete(
        f"/leads/{own_lead.id}/notes/{own_note_id}",
        headers=headers,
    )
    other_response = client.delete(
        f"/leads/{other_lead.id}/notes/{other_note_id}",
        headers=headers,
    )

    assert own_response.status_code == 204
    assert other_response.status_code == 404
    assert db_session.query(LeadNote).filter_by(id=own_note_id).count() == 0
    assert db_session.query(LeadNote).filter_by(id=other_note_id).count() == 1


def test_full_auth_search_leads_export_and_delete_flow(client: TestClient) -> None:
    # 1. Register
    reg = client.post(
        "/auth/register",
        json={"email": "founder@startup.io", "password": "Password123!"},
    )
    assert reg.status_code == 201
    tokens = reg.json()
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    # 2. Refresh token
    ref = client.post(
        "/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert ref.status_code == 200
    assert ref.json()["access_token"]

    # 3. Preview parsed filters
    parse_res = client.post(
        "/searches/parse",
        json={"query": "Find CTOs at SaaS startups in Pune with 50-200 employees", "limit": 5},
        headers=headers,
    )
    assert parse_res.status_code == 200
    assert "CTO" in parse_res.json()["filters"]["job_titles"]

    # 4. Run search job using free MockProvider
    search_res = client.post(
        "/searches",
        json={
            "query": "Find CTOs at SaaS startups in Pune with 50-200 employees",
            "offer_context": "an AI workflow assistant for engineering teams",
            "provider": "mock",
            "limit": 5,
        },
        headers=headers,
    )
    assert search_res.status_code == 202
    job_id = search_res.json()["job_id"]

    # BackgroundTasks completes synchronously inside TestClient context
    job_status = client.get(f"/searches/{job_id}", headers=headers)
    assert job_status.status_code == 200
    assert job_status.json()["status"] == "completed"
    assert job_status.json()["total_found"] >= 1
    first_job_total = job_status.json()["total_found"]

    # Repeated searches reuse records but still show them under the new job.
    repeated_search_res = client.post(
        "/searches",
        json={
            "query": "Find CTOs at SaaS startups in Pune with 50-200 employees",
            "provider": "mock",
            "limit": 5,
        },
        headers=headers,
    )
    assert repeated_search_res.status_code == 202
    repeated_job_id = repeated_search_res.json()["job_id"]
    repeated_job_status = client.get(f"/searches/{repeated_job_id}", headers=headers)
    assert repeated_job_status.status_code == 200
    assert repeated_job_status.json()["total_found"] == first_job_total

    # 5. List leads, update status, add note, export CSV & XLSX, and delete lead
    leads_res = client.get("/leads", headers=headers)
    assert leads_res.status_code == 200
    items = leads_res.json()["items"]
    assert len(items) >= 1
    repeated_job_leads = client.get(
        f"/leads?search_job_id={repeated_job_id}", headers=headers
    )
    assert repeated_job_leads.status_code == 200
    assert {lead["id"] for lead in repeated_job_leads.json()["items"]} == {
        lead["id"] for lead in items
    }
    delete_history = client.delete(f"/searches/{repeated_job_id}", headers=headers)
    assert delete_history.status_code == 204
    assert client.get(f"/searches/{repeated_job_id}", headers=headers).status_code == 404
    assert client.get("/leads", headers=headers).json()["total"] == len(items)
    lead_id = items[0]["id"]
    lead_detail = client.get(f"/leads/{lead_id}", headers=headers)
    assert lead_detail.status_code == 200
    assert "AI workflow assistant" in lead_detail.json()["outreach_opener"]
    assert lead_detail.json()["conversation_angle"]

    patch_res = client.patch(
        f"/leads/{lead_id}",
        json={"status": "qualified"},
        headers=headers,
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["status"] == "qualified"

    note_res = client.post(
        f"/leads/{lead_id}/notes",
        json={"note": "Reached out via intro"},
        headers=headers,
    )
    assert note_res.status_code == 201

    csv_export = client.get("/leads/export?format=csv", headers=headers)
    assert csv_export.status_code == 200
    assert "full_name" in csv_export.text

    xlsx_export = client.get("/leads/export?format=xlsx", headers=headers)
    assert xlsx_export.status_code == 200
    assert len(xlsx_export.content) > 100

    del_res = client.delete(f"/leads/{lead_id}", headers=headers)
    assert del_res.status_code == 204

    re_search = client.post(
        "/searches",
        json={
            "query": "Find CTOs at SaaS startups in Pune with 50-200 employees",
            "provider": "mock",
            "limit": 5,
        },
        headers=headers,
    )
    assert re_search.status_code == 202
    re_search_status = client.get(
        f"/searches/{re_search.json()['job_id']}",
        headers=headers,
    )
    assert re_search_status.json()["total_found"] >= 1


def test_lead_detail_returns_fit_and_conversation_guidance(
    client: TestClient, db_session
) -> None:
    registered = client.post(
        "/auth/register",
        json={"email": "research@example.com", "password": "ValidPassword123!"},
    )
    headers = {"Authorization": f"Bearer {registered.json()['access_token']}"}
    user = db_session.query(User).filter_by(email="research@example.com").one()
    lead = Lead(
        user_id=user.id,
        full_name="Meera Deshmukh",
        company="StackFlow India",
        job_title="Chief Technology Officer",
        score=88,
        score_reason="Strong role match",
        fit_analysis="CTO role and SaaS company match the target.",
        conversation_angle="Ask about current technology priorities.",
        source="prospeo",
        status=LeadStatus.NEW,
    )
    db_session.add(lead)
    db_session.commit()

    response = client.get(f"/leads/{lead.id}", headers=headers)

    assert response.status_code == 200
    assert response.json()["fit_analysis"] == lead.fit_analysis
    assert response.json()["conversation_angle"] == lead.conversation_angle


def test_bulk_and_all_lead_deletion_are_user_scoped_and_not_suppressions(
    client: TestClient, db_session
) -> None:
    registered_users = []
    headers_by_email = {}
    for email in ("lead-owner@example.com", "other-user@example.com"):
        response = client.post(
            "/auth/register",
            json={"email": email, "password": "ValidPassword123!"},
        )
        assert response.status_code == 201
        registered_users.append(db_session.query(User).filter_by(email=email).one())
        headers_by_email[email] = {
            "Authorization": f"Bearer {response.json()['access_token']}"
        }

    owner, other_user = registered_users
    leads = [
        Lead(
            user_id=owner.id,
            full_name="Selected Lead",
            email="selected@example.com",
            linkedin_url="https://example.com/selected",
            source="mock",
            status=LeadStatus.NEW,
        ),
        Lead(
            user_id=owner.id,
            full_name="Remaining Lead",
            email="remaining@example.com",
            linkedin_url="https://example.com/remaining",
            source="mock",
            status=LeadStatus.NEW,
        ),
        Lead(
            user_id=other_user.id,
            full_name="Other User Lead",
            email="other@example.com",
            linkedin_url="https://example.com/other",
            source="mock",
            status=LeadStatus.NEW,
        ),
    ]
    db_session.add_all(leads)
    db_session.commit()
    db_session.add(LeadNote(lead_id=leads[0].id, note="Remove this note too"))
    db_session.commit()

    bulk_response = client.post(
        "/leads/bulk-delete",
        json={"lead_ids": [leads[0].id, leads[2].id]},
        headers=headers_by_email["lead-owner@example.com"],
    )
    assert bulk_response.status_code == 200
    assert bulk_response.json()["deleted"] == 1
    assert db_session.query(LeadNote).filter_by(lead_id=leads[0].id).count() == 0
    assert db_session.query(Lead).filter_by(id=leads[2].id).count() == 1

    all_response = client.delete(
        "/leads",
        headers=headers_by_email["lead-owner@example.com"],
    )
    assert all_response.status_code == 200
    assert all_response.json()["deleted"] == 1
    assert db_session.query(Lead).filter_by(user_id=owner.id).count() == 0
    assert db_session.query(Lead).filter_by(user_id=other_user.id).count() == 1
    suppressions = client.get(
        "/settings/suppression",
        headers=headers_by_email["lead-owner@example.com"],
    )
    assert suppressions.status_code == 200
    assert suppressions.json() == []


def test_leads_can_be_filtered_and_exported_by_source(
    client: TestClient, db_session
) -> None:
    registered = client.post(
        "/auth/register",
        json={"email": "source-filter@example.com", "password": "ValidPassword123!"},
    )
    headers = {"Authorization": f"Bearer {registered.json()['access_token']}"}
    user = db_session.query(User).filter_by(email="source-filter@example.com").one()
    db_session.add_all(
        [
            Lead(
                user_id=user.id,
                full_name="Prospeo Person",
                source="prospeo",
                status=LeadStatus.NEW,
            ),
            Lead(
                user_id=user.id,
                full_name="GitHub Person",
                source="github",
                status=LeadStatus.NEW,
            ),
        ]
    )
    db_session.commit()

    response = client.get("/leads?source=PROSPEO", headers=headers)
    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["full_name"] == "Prospeo Person"

    sources = client.get("/leads/sources", headers=headers)
    assert sources.status_code == 200
    assert sources.json() == ["github", "prospeo"]

    export = client.get("/leads/export?source=prospeo", headers=headers)
    assert export.status_code == 200
    assert "Prospeo Person" in export.text
    assert "GitHub Person" not in export.text


def test_provider_keys_are_encrypted_and_scoped_per_user(
    client: TestClient, db_session
) -> None:
    users = [
        ("first@example.com", "FirstUser123!"),
        ("second@example.com", "SecondUser123!"),
    ]
    tokens = []
    for email, password in users:
        response = client.post(
            "/auth/register",
            json={"email": email, "password": password},
        )
        assert response.status_code == 201
        tokens.append(response.json()["access_token"])

    keys = ["first-user-provider-key", "second-user-provider-key"]
    for token, key in zip(tokens, keys):
        response = client.put(
            "/settings/provider-keys",
            json={"provider_name": "apollo", "api_key": key},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200

    stored_rows = db_session.query(UserProviderKey).order_by(UserProviderKey.user_id).all()
    assert len(stored_rows) == 2
    assert [decrypt_secret(row.encrypted_api_key) for row in stored_rows] == keys
    assert all(row.encrypted_api_key not in keys for row in stored_rows)

    for token, expected_key in zip(tokens, keys):
        response = client.get(
            "/settings/provider-keys",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200
        assert len(response.json()) == 1
        assert response.json()[0]["provider_name"] == "apollo"
        assert response.json()[0]["masked_key"] == (
            f"{expected_key[:4]}...{expected_key[-4:]}"
        )


def test_search_history_delete_is_scoped_to_authenticated_user(client: TestClient) -> None:
    first = client.post(
        "/auth/register",
        json={"email": "owner@example.com", "password": "OwnerUser123!"},
    )
    second = client.post(
        "/auth/register",
        json={"email": "other@example.com", "password": "OtherUser123!"},
    )
    first_headers = {"Authorization": f"Bearer {first.json()['access_token']}"}
    second_headers = {"Authorization": f"Bearer {second.json()['access_token']}"}

    created = client.post(
        "/searches",
        json={
            "query": "Find CTOs in Pune",
            "provider": "mock",
            "limit": 1,
        },
        headers=first_headers,
    )
    job_id = created.json()["job_id"]

    forbidden_delete = client.delete(f"/searches/{job_id}", headers=second_headers)
    assert forbidden_delete.status_code == 404
    assert client.get(f"/searches/{job_id}", headers=first_headers).status_code == 200
