# <h1 align="center"> AI Lead Generation Agent </h1>

<p align="center">
  Discover relevant prospects, understand why they fit, and write thoughtful outreach—without juggling spreadsheets and disconnected tools.
</p>

<p align="center">
  <img alt="Python 3.12" src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white">
  <img alt="React 18" src="https://img.shields.io/badge/UI-React_18-61DAFB?logo=react&logoColor=20232A">
  <img alt="Neon Postgres" src="https://img.shields.io/badge/Database-Neon_Postgres-00E599?logo=postgresql&logoColor=20232A">
</p>

An AI-assisted prospecting workspace for searching, reviewing, and organizing leads. Describe the people and companies you want to reach; the app turns that request into filters, searches configured data sources, analyzes the results, and drafts personalized outreach based on available profile evidence.

Live link (deployed on Render): https://prospect-lead-ai-1.onrender.com/login
 
> **Deployment note:** The current Render setup uses FastAPI background tasks (`TASK_RUNNER=fastapi`) because Render does not offer a free Background Worker. A separate Celery + Redis worker is supported for deployments that can run one.

## What you can do

- **Search in natural language** and review or adjust the filters before starting a search.
- **Find prospects** through supported providers such as GitHub, Prospeo, Apollo, and Hunter, or import a CSV.
- **Review lead fit** with an AI score, fit analysis, supporting evidence, timing insights, and a relevant conversation angle.
- **Draft personalized outreach** grounded in the lead and company information available to the app.
- **Manage leads** with search history, notes, filtering, and CSV/XLSX exports.
- **Protect opt-outs** with an account-specific suppression list for email addresses and profile URLs.
- **Bring provider credentials** in Settings. User-supplied provider keys are encrypted before being stored.

AI-generated scores and drafts are suggestions. Verify prospect information before using it in outreach.

## How it works

```mermaid
flowchart LR
    Browser["React + TypeScript"] -->|"Sign-in / session"| Auth["Neon Managed Better Auth"]
    Browser -->|"REST requests + JWT"| API["FastAPI"]
    API --> DB[("Neon PostgreSQL")]
    API --> Sources["Lead providers / CSV"]
    API --> LLM["Configured AI provider"]
    API --> Jobs["FastAPI BackgroundTasks<br/>(current Render setup)"]
    Jobs --> DB
    API -. "Optional queued jobs" .-> Redis["Redis"]
    Redis -.-> Worker["Celery worker"]
    Worker --> DB
```

### Search pipeline

1. Parse the request into editable prospect filters.
2. Search the selected provider and normalize its results.
3. Deduplicate prospects and apply the signed-in user's suppression entries.
4. Score the remaining leads against the search criteria.
5. Generate fit notes, evidence, a conversation angle, and an outreach draft.
6. Save the results and report job progress in the app.

## Technology

| Area | Technology |
| --- | --- |
| Frontend | React 18, TypeScript, Vite, React Router |
| API | Python 3.12, FastAPI, Pydantic |
| Persistence | SQLAlchemy, Alembic, Neon PostgreSQL (hosted), SQLite (local development) |
| Authentication | Neon Managed Better Auth; the API validates Neon-issued JWTs |
| AI | Groq by default; Anthropic, Ollama, and deterministic local rules are also supported |
| Lead sources | GitHub, Prospeo, Apollo, Hunter, PDL, CSV, and mock provider |
| Background work | FastAPI BackgroundTasks for the current free Render setup; optional Celery + Redis |
| Containers | Docker; Nginx serves the built frontend image |

The hosted setup uses Groq and does **not** require Ollama. Ollama is only needed if you explicitly choose an Ollama mode and run an Ollama server yourself. Groq rate limits are retried once; if the limit persists, the app reports that the user should wait and try again.

## Lead providers and usage

Provider access, pricing, and quotas belong to the provider and can change. Check the terms for the account whose API key you use.

| Provider | What to know |
| --- | --- |
| **GitHub** | Uses the official public API and can be used without a paid key. GitHub rate limits apply. Without a token, this app retrieves details for up to 12 profiles per search; with a token, up to 25. Public profiles may not include a work email. |
| **Prospeo** | Requires an API key and uses credits: one credit per non-empty search page, up to 25 results. Email or phone details may require separate reveal/enrichment. Any free trial credits depend on the Prospeo account. |
| **Apollo and Hunter** | Optional integrations; do not assume they are free. Provider access, signup requirements (which may include a work email), and free credits vary by account and plan. Add your own key in **Settings** to use them. |
| **CSV** | Import a prospect list you already have. |

Users can store their own provider keys in **Settings → Optional Provider API Keys**. Keys are encrypted at rest with Fernet and scoped to the user's account. The operator must keep the same `FERNET_KEY` across deployments; changing it makes previously stored keys unreadable.

## Data, authentication, and privacy controls

- Neon Managed Better Auth handles sign-up, email verification, sign-in, and sessions. The app does not store users' passwords.
- Neon PostgreSQL stores the app's user-linked leads, notes, searches, provider-key records, and suppression entries.
- The API checks the signed-in identity and scopes user data to that account.
- Suppression entries are account-specific and are checked during searches and CSV imports. They provide an opt-out workflow; they do not certify that an organization or campaign is legally compliant.
- Removing a suppression entry allows a future search to find that person again. A suppression entry does not delete a lead that is already saved; delete that lead separately if needed.
- Local and hosted secrets belong in environment settings, never in Git. Keep `.env`, `.env.local`, and provider keys private.

## Screenshots
<img width="1365" height="597" alt="image" src="https://github.com/user-attachments/assets/be7fe129-6949-49fc-94a7-db542d207656" />
<img width="1358" height="595" alt="image" src="https://github.com/user-attachments/assets/5797185f-5ef3-4f55-9e45-c375027bc512" />
<img width="1365" height="592" alt="image" src="https://github.com/user-attachments/assets/6b62986d-383d-4224-b6a4-e87b760ec34b" />
<img width="1357" height="597" alt="image" src="https://github.com/user-attachments/assets/ee155af1-2e7d-4f1b-940e-36b436cd28e1" />


## Run locally

### 1. Configure environment

Use the repo-root `.env.local` for backend settings such as `DATABASE_URL`, `NEON_AUTH_BASE_URL`, `NEON_AUTH_JWKS_URL`, and your selected AI provider. The frontend needs its own `frontend/.env.local`:

```env
VITE_API_BASE_URL=http://localhost:8000
VITE_NEON_AUTH_URL=<copy the matching NEON_AUTH_BASE_URL>
```

For AI without an external API key, set `LLM_PROVIDER=local_rules`. For Groq, set `LLM_PROVIDER=groq` and configure `GROQ_API_KEY`.

Generate unique secrets for deployments and keep the Fernet key stable. Run the Fernet command after installing the backend dependencies so `cryptography` is available:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

### 2. Start the backend

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
uvicorn app.main:app --reload --port 8000
```

If using PostgreSQL/Neon, run `alembic upgrade head` before starting the backend and whenever the schema changes. With SQLite, the app creates its development tables at startup.

### 3. Start the frontend

In a second terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Open the local URL printed by Vite. The API health endpoint is `/health`, and interactive API documentation is available at `/docs` on the backend.

## Deploy on Render

The app is deployed as separate Render services rather than as a single Compose service.

### Backend API

- Create a **Web Service** connected to this repository and the deployment branch.
- Choose **Docker** and set **Root Directory** to `backend`.
- Set `PORT=8000` to match the backend container.
- Configure the backend variables listed in [Environment variables](#environment-variables).
- Set `TASK_RUNNER=fastapi` for the current free-tier setup.
- Run `alembic upgrade head` before deploying schema changes.

### Frontend

- Create a **Static Site** with root directory `frontend`.
- Build command: `npm ci && npm run build`
- Publish directory: `dist`
- Set `VITE_API_BASE_URL` to the public HTTPS URL of the backend.
- Set `VITE_NEON_AUTH_URL` to the Auth URL for the same Neon branch used by the backend.
- Add a rewrite rule: source `/*`, destination `/index.html`, action **Rewrite**. This lets client-side routes load on refresh.

Vite values are embedded at build time. Redeploy the frontend after changing either `VITE_` variable.

After the frontend has a public URL:

1. Set backend `CORS_ORIGINS` to the exact frontend origin (for example, `https://your-app.onrender.com`, without a trailing slash).
2. Add that same frontend origin to **Neon Auth → Configuration → Domains** on the branch used by the app.
3. Redeploy the backend after changing its environment variables.

### Background jobs on Render

On the current free setup, `TASK_RUNNER=fastapi` runs search jobs inside the API process. A separate worker is not required, and Redis is not used by job processing in this mode. Free services can sleep or restart, so long-running work is less reliable.

For queued jobs on a deployment with a paid worker, provision Redis, set `TASK_RUNNER=celery` and `REDIS_URL` on the API and worker, then create a **Background Worker** using the backend Dockerfile and this command:

```text
celery -A app.worker.celery_app worker --loglevel=info --concurrency=2
```

## Docker Compose

Compose runs the frontend container, API, Celery worker, and private Redis. Neon PostgreSQL and Neon Auth remain external.

1. Copy `.env.example` to `.env` and fill in the values. Generate unique `SECRET_KEY` and `FERNET_KEY` values as shown above.
2. Apply migrations:

   ```powershell
   docker compose run --rm backend alembic upgrade head
   ```

3. Build and start:

   ```powershell
   docker compose up --build -d
   ```

4. Open the frontend at `http://localhost:8080`; the API is at `http://localhost:8000`.

The Compose configuration uses Celery + Redis. Do not expose Redis publicly. Never commit the populated `.env` file.

## Environment variables

Configure secrets in your hosting provider's secret manager. Do not add secret values to the frontend.

### Backend

| Variable | Purpose |
| --- | --- |
| `DATABASE_URL` | Neon PostgreSQL connection string; use the pooled application URL. |
| `NEON_AUTH_BASE_URL` | Managed Auth URL for the selected Neon branch. |
| `NEON_AUTH_JWKS_URL` | Neon Auth JWKS endpoint used by the API to validate tokens. |
| `SECRET_KEY` | Strong, unique application signing secret. |
| `FERNET_KEY` | Fernet key used to encrypt stored provider credentials; keep stable. |
| `CORS_ORIGINS` | Exact public frontend origin(s), comma-separated if needed. |
| `APP_ENV` / `DEBUG` | Use `APP_ENV=production` and `DEBUG=false` when hosted. |
| `LEGACY_AUTH_ENABLED` | Keep `false` for the Neon Auth deployment. |
| `LLM_PROVIDER` | For example, `groq`, `anthropic`, `ollama`, or `local_rules`. |
| `GROQ_API_KEY` | Required when `LLM_PROVIDER=groq`. |
| `TASK_RUNNER` | `fastapi` for the current Render free setup; `celery` when using a worker. |
| `REDIS_URL` | Required for Celery + Redis; not used for jobs in FastAPI mode. |

Optional shared provider keys include `GITHUB_TOKEN`, `PROSPEO_API_KEY`, `HUNTER_API_KEY`, `PDL_API_KEY`, and other configured provider credentials. Users can instead add their own keys in Settings.

### Frontend build

| Variable | Purpose |
| --- | --- |
| `VITE_API_BASE_URL` | Public HTTPS URL of the FastAPI backend. |
| `VITE_NEON_AUTH_URL` | Neon Auth URL for the same branch as the backend. |

Only public URLs belong in `VITE_` variables; Vite embeds them in browser-visible assets.

## Tests

Backend:

```powershell
cd backend
pytest -v
```

Frontend:

```powershell
cd frontend
npm test
npm run build
```

## Repository layout

```text
backend/
  app/
    agent/       Search, scoring, enrichment, and persistence pipeline
    ai/          LLM clients and local-rule mode
    api/         FastAPI routes
    providers/   Lead-source integrations
  alembic/       Database migrations
  tests/         Backend tests
frontend/
  src/
    api/         Backend API client
    components/  Shared UI components
    context/     Authentication and app state
    pages/       Dashboard, leads, history, settings, and auth screens
docker-compose.yml
README.md
```

# 📄 License

This project is licensed under the MIT License — see the LICENSE file for details.

# ⭐ Support

If you found this project helpful, please consider giving it a star on GitHub! It helps others discover the project and motivates further development.

