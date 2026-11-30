# REALITYCHECK

> **Don't Just Believe. Investigate.**

[![RealityCheck CI](https://github.com/wani-amaan/RealityCheck/actions/workflows/tests.yml/badge.svg)](https://github.com/wani-amaan/RealityCheck/actions/workflows/tests.yml)

**Live Demo:** [https://reality-check-kappa.vercel.app](https://reality-check-kappa.vercel.app) | **API Health:** [https://realitycheck-api-nmdf.onrender.com/api/health](https://realitycheck-api-nmdf.onrender.com/api/health)

RealityCheck is an AI-assisted factual claim investigation platform built with **React**, **Vite**, **FastAPI**, and **SQLite**. Instead of returning an unsourced chat paragraph, it retrieves live external sources, deduplicates URLs, evaluates retrieved snippets against the claim, separates **Supporting**, **Contradicting**, **Contextual**, and **Insufficient** evidence, enforces strict citation URL verification, and documents explicit scope limitations.

---

## Table of Contents

1. [Overview & Problem Statement](#1-overview--problem-statement)
2. [What RealityCheck Does & Main Features](#2-what-realitycheck-does--main-features)
3. [Technology Stack](#3-technology-stack)
4. [Architecture Overview](#4-architecture-overview)
5. [Application Workflow](#5-application-workflow)
6. [Project Directory Structure](#6-project-directory-structure)
7. [Database Design](#7-database-design)
8. [API Endpoint Documentation](#8-api-endpoint-documentation)
9. [Prerequisites & Local Setup](#9-prerequisites--local-setup)
10. [Environment Variable Configuration](#10-environment-variable-configuration)
11. [Search & AI Configuration (with 3-Tier Fallback)](#11-search--ai-configuration-with-3-tier-fallback)
12. [Testing & Verification](#12-testing--verification)
13. [Deployment Guide (Vercel + Render)](#13-deployment-guide-vercel--render)
14. [Security & Evidence Integrity Notes](#14-security--evidence-integrity-notes)
15. [Known Limitations & Future Improvements](#15-known-limitations--future-improvements)
16. [Contributing & License](#16-contributing--license)

---

## 1. Overview & Problem Statement

Standard conversational assistants frequently blend verified facts with unverified assumptions, hide source origins, or invent plausible-looking links. When researching factual claims—whether a headline, policy statement, or research finding—readers need to inspect **which external sources actually say what**, where sources conflict, and **what the retrieved snippets cannot establish**.

RealityCheck solves this by enforcing a **search-first, citation-verified investigation pipeline**:
* Web retrieval happens **before** synthesis.
* Only retrieved HTTP(S) public sources may appear in the final report.
* Every cited URL returned by the LLM is verified against the search results before persistence.

---

## 2. What RealityCheck Does & Main Features

* **Editorial Investigation Workspace**: A calm, publication-inspired research interface featuring Newsreader, Manrope, and IBM Plex Mono typography.
* **Claim Submission (10 – 5,000 characters)**: Submit short factual questions or multi-paragraph claims with optional topic categorization.
* **Live Search Preview**: Preview deduplicated external search results (`POST /api/search`) before running a full dossier.
* **3-Tier Resilient Retrieval**:
  1. **Primary**: Tavily or Brave Search (`SEARCH_API_KEY`)
  2. **Secondary Fallback**: Gemini Search Grounding (`GEMINI_API_KEY`) when primary search is unconfigured, fails, or hits rate/quota limits
  3. **Open Fallback**: Public Wikipedia API (`en.wikipedia.org`, requires zero API keys or tokens)
* **Token-Exhaustion Safeguard**: If all configured AI keys hit quota/rate limits or provider outages, RealityCheck compiles a transparent **source-grounded fallback dossier** using retrieved web/Wikipedia extracts marked neutrally with explicit limitations.
* **Structured Evidence Dossiers**: Groups evidence into **Supporting**, **Contradicting**, **Contextual**, and **Insufficient** sections alongside an overall evidence assessment and limitations list.
* **Private User Archives**: Account registration/login, personal investigation desk (`/dashboard`), searchable & filterable archive (`/history`), report detail view (`/investigations/:id`), and cascading report deletion.

---

## 3. Technology Stack

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Frontend** | React 19, Vite 8, JavaScript | Single-page application & build tooling |
| **Routing & HTTP** | React Router DOM v7, Axios | Client-side routing, API client, request cancellation |
| **Styling & Motion** | Tailwind CSS v4, Lucide React, Motion (`motion/react`) | Editorial design tokens, icons, restrained UI transitions |
| **Backend** | Python 3.11+, FastAPI, Uvicorn | REST API, dependency injection, OpenAPI docs |
| **Database & ORM** | SQLite, SQLAlchemy 2.x | Relational persistence with foreign-key cascading deletes |
| **Validation & Auth** | Pydantic v2, PyJWT (`HS256`), `bcrypt` | Request/response schemas, password hashing, bearer JWTs |
| **External APIs** | Tavily / Brave Search, Gemini API, Wikipedia Action API (`httpx`) | Live source retrieval, grounding fallback, LLM evidence analysis |
| **Deployment** | Vercel (Frontend), Render (Backend), GitHub Actions (CI) | Production hosting and automated build/test checks |

---

## 4. Architecture Overview

```mermaid
flowchart LR
    U["Browser (React + Vite SPA)"] -->|HTTPS / Bearer JWT| API["FastAPI Backend"]
    API -->|SQLAlchemy ORM| DB[("SQLite Database\nusers · investigations · evidence")]

    subgraph Retrieval["3-Tier Web Search Retrieval"]
        S1["1. Tavily / Brave API"]
        S2["2. Gemini Search Grounding"]
        S3["3. Wikipedia Public API"]
        S1 -->|On error / 429| S2
        S2 -->|On error / 429| S3
    end

    API -->|Step 1: Search & Deduplicate| Retrieval
    API -->|Step 2: Structured Analysis| AI["Gemini / OpenAI-Compatible LLM"]
    AI -->|Quota Exhausted Fallback| FB["Source-Grounded Extractive Synthesis"]
    API -->|Step 3: Canonical URL Citation Check| DB
```

---

## 5. Application Workflow

1. **Authenticate**: User registers or signs in (`POST /api/auth/register` or `POST /api/auth/login`). The backend returns a signed JWT kept in React memory (`AuthContext`).
2. **Submit Claim**: User submits a claim (`10–5,000` chars) via `/investigate`.
3. **Retrieve & Deduplicate Sources**: Backend queries Tavily/Brave (falling back to Gemini Search Grounding and then public Wikipedia if needed), strips tracking query parameters (`utm_*`, `fbclid`, `gclid`), rejects local/private/non-HTTP(S) links, and deduplicates canonical URLs.
4. **Analyze Evidence**: Retrieved snippets + source metadata are sent to the configured LLM (`GEMINI_API_KEY` or `AI_API_KEY`). If all AI keys hit quota/outage, extractive fallback synthesis compiles retrieved sources neutrally.
5. **Verify Citations & Persist**: Every `source_url` in the LLM JSON output is checked against the retrieved URLs via `validate_ai_response_and_citations()`. Unverified citations or malformed JSON abort without saving partial database rows. Valid reports are committed atomically to SQLite.
6. **Inspect & Manage**: User inspects the dossier at `/investigations/:id`, searches/filters past reports at `/history`, or deletes a report (which cascades to its `evidence` rows).

---

## 6. Project Directory Structure

```text
realitycheck/
├── .github/
│   └── workflows/
│       └── tests.yml             # GitHub Actions CI (pytest + vite build)
├── .gitignore                    # Excludes .env, .venv, node_modules, dist, *.db
├── LICENSE                       # Apache-2.0 License
├── README.md
├── SECURITY.md                   # Security & data-handling policy
├── render.yaml                   # Render Web Service blueprint (rootDir: backend)
├── backend/
│   ├── .env.example              # Backend environment template (placeholders only)
│   ├── requirements.txt          # Python dependencies
│   ├── app/
│   │   ├── main.py               # FastAPI app, CORS, lifespan DB init, routers
│   │   ├── core/
│   │   │   ├── config.py         # Pydantic BaseSettings (.env loading)
│   │   │   ├── deps.py           # Bearer JWT get_current_user dependency
│   │   │   ├── rate_limit.py     # Sliding-window rate limiter
│   │   │   └── security.py       # bcrypt hashing & PyJWT encode/decode
│   │   ├── db/
│   │   │   └── database.py       # SQLAlchemy engine, PRAGMA foreign_keys=ON, session
│   │   ├── models/
│   │   │   ├── user.py           # User ORM model
│   │   │   ├── investigation.py  # Investigation ORM model
│   │   │   └── evidence.py       # Evidence ORM model
│   │   ├── routers/
│   │   │   ├── health.py         # GET /api/health
│   │   │   ├── auth.py           # /api/auth/register, /login, /me
│   │   │   ├── search.py         # POST /api/search
│   │   │   └── investigations.py # /api/dashboard & /api/investigations CRUD
│   │   ├── schemas/
│   │   │   ├── auth.py           # Auth request/response schemas
│   │   │   ├── search.py         # Search schemas
│   │   │   ├── ai.py             # Strict AI JSON & enum validation schemas
│   │   │   └── investigation.py  # Dashboard, list, detail & create schemas
│   │   └── services/
│   │       ├── search_service.py        # 3-tier search, URL safety & deduplication
│   │       ├── ai_service.py            # LLM client, citation check & fallback synthesis
│   │       └── investigation_service.py # End-to-end orchestration
│   └── tests/
│       ├── conftest.py           # Shared isolated SQLite & TestClient fixtures
│       ├── test_health.py
│       ├── test_auth.py
│       ├── test_search_service.py
│       ├── test_ai_and_investigation_service.py
│       └── test_investigations.py
└── frontend/
    ├── .env.example              # Frontend environment template
    ├── index.html
    ├── package.json
    ├── package-lock.json
    ├── public/
    │   └── favicon.svg
    ├── vercel.json               # SPA history fallback rewrite for Vercel
    ├── vite.config.js            # Dev proxy (/api -> 127.0.0.1:8000)
    └── src/
        ├── App.jsx               # Routes + MotionConfig
        ├── main.jsx
        ├── index.css             # Tailwind v4 theme tokens & editorial styling
        ├── context/
        │   └── AuthContext.jsx   # In-memory JWT auth & 401 handler registration
        ├── services/
        │   └── api.js            # Axios client, abort support & error extraction
        ├── utils/
        │   └── formatters.js     # Shared date formatting & HTTP(S) URL validation
        ├── components/           # AppShell, Sidebar, Navbar, EvidenceCard, etc.
        └── pages/                # Landing, Login, Register, Dashboard, Investigate, History, Detail
```

---

## 7. Database Design

SQLite is configured with `PRAGMA foreign_keys=ON` on every connection and three relational tables:

1. **`users`**
   * `id` (PK), `name`, `email` (unique, indexed), `password_hash` (`bcrypt`), `created_at`
   * One-to-many relationship with `investigations` (`cascade="all, delete-orphan"`).
2. **`investigations`**
   * `id` (PK), `user_id` (FK -> `users.id`, `ON DELETE CASCADE`, indexed), `original_claim`, `category`, `summary`, `assessment`, `limitations` (JSON array), `status`, `created_at`
   * One-to-many relationship with `evidence` (`cascade="all, delete-orphan"`).
3. **`evidence`**
   * `id` (PK), `investigation_id` (FK -> `investigations.id`, `ON DELETE CASCADE`, indexed), `title`, `publisher`, `url`, `published_at`, `extracted_text`, `classification` (`supports | contradicts | contextual | insufficient`), `explanation`, `created_at`

---

## 8. API Endpoint Documentation

| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/health` | No | Verifies API and SQLite database connectivity (`200 OK`) |
| `POST` | `/api/auth/register` | No | Registers a new user (`201`), rejects duplicate email (`409`) |
| `POST` | `/api/auth/login` | No | Authenticates email/password and returns JWT (`200` / `401`) |
| `GET` | `/api/auth/me` | Bearer | Returns the authenticated user's profile (`200` / `401`) |
| `DELETE` | `/api/auth/me` | Bearer | Permanently deletes user account and cascades all reports (`204`) |
| `GET` | `/api/dashboard` | Bearer | Returns user name, `total_investigations`, `completed_investigations`, recent reports, and recent assessment labels |
| `POST` | `/api/search` | Bearer | Previews deduplicated search sources for a query (`200` / `400` / `422` / `424`) |
| `POST` | `/api/investigations` | Bearer | Runs search, AI analysis, citation verification, and persists dossier (`201`) |
| `GET` | `/api/investigations` | Bearer | Lists paginated user-owned reports with optional `q` and `assessment` filters |
| `GET` | `/api/investigations/{id}` | Bearer | Returns full dossier + evidence items (enforces `user_id == current_user.id`) |
| `DELETE` | `/api/investigations/{id}` | Bearer | Deletes a user-owned investigation and cascades to its evidence rows (`204`) |

---

## 9. Prerequisites & Local Setup

### Prerequisites
* **Python 3.11+**
* **Node.js 20+** and **npm**
* **Git**
* API Keys:
  * **Search API key (Primary):** [Tavily](https://tavily.com) or [Brave Search](https://brave.com/search/api/)
  * **Gemini API key (AI + Search Grounding Fallback):** [Google Gemini API](https://aistudio.google.com/apikey) *(or an OpenAI-compatible `AI_API_KEY`)*

### Clone the Repository

```bash
git clone https://github.com/wani-amaan/RealityCheck.git
cd RealityCheck
```

### Step 1: Backend Setup (`backend/`)

```bash
cd backend
python -m venv .venv
```

Activate the virtual environment:
* **Windows (PowerShell):** `.venv\Scripts\Activate.ps1`
* **Windows (CMD):** `.venv\Scripts\activate.bat`
* **macOS / Linux:** `source .venv/bin/activate`

Install Python dependencies and create your private `.env` file:

```bash
pip install -r requirements.txt
cp .env.example .env            # macOS / Linux (Windows: copy .env.example .env)
python -c "import secrets; print(secrets.token_urlsafe(32))"  # Paste output into SECRET_KEY
# Open backend/.env and add your SECRET_KEY, SEARCH_API_KEY, and GEMINI_API_KEY
```

Start FastAPI locally:

```bash
uvicorn app.main:app --reload --port 8000
```

Verify `http://localhost:8000/api/health` returns `{"status":"ok","service":"RealityCheck API","database":"connected"}`.

### Step 2: Frontend Setup (`frontend/`)

Open a **second terminal**:

```bash
cd frontend
npm install
cp .env.example .env            # macOS / Linux (Windows: copy .env.example .env)
npm run dev
```

Open **`http://localhost:5173`** in your browser.

---

## 10. Environment Variable Configuration

### Backend (`backend/.env` — never commit to Git)

```env
DATABASE_URL=sqlite:///./realitycheck.db
SECRET_KEY=replace_with_a_long_random_secret_string
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
SEARCH_PROVIDER=tavily
SEARCH_API_KEY=your_search_api_key
GEMINI_API_KEY=your_gemini_api_key
# Optional alternative if using an OpenAI-compatible provider instead of Gemini:
# AI_API_KEY=your_ai_api_key
# AI_MODEL=gpt-4o-mini
# AI_BASE_URL=https://api.openai.com/v1
FRONTEND_URL=http://localhost:5173
```

### Frontend (`frontend/.env` — never commit to Git)

```env
VITE_API_BASE_URL=http://localhost:8000
```

*(When running `vite dev` locally without setting `VITE_API_BASE_URL`, `frontend/vite.config.js` also proxies `/api` to `http://127.0.0.1:8000`.)*

---

## 11. Search & AI Configuration (with 3-Tier Fallback)

* **Search Order (`backend/app/services/search_service.py`)**:
  1. **Primary (`SEARCH_API_KEY`)**: Queries Tavily (`POST https://api.tavily.com/search`) or Brave Search (`GET https://api.search.brave.com/res/v1/web/search`). Set `SEARCH_PROVIDER=brave` if using a Brave key.
  2. **Gemini Search Grounding Fallback (`GEMINI_API_KEY`)**: If `SEARCH_API_KEY` is missing or returns an error / `429` quota limit, RealityCheck queries Gemini with `googleSearch` enabled and parses `groundingMetadata.groundingChunks`.
  3. **Wikipedia Public Fallback**: If both paid/keyed providers fail or exhaust quota, RealityCheck queries `https://en.wikipedia.org/w/api.php` (no API key or LLM tokens required) and returns canonical Wikipedia article URLs and lead extracts.
* **AI Analysis & Token-Exhaustion Fallback (`backend/app/services/ai_service.py`)**:
  * Uses `GEMINI_API_KEY` (or `AI_API_KEY` + `AI_MODEL` + `AI_BASE_URL` for OpenAI-compatible providers).
  * If both `AI_API_KEY` and `GEMINI_API_KEY` are configured and the primary key hits `429` / outage, it fails over to the secondary key.
  * If all AI keys hit quota/token exhaustion or unavailability, `build_extractive_fallback_analysis()` generates a report strictly from retrieved snippets labeled `Insufficient evidence` with neutral `contextual` / `insufficient` classifications and an explicit fallback limitation notice.

---

## 12. Testing & Verification

### Backend Tests (`pytest`)
From the project root (with the backend virtual environment active):

```bash
python -m compileall -q backend/app backend/tests
pytest backend/tests -v
```

*(Automated tests verify health, auth/JWT expiration, IDOR ownership isolation, cascading deletes, 5,000-char claims, URL safety/deduplication, citation rejection on fabricated URLs, and 3-tier search/AI fallbacks using `httpx.MockTransport` and monkeypatches so they run deterministically offline.)*

### Frontend Build & Security Audit

```bash
cd frontend
npm audit
npm run build
```

---

## 13. Deployment Guide (Vercel + Render)

### Step A: Deploy Backend to Render
A root `render.yaml` blueprint is included. In the Render dashboard:
1. Create a **New Web Service** connected to your GitHub repository.
2. Set **Root Directory** to `backend`.
3. **Environment / Runtime**: `Python 3`
4. **Build Command**: `pip install -r requirements.txt`
5. **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
6. **Health Check Path**: `/api/health`
7. Add these **Environment Variables** in Render:
   * `SECRET_KEY` — Generate a strong random secret
   * `ALGORITHM` — `HS256`
   * `ACCESS_TOKEN_EXPIRE_MINUTES` — `30`
   * `DATABASE_URL` — `sqlite:///./realitycheck.db` *(see persistence note below)*
   * `SEARCH_PROVIDER` — `tavily` (or `brave`)
   * `SEARCH_API_KEY` — Your Tavily or Brave API key
   * `GEMINI_API_KEY` — Your Gemini API key
   * `FRONTEND_URL` — Your Vercel URL after Step B (e.g., `https://your-app.vercel.app`, comma-separated if multiple)

> **SQLite Persistence Warning on Render:** Render's free tier uses an **ephemeral filesystem**. Any accounts and investigation reports written to local `sqlite:///./realitycheck.db` will be lost when the service sleeps, restarts, or redeploys. For persistent production data on Render, attach a **Render Persistent Disk** mounted at `/var/data` and set `DATABASE_URL=sqlite:////var/data/realitycheck.db`, or migrate `DATABASE_URL` to a managed PostgreSQL database (adding `psycopg2-binary` to `backend/requirements.txt`).

### Step B: Deploy Frontend to Vercel
1. Import your GitHub repository in Vercel.
2. Set **Root Directory** to `frontend`.
3. **Framework Preset**: `Vite`
4. **Build Command**: `npm run build`
5. **Output Directory**: `dist`
6. Add **Environment Variable**:
   * `VITE_API_BASE_URL` = your live Render backend URL (for example, `https://realitycheck-api.onrender.com`, without a trailing slash)
7. `frontend/vercel.json` is configured so refreshing nested client routes (`/dashboard`, `/investigate`, `/history`, `/investigations/:id`) rewrites cleanly to `/index.html`.
8. After Vercel finishes deploying, copy your Vercel URL and set it as `FRONTEND_URL` on Render so CORS accepts requests from your production domain.

---

## 14. Security & Evidence Integrity Notes

* **Secret Isolation**: `SEARCH_API_KEY`, `GEMINI_API_KEY`, `AI_API_KEY`, and `SECRET_KEY` live strictly on the backend and are never exposed in frontend code or `VITE_*` variables.
* **Password & Session Security**: Passwords are salted and hashed with `bcrypt`. JWTs (`HS256`) are kept in React memory (`AuthContext`) rather than `localStorage` or `sessionStorage`, and Axios intercepts `401` responses on protected requests to clear expired sessions.
* **Authorization / IDOR Protection**: All `/api/dashboard` and `/api/investigations*` queries filter or assert `Investigation.user_id == current_user.id`.
* **CORS Policy**: Explicit allowed origins (`FRONTEND_URL` + localhost dev origins), explicit HTTP methods, and explicit headers (`Authorization`, `Content-Type`, `Accept`).
* **URL Validation & XSS Prevention**: Backend rejects non-HTTP(S) schemes and private/loopback/link-local hosts; React renders all text safely without raw HTML injection and validates external links before rendering anchors (`rel="noopener noreferrer"`).
* **No Fabricated Citations**: `validate_ai_response_and_citations()` rejects any response citing an unverified URL or invalid assessment enum before writing to the database.
* **Rate Limiting**: In-memory sliding-window throttling (`429 Too Many Requests` + `Retry-After`) protects `/api/auth/register`, `/api/auth/login`, `/api/search`, and `/api/investigations`.
* **Indirect Prompt-Injection Guard**: Retrieved snippets and metadata are wrapped inside `<untrusted_source>` delimiters with escaped closing tags and explicit system-prompt instructions to ignore embedded commands.

---

## 15. Known Limitations & Future Improvements

### Known Limitations
* **In-Memory Auth Session**: Because JWTs are stored only in JS/React memory (to prevent token theft from Web Storage), refreshing the browser page clears the active session and requires signing in again.
* **Snippet-Level Analysis**: Evidence evaluation is based on retrieved search snippets and Wikipedia extracts rather than scraping full-text academic PDFs or paywalled studies.
* **Free-Tier Render Storage**: Ephemeral SQLite storage resets across container restarts unless backed by a Render Persistent Disk or PostgreSQL.
* **Per-Process Rate Limiting**: The sliding-window rate limiter stores counters in process memory (suitable for single-worker Render Free; multi-worker deployments would share state via Redis).

### Future Improvements
* `HttpOnly; Secure` refresh token cookies for persistent login across page refreshes.
* Managed PostgreSQL + Alembic migrations for production multi-instance scaling.
* Exportable Markdown / PDF dossier downloads and side-by-side investigation comparison.
* Background job queue (e.g., Celery / ARQ) with streaming progress for deeper multi-query source retrieval.

---

## 16. Contributing & License

1. Fork the repository and create a feature branch (`git checkout -b feature/your-change`).
2. Ensure backend tests (`pytest backend/tests -v`) and the frontend production build (`npm run build` in `frontend/`) pass without errors.
3. Never commit `.env` files, API keys, or local `.db` files.

Licensed under the **Apache License 2.0** — see [LICENSE](./LICENSE) for full terms.

**Author:** Amaan Qayum Wani ([GitHub](https://github.com/wani-amaan))
