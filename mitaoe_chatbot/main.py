"""MITAOE Multi-Agent Chatbot — FastAPI Backend"""
from dotenv import load_dotenv
load_dotenv()

import asyncio
import time
import uuid
import json
from contextlib import asynccontextmanager
from typing import Optional
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import database
import alerts as alert_system
from scraper import background_refresh_loop, get_cache_status
from agents.orchestrator import (
    classify_query, get_agent_response,
    get_agent_response_stream, AGENT_NAMES
)


# ── Startup / Shutdown ────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    database.init_db()
    alert_system.init_alerts_db()
    # Start background scraper — fetches all MITAOE pages and keeps cache warm
    task = asyncio.create_task(background_refresh_loop())
    yield
    task.cancel()


app = FastAPI(
    title="MITAOE Multi-Agent Chatbot",
    version="3.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="static"), name="static")


# ── Models ────────────────────────────────────────────────────────────────────
class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None
    user_type: Optional[str] = "unknown"

class FeedbackRequest(BaseModel):
    session_id: str
    conversation_id: int
    rating: int
    comment: Optional[str] = None

class ResolveAlertRequest(BaseModel):
    admin_reply: Optional[str] = None


# ── Chat ──────────────────────────────────────────────────────────────────────
@app.post("/api/chat")
async def chat(req: ChatRequest, request: Request):
    if not req.message.strip():
        raise HTTPException(400, "Message cannot be empty")

    session_id = req.session_id or str(uuid.uuid4())
    ip         = request.client.host if request.client else None
    start      = time.time()

    classification = classify_query(req.message)
    category   = classification.get("category", "general")
    confidence = classification.get("confidence", 0.5)
    intent     = classification.get("intent", "")

    history      = database.get_conversation_history(session_id, limit=6)
    bot_response, tokens = get_agent_response(category, req.message, history)
    response_ms  = int((time.time() - start) * 1000)

    conv_id = database.save_conversation(
        session_id=session_id, category=category,
        confidence=confidence, intent=intent,
        user_message=req.message, bot_response=bot_response,
        response_time_ms=response_ms, tokens_used=tokens,
        user_type=req.user_type or "unknown", ip_address=ip,
    )

    # ── Admin alert evaluation ──────────────────────────────────────────────
    alert = alert_system.evaluate_and_alert(
        session_id=session_id, conversation_id=conv_id,
        user_message=req.message, bot_response=bot_response,
        category=category, confidence=confidence,
    )

    return {
        "session_id":     session_id,
        "conversation_id": conv_id,
        "category":       category,
        "agent_name":     AGENT_NAMES.get(category, "Assistant"),
        "confidence":     confidence,
        "intent":         intent,
        "response":       bot_response,
        "response_time_ms": response_ms,
        "alert_raised":   alert is not None,
    }


@app.post("/api/chat/stream")
async def chat_stream(req: ChatRequest, request: Request):
    if not req.message.strip():
        raise HTTPException(400, "Message cannot be empty")

    session_id = req.session_id or str(uuid.uuid4())
    ip         = request.client.host if request.client else None

    classification = classify_query(req.message)
    category   = classification.get("category", "general")
    confidence = classification.get("confidence", 0.5)
    intent     = classification.get("intent", "")
    history    = database.get_conversation_history(session_id, limit=6)

    full_response = []
    start = time.time()

    async def generate():
        meta = json.dumps({
            "type": "meta", "session_id": session_id,
            "category": category,
            "agent_name": AGENT_NAMES.get(category, "Assistant"),
            "confidence": confidence,
        })
        yield f"data: {meta}\n\n"

        async for chunk in get_agent_response_stream(category, req.message, history):
            full_response.append(chunk)
            yield f"data: {json.dumps({'type':'chunk','text':chunk})}\n\n"

        response_ms   = int((time.time() - start) * 1000)
        complete_text = "".join(full_response)

        conv_id = database.save_conversation(
            session_id=session_id, category=category,
            confidence=confidence, intent=intent,
            user_message=req.message, bot_response=complete_text,
            response_time_ms=response_ms, tokens_used=0,
            user_type=req.user_type or "unknown", ip_address=ip,
        )

        alert_system.evaluate_and_alert(
            session_id=session_id, conversation_id=conv_id,
            user_message=req.message, bot_response=complete_text,
            category=category, confidence=confidence,
        )

        yield f"data: {json.dumps({'type':'done','conversation_id':conv_id,'response_time_ms':response_ms})}\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")


# ── Feedback ──────────────────────────────────────────────────────────────────
@app.post("/api/feedback")
async def submit_feedback(req: FeedbackRequest):
    if not 1 <= req.rating <= 5:
        raise HTTPException(400, "Rating must be 1-5")
    database.save_feedback(req.session_id, req.conversation_id, req.rating, req.comment)
    alert_system.alert_on_poor_feedback(
        req.session_id, req.conversation_id, req.rating, req.comment
    )
    return {"success": True, "message": "Thank you for your feedback!"}


# ── Analytics ─────────────────────────────────────────────────────────────────
@app.get("/api/analytics")
async def get_analytics(days: int = 30):
    return database.get_analytics(days)

@app.get("/api/history/{session_id}")
async def get_history(session_id: str):
    history = database.get_conversation_history(session_id, limit=20)
    return {"session_id": session_id, "conversations": history}


# ── Admin Alerts API ──────────────────────────────────────────────────────────
@app.get("/api/admin/alerts")
async def list_alerts(status: str = "open", limit: int = 50):
    return {
        "alerts": alert_system.get_alerts(status, limit),
        "counts": alert_system.get_alert_counts(),
    }

@app.post("/api/admin/alerts/{alert_id}/resolve")
async def resolve_alert(alert_id: int, req: ResolveAlertRequest):
    alert_system.resolve_alert(alert_id, req.admin_reply)
    return {"success": True, "message": "Alert resolved"}

@app.get("/api/admin/alerts/counts")
async def alert_counts():
    return alert_system.get_alert_counts()


# ── Web Cache (Live MITAOE Data) ──────────────────────────────────────────────
@app.get("/api/cache/status")
async def cache_status():
    """Shows which MITAOE website pages are cached and when they were last fetched."""
    return get_cache_status()

@app.post("/api/cache/refresh")
async def cache_refresh():
    """Manually trigger a full refresh of all MITAOE website pages."""
    from scraper import refresh_all_caches
    asyncio.create_task(refresh_all_caches())
    return {"success": True, "message": "Cache refresh started in background"}


# ── Health ────────────────────────────────────────────────────────────────────
@app.get("/api/health")
async def health():
    cache = get_cache_status()
    counts = alert_system.get_alert_counts()
    return {
        "status": "ok",
        "version": "3.0.0",
        "agents": list(AGENT_NAMES.keys()),
        "live_data": {
            "pages_cached": cache["total_cached"],
            "cache_ttl_hours": cache["cache_ttl_hours"],
        },
        "open_alerts": counts.get("open_count", 0),
        "high_priority_alerts": counts.get("high_count", 0),
    }
