"""
Groq Adapter — FREE AI responses via Groq cloud (llama-3.3-70b).
Sign up free at console.groq.com → API Keys → Create Key.
Set AI_PROVIDER=groq and GROQ_API_KEY=gsk_... in your .env file.

Free tier limits (as of 2025):
  - 14,400 requests / day
  - 6,000 tokens / minute
  - llama-3.3-70b-versatile (very capable, GPT-4 class)
"""
import json
import os
import re
from groq import Groq, AsyncGroq

from prompts import (
    ORCHESTRATOR_PROMPT, ADMISSION_AGENT_PROMPT, EXISTING_STUDENT_PROMPT,
    PARENT_PROMPT, CAREER_PROMPT, SYLLABUS_PROMPT, FEES_PROMPT, GENERAL_PROMPT,
)

# ── Model selection ───────────────────────────────────────────────────────────
ROUTER_MODEL   = "llama-3.1-8b-instant"     # tiny + fast for routing only
RESPONSE_MODEL = "llama-3.3-70b-versatile"  # powerful for actual answers

_sync_client  = Groq(api_key=os.getenv("GROQ_API_KEY"))
_async_client = AsyncGroq(api_key=os.getenv("GROQ_API_KEY"))

AGENT_PROMPTS = {
    "admission":        ADMISSION_AGENT_PROMPT,
    "existing_student": EXISTING_STUDENT_PROMPT,
    "parent":           PARENT_PROMPT,
    "career":           CAREER_PROMPT,
    "syllabus":         SYLLABUS_PROMPT,
    "fees":             FEES_PROMPT,
    "general":          GENERAL_PROMPT,
}


def _build_messages(history: list, user_message: str) -> list:
    msgs = []
    for turn in (history or [])[-6:]:
        msgs.append({"role": "user",      "content": turn["user_message"]})
        msgs.append({"role": "assistant", "content": turn["bot_response"]})
    msgs.append({"role": "user", "content": user_message})
    return msgs


# ── Classifier ────────────────────────────────────────────────────────────────
def classify_query(user_message: str) -> dict:
    try:
        resp = _sync_client.chat.completions.create(
            model=ROUTER_MODEL,
            max_tokens=128,
            temperature=0,
            messages=[
                {"role": "system", "content": ORCHESTRATOR_PROMPT},
                {"role": "user",   "content": user_message},
            ],
        )
        text = resp.choices[0].message.content.strip()
        # Strip markdown code fences if present
        text = re.sub(r"```(?:json)?", "", text).strip().rstrip("```").strip()
        return json.loads(text)
    except Exception:
        return {"category": "general", "confidence": 0.5, "intent": "general query"}


# ── Sync response ─────────────────────────────────────────────────────────────
def get_agent_response(
    category: str,
    user_message: str,
    conversation_history: list = None,
) -> tuple[str, int]:
    system  = AGENT_PROMPTS.get(category, GENERAL_PROMPT)
    messages = [{"role": "system", "content": system}] + _build_messages(
        conversation_history, user_message
    )

    resp = _sync_client.chat.completions.create(
        model=RESPONSE_MODEL,
        max_tokens=1024,
        temperature=0.4,
        messages=messages,
    )
    text   = resp.choices[0].message.content
    tokens = resp.usage.prompt_tokens + resp.usage.completion_tokens
    return text, tokens


# ── Async streaming response ───────────────────────────────────────────────────
async def get_agent_response_stream(
    category: str,
    user_message: str,
    conversation_history: list = None,
):
    system   = AGENT_PROMPTS.get(category, GENERAL_PROMPT)
    messages = [{"role": "system", "content": system}] + _build_messages(
        conversation_history, user_message
    )

    stream = await _async_client.chat.completions.create(
        model=RESPONSE_MODEL,
        max_tokens=1024,
        temperature=0.4,
        messages=messages,
        stream=True,
    )
    async for chunk in stream:
        delta = chunk.choices[0].delta.content
        if delta:
            yield delta
