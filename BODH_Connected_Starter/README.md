# BODH Connected Backend Starter

This folder adds a FastAPI backend for the existing GitHub Pages frontend.

## Included API endpoints
- `GET /health` — reports whether Groq and Hindsight environment keys are configured.
- `POST /api/chat` — calls Groq using backend-held credentials.
- `POST /api/incidents` and `GET /api/incidents` — stores incident records in SQLite.
- `POST /api/memory/retain` — stores an experience in Hindsight.
- `POST /api/memory/recall` — retrieves related Hindsight memories.
- `POST /api/monitor/check` — server-side read-only HTTP check.
- `GET /metrics` — Prometheus metrics.
- `GET /api/policy` — declares action allowlist; no host commands are executed.

## Deploy
1. Keep your existing `index.html` in the repository root.
2. Add this `backend` folder to the same GitHub repository.
3. In Render, create a new **Web Service** from that repository.
4. Set **Root Directory** to `backend`.
5. Build command: `pip install -r requirements.txt`
6. Start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`
7. Add `GROQ_API_KEY` and `HINDSIGHT_API_KEY` as private environment variables in Render.
8. Set `ALLOWED_ORIGINS` to `https://priyalchawda.github.io`.
9. Deploy, then open `https://YOUR-SERVICE.onrender.com/health`.

## Security and scope
- Never commit `.env` or real API keys.
- The Groq key and Hindsight key stay on the backend.
- The monitor is read-only and should only be used for sites you are authorized to monitor.
- The policy endpoint is informational only. No Docker/container action executor is included or enabled.
- SQLite on an ephemeral free host may not persist across redeploys/restarts. Use a persistent disk or managed PostgreSQL for durable incident records.
- Hindsight memory is separate from the SQLite incident list.
- GitHub Pages remains a static frontend. It cannot host this Python API.

## Current integration status
This is a deployable backend starter. It does not connect automatically until you deploy it and enter valid credentials. The current frontend also needs its API base URL wiring to call these endpoints; this package deliberately does not claim that wiring or live deployment has already happened.
