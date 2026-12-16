# ResumeDxAI

> **Your Resume. Your Vision. AI-Powered.**

AI-first conversational resume builder built with **Next.js (App Router, TypeScript, Tailwind CSS, Zustand)**, **FastAPI (Python 3.12, Astral uv, SQLAlchemy Async, Alembic)**, **PostgreSQL (JSONB)**, **Playwright PDF generation**, and **Razorpay ₹29/month (3-day free trial)** billing.

---

## Architecture Overview

- `frontend/`: Next.js App Router application deployed to **Vercel**
- `backend/`: FastAPI application managed with **Astral uv** deployed to **Render**
- Database: Managed **PostgreSQL** (Render PostgreSQL or Neon)
- No Docker, no Kubernetes, no separate Node.js backend, no local production file persistence.

## Local Development

### 1. Backend

```bash
cd backend
cp .env.example .env
# Update DATABASE_URL and SECRET_KEY in backend/.env
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

Run backend tests:

```bash
cd backend
uv run pytest -v
```

### 2. Frontend

```bash
cd frontend
cp .env.example .env.local
npm install
npm run dev
```

Run frontend checks & tests:

```bash
cd frontend
npm run typecheck
npm run test
npm run build
```

## Production Deployment

### Backend on Render
- Root Directory: `backend`
- Build Command: `uv sync --frozen && uv run playwright install chromium`
- Start Command: `uv run alembic upgrade head && uv run uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Health Check Path: `/health` (plus `/ready` for PostgreSQL connectivity)

### Frontend on Vercel
- Root Directory: `frontend`
- Build Command: `npm run build`
- Environment Variables:
  - `NEXT_PUBLIC_API_URL=https://<your-render-service>.onrender.com/api/v1`
  - `NEXT_PUBLIC_APP_URL=https://<your-vercel-app>.vercel.app`
