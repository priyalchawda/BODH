import os, time, sqlite3, asyncio
from datetime import datetime, timezone
from typing import Optional
import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, HttpUrl
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from fastapi.responses import Response

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.getenv("BODH_DB_PATH", os.path.join(APP_DIR, "bodh.db"))
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
HINDSIGHT_API_KEY = os.getenv("HINDSIGHT_API_KEY")
HINDSIGHT_BASE_URL = os.getenv("HINDSIGHT_BASE_URL", "https://api.hindsight.ai")
HINDSIGHT_BANK_ID = os.getenv("HINDSIGHT_BANK_ID", "bodh-university-reliability")
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "*").split(",")

app = FastAPI(title="BODH Reliability API", version="1.0.0",
              description="Backend for BODH university result reliability system")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
)

REQUESTS = Counter("bodh_api_requests_total", "BODH API requests", ["endpoint"])
MONITOR_LATENCY = Histogram("bodh_monitor_latency_seconds", "External website check duration")

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS incidents (
            id TEXT PRIMARY KEY, created_at TEXT NOT NULL, source TEXT NOT NULL,
            incident_type TEXT NOT NULL, severity TEXT NOT NULL,
            summary TEXT NOT NULL, evidence TEXT NOT NULL, status TEXT NOT NULL,
            action TEXT, outcome TEXT
        )""")

@app.on_event("startup")
def startup():
    init_db()

class ChatRequest(BaseModel):
    message: str
    context: Optional[dict] = None

class IncidentRequest(BaseModel):
    id: str
    source: str = "lab"
    incident_type: str
    severity: str = "HIGH"
    summary: str
    evidence: list[str] = []
    status: str = "OPEN"
    action: Optional[str] = None
    outcome: Optional[str] = None

class MemoryRequest(BaseModel):
    content: str
    context: str = "BODH verified incident experience"

class RecallRequest(BaseModel):
    query: str
    max_results: int = 5

class MonitorRequest(BaseModel):
    url: HttpUrl

@app.get("/")
def root():
    return {"name": "BODH", "service": "University Result Reliability API", "status": "online"}

@app.get("/health")
def health():
    return {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "integrations": {
            "groq": bool(GROQ_API_KEY),
            "hindsight": bool(HINDSIGHT_API_KEY)
        }
    }

@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

@app.post("/api/chat")
async def chat(req: ChatRequest):
    REQUESTS.labels("chat").inc()
    if not GROQ_API_KEY:
        raise HTTPException(503, "Groq is not configured. Add GROQ_API_KEY to backend environment variables.")
    try:
        from groq import Groq
        client = Groq(api_key=GROQ_API_KEY)
        system = (
            "You are BODH, a university result portal reliability incident assistant. "
            "Use only supplied evidence and context. Distinguish observed facts from hypotheses. "
            "Never claim to have executed an action. Real Mode is read-only. "
            "Never recommend changing student marks, credentials, or official academic records. "
            "For lab recovery, only discuss these bounded actions: refresh_cache, increase_workers, restart_demo_api. "
            "Explain uncertainty and ask for logs when evidence is insufficient."
        )
        context = req.context or {}
        completion = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": "Current BODH context:\n" + str(context) + "\n\nUser question:\n" + req.message}
            ],
            temperature=0.2,
            max_tokens=900
        )
        return {"reply": completion.choices[0].message.content, "model": GROQ_MODEL}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(502, f"Groq request failed: {type(exc).__name__}")

@app.post("/api/incidents")
def save_incident(req: IncidentRequest):
    REQUESTS.labels("incidents_save").inc()
    created = datetime.now(timezone.utc).isoformat()
    evidence = "\n".join(req.evidence)
    with db() as con:
        con.execute("""INSERT OR REPLACE INTO incidents
        (id, created_at, source, incident_type, severity, summary, evidence, status, action, outcome)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (req.id, created, req.source, req.incident_type, req.severity, req.summary,
         evidence, req.status, req.action, req.outcome))
    return {"saved": True, "id": req.id, "created_at": created}

@app.get("/api/incidents")
def list_incidents(limit: int = 50):
    REQUESTS.labels("incidents_list").inc()
    limit = max(1, min(limit, 200))
    with db() as con:
        rows = con.execute("SELECT * FROM incidents ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
    return {"incidents": [dict(r) for r in rows]}

def hindsight_client():
    if not HINDSIGHT_API_KEY:
        raise HTTPException(503, "Hindsight is not configured. Add HINDSIGHT_API_KEY to backend environment variables.")
    from hindsight_client import Hindsight
    return Hindsight(base_url=HINDSIGHT_BASE_URL, api_key=HINDSIGHT_API_KEY)

@app.post("/api/memory/retain")
def retain_memory(req: MemoryRequest):
    REQUESTS.labels("memory_retain").inc()
    try:
        client = hindsight_client()
        result = client.retain(bank_id=HINDSIGHT_BANK_ID, content=req.content, context=req.context)
        return {"stored": True, "result": str(result)[:1000]}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(502, f"Hindsight retain failed: {type(exc).__name__}")

@app.post("/api/memory/recall")
def recall_memory(req: RecallRequest):
    REQUESTS.labels("memory_recall").inc()
    try:
        client = hindsight_client()
        result = client.recall(bank_id=HINDSIGHT_BANK_ID, query=req.query)
        memories = getattr(result, "results", [])
        return {"memories": [{"text": getattr(m, "text", str(m)), "type": getattr(m, "type", "memory")} for m in memories[:max(1, min(req.max_results, 10))]]}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(502, f"Hindsight recall failed: {type(exc).__name__}")

@app.post("/api/monitor/check")
async def monitor(req: MonitorRequest):
    REQUESTS.labels("monitor_check").inc()
    start = time.perf_counter()
    try:
        async with httpx.AsyncClient(follow_redirects=True, timeout=8.0,
                                     headers={"User-Agent": "BODH-Monitor/1.0"}) as client:
            response = await client.get(str(req.url))
        elapsed = time.perf_counter() - start
        MONITOR_LATENCY.observe(elapsed)
        return {
            "url": str(req.url),
            "reachable": response.status_code < 500,
            "http_status": response.status_code,
            "latency_ms": round(elapsed * 1000),
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "note": "Read-only HTTP check. A successful homepage response does not prove the result workflow is healthy."
        }
    except httpx.TimeoutException:
        raise HTTPException(504, "Monitoring request timed out.")
    except httpx.RequestError as exc:
        raise HTTPException(502, f"Website check failed: {type(exc).__name__}")

# This endpoint intentionally does not execute operating-system commands.
# A separate, authenticated lab worker and policy engine must be added before
# real container actions are enabled.
@app.get("/api/policy")
def policy():
    return {
        "mode": "safe-preview",
        "allowed_lab_actions": ["refresh_cache", "increase_workers", "restart_demo_api"],
        "blocked_actions": ["shell_command", "modify_student_marks", "delete_database", "payment_or_record_mutation"],
        "execution": "not enabled in this starter backend"
    }
