# AI Lead Generation Agent

A full-stack, compliance-first **AI Lead Generation Agent** web application. Users enter natural-language queries (e.g., *"Find CTOs at SaaS startups in Pune with 50-200 employees"*), preview and edit the AI-extracted filters, optionally describe what they offer, fetch professional profiles from pluggable compliant providers, deduplicate against a GDPR/DPDP suppression list, score and enrich leads with an AI pipeline, persist them in MySQL 8 or PostgreSQL (including Neon), and export them to CSV/XLSX from a React dashboard. Lead details explain the fit, suggest a role-relevant conversation angle, and draft a multi-sentence, offer-aware outreach message without inventing events or results.

> **Local development:** SQLite, deterministic local rules, GitHub public profiles, and CSV import are available. Groq and Hunter can be configured for hosted AI and professional-email data; their free quotas and terms are controlled by those services.

---

## Architecture

```mermaid
flowchart LR
    U["React 18 + Vite UI"] -->|Neon Auth JWT + REST| API["FastAPI Backend"]
    API -->|Queue Job| W["Celery Worker / FastAPI BackgroundTasks"]
    API --> DB[("MySQL 8 / Neon PostgreSQL")]
    W --> DB
    W -->|Broker| R[("Redis")]

    subgraph Agent["6-Step AI Agent Pipeline"]
        S1["1. Query Understanding (LLMClient)"]
        S2["2. Provider Search (LeadSourceProvider)"]
        S3["3. Dedup + Suppression Check"]
        S4["4. Batched Scoring (0-100)"]
        S5["5. Fit + Conversation Angle + Outreach Draft"]
        S6["6. Persist + Progress %"]
        S1 --> S2 --> S3 --> S4 --> S5 --> S6
    end

    W --> Agent
    S1 -->|Groq / Ollama / LocalRules / Claude| LLM["LLMClient Interface"]
    S2 -->|CSV / GitHub / Hunter / Apollo / Prospeo / PDL| PROV["Provider Registry"]
```

---

## Compliance & Privacy (GDPR / DPDP)

- **No LinkedIn scraping or browser automation.**
- All leads record their exact `source` (`mock`, `csv`, `github`, `hunter`, `apollo`, `prospeo`, `pdl`).
- Leads stay unique per account; repeat searches link matching existing leads to the new search so they still appear in that search's results.
- **Suppression List:** Per-user email/profile URL entries are skipped during search runs and CSV imports. Existing leads must be deleted separately when erasure is requested.
- **Search history:** Individual history entries can be deleted; saved leads remain in the Leads list.
- **Lead deletion:** Delete one lead with `DELETE /leads/{id}`, selected leads with `POST /leads/bulk-delete`, or all of the signed-in user's leads with `DELETE /leads`. Deletion removes lead notes/search links and does not create suppression entries, so a future search can find the person again.
- **Server-side Key Encryption:** Optional provider API keys are encrypted at rest with **Fernet** (`cryptography`) and scoped to the owning user. All app instances must share a stable `FERNET_KEY`.

---

## Docker deployment

This Compose setup runs the production frontend image, FastAPI API, Celery worker, and a
private Redis service. PostgreSQL and authentication remain on Neon; no local database
container is started.

1. Copy `.env.example` to `.env` and configure the Neon pooled PostgreSQL URL, Neon Auth
   URLs, exact frontend origin, and frontend/API URLs. Generate unique stable values for
   `SECRET_KEY` and `FERNET_KEY`:
   ```bash
   python -c "import secrets; print(secrets.token_urlsafe(48))"
   python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
   ```
   Never commit `.env` or `.env.local`. Keep `FERNET_KEY` unchanged after users save
   provider keys.
2. Run the Alembic migration once before starting or updating the app:
   ```bash
   docker compose run --rm backend alembic upgrade head
   ```
3. Build and start the services:
   ```bash
   docker compose up --build -d
   ```
4. Open the frontend at `http://localhost:8080`. The API is published at
   `http://localhost:8000`; configure HTTPS and a reverse proxy/load balancer before
   exposing these containers publicly.

The frontend is built into static assets and served by unprivileged Nginx. The backend
and worker run as a non-root user. Compose does not mount source code, run development
servers, include example credentials, or publish Redis. Platform deployments should
configure the same environment values through the platform's secret settings and run
`alembic upgrade head` as a release/migration command.

### Neon email and password sign-in

The frontend uses Neon Managed Better Auth for registration, email verification, sign-in,
and session restoration. The backend verifies Neon JWTs with the branch JWKS URL. Vite
needs `VITE_NEON_AUTH_URL` in `frontend/.env.local` (copy the `NEON_AUTH_BASE_URL` value
from the repo-root `.env.local`); hosted frontend builds need the same variable in their
build environment.

Email verification is required. When a verified Neon email matches an existing
application account in the backend's current database, the backend links that Neon
identity to the existing user row. Its leads, searches, provider keys, and suppression
entries remain attached to that row. Existing local password hashes cannot be transferred
to Neon, so users create a Neon account and choose a password there.

This identity link does not move records from a separate local SQLite database into
Neon's database. That requires a separate, account-scoped data copy; keep the source
database until the copy is verified. Encrypted provider API keys are not copied and must
be entered again in Settings. Using a different email starts a separate account unless
the data is explicitly copied to it.

Email/password accounts verify their email once at signup; subsequent password sign-ins
do not require another code. Google sign-in uses Google's account verification and has no
additional Neon OTP. For production Google OAuth, configure your own Google OAuth app in
Neon Auth and add the deployed app origin as a trusted domain.

The old FastAPI password endpoints return `410 Gone` by default. `LEGACY_AUTH_ENABLED`
exists only as an explicit local compatibility switch; do not enable it on a public
backend.

Add provider keys in **Settings → Optional Provider API Keys** to store them encrypted per user; Apollo keys are configured there and are never read from a shared server environment variable. Then select the provider in the search dashboard. Apollo API access depends on your plan, and search results omit email and phone. Prospeo is available through its API on all plans, but each non-empty search page costs 1 credit (up to 25 results); search results do not reveal email or mobile, which require separate enrichment. Hunter's company discovery operation is free; finding emails uses your Hunter account credits and is limited by its plan. GitHub is a public-profile source, most useful for engineering prospects; its search tries titles and company terms independently to avoid over-constraining a single query. Anonymous profile-detail lookups are capped, and emails are not guaranteed.

The Leads page shows unique saved lead records for the current filters, including source; CSV/XLSX exports use the same filters. A person found again in a later search is linked to that search rather than duplicated. Search history's Results count is the number of unique leads matched to that search, including previously saved profiles.

To honor a do-not-contact request, open **Settings → GDPR / DPDP Opt-Out & Suppression List**, add the person's email and/or profile URL, and keep the entry in the list. Future searches and CSV imports for your account skip those identifiers. This does not erase an already saved lead; delete it separately from the Leads page if erasure is requested. The list is account-specific and is not shared with the upstream provider.

---

## Local Development (Without Docker)

### Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate | Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"

# For the hosted setup, the backend also reads the repo-root .env.local
# created by Neon CLI; add GROQ_API_KEY and LLM_PROVIDER=groq there.
# For offline local development, set LLM_PROVIDER=local_rules instead.
uvicorn app.main:app --reload --port 8000
```
Run migrations before starting the backend with Neon/PostgreSQL:
```bash
alembic upgrade head
```
SQLite development databases get the lead-research columns added automatically at startup.

### Frontend
```bash
cd frontend
npm install
npm run dev
```

---

## Running Tests

### Backend (`pytest`)
```bash
cd backend
pytest -v
```
Covers:
- Natural-language query parsing & ambiguity detection (`test_query_parser.py`)
- Deduplication across email, profile URL, name+company, and suppression list (`test_deduplication.py`)
- Batched AI lead scoring (`test_scoring.py`)
- Provider registry, public providers, Hunter response handling, and CSV import (`test_providers.py`)
- JWT auth/refresh, Fernet roundtrip, search job flow, export CSV/XLSX, and GDPR delete (`test_security_and_api.py`)

### Frontend (`vitest`)
```bash
cd frontend
npm test
```

---

## Adding a New Lead Provider

Adding a new provider requires **zero changes outside `backend/app/providers/`** (`providers/__init__.py` auto-discovers every module in the package).

1. Create a new file, e.g. `backend/app/providers/my_provider.py`:
   ```python
   from typing import List
   from app.providers.base import LeadSourceProvider, RawLead
   from app.providers.registry import register_provider
   from app.schemas.search import SearchFilters

   @register_provider
   class MyCustomProvider(LeadSourceProvider):
       name = "my_custom"
       display_name = "My Custom Provider (Free)"
       description = "Fetches leads from MyCustom open API."
       requires_api_key = False
       is_free = True

       async def search(
           self, filters: SearchFilters, page: int = 1, page_size: int = 25
       ) -> List[RawLead]:
           # Query your compliant API and return RawLead items
           return []
   ```
2. Restart the backend. `GET /providers` and the Dashboard provider dropdown automatically include `"My Custom Provider (Free)"`.
