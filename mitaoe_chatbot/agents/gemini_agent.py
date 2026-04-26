"""
Google Gemini Adapter — FREE AI via Google AI Studio (new google-genai SDK).
Sign up free at aistudio.google.com → Get API Key (no billing / no credit card).
Set AI_PROVIDER=gemini and GEMINI_API_KEY=AIza... in your .env file.

Free tier limits (2025-26):
  - 1,500 requests / day  (gemini-2.0-flash)
  - 1,000,000 tokens / day
  - No credit card required
"""
import os
from google import genai
from google.genai import types

from prompts import (
    ORCHESTRATOR_PROMPT, ADMISSION_AGENT_PROMPT, EXISTING_STUDENT_PROMPT,
    PARENT_PROMPT, CAREER_PROMPT, SYLLABUS_PROMPT, FEES_PROMPT, GENERAL_PROMPT,
)

# ── Model selection ───────────────────────────────────────────────────────────
ROUTER_MODEL   = "gemini-2.0-flash-lite"   # fastest + cheapest for routing only
RESPONSE_MODEL = "gemini-2.0-flash"        # most capable free model

_client = genai.Client(api_key=os.getenv("GEMINI_API_KEY", ""))

AGENT_PROMPTS = {
    "admission":        ADMISSION_AGENT_PROMPT,
    "existing_student": EXISTING_STUDENT_PROMPT,
    "parent":           PARENT_PROMPT,
    "career":           CAREER_PROMPT,
    "syllabus":         SYLLABUS_PROMPT,
    "fees":             FEES_PROMPT,
    "general":          GENERAL_PROMPT,
}


def _build_contents(history: list, user_message: str) -> list:
    """Convert conversation history to Gemini contents format."""
    contents = []
    for turn in (history or [])[-6:]:
        contents.append(
            types.Content(role="user",
                          parts=[types.Part(text=turn["user_message"])])
        )
        contents.append(
            types.Content(role="model",
                          parts=[types.Part(text=turn["bot_response"])])
        )
    contents.append(
        types.Content(role="user",
                      parts=[types.Part(text=user_message)])
    )
    return contents


# ── Classifier ────────────────────────────────────────────────────────────────
def classify_query(user_message: str) -> dict:
    import json, re
    try:
        resp = _client.models.generate_content(
            model=ROUTER_MODEL,
            config=types.GenerateContentConfig(
                system_instruction=ORCHESTRATOR_PROMPT,
                max_output_tokens=128,
                temperature=0.0,
            ),
            contents=user_message,
        )
        text = resp.text.strip()
        # Strip markdown code fences if present
        text = re.sub(r"```(?:json)?", "", text).strip().rstrip("`").strip()
        return json.loads(text)
    except Exception:
        return {"category": "general", "confidence": 0.5, "intent": "general query"}


# ── Sync response ─────────────────────────────────────────────────────────────
def get_agent_response(
    category: str,
    user_message: str,
    conversation_history: list = None,
) -> tuple[str, int]:
    system   = AGENT_PROMPTS.get(category, GENERAL_PROMPT)
    contents = _build_contents(conversation_history, user_message)

    resp = _client.models.generate_content(
        model=RESPONSE_MODEL,
        config=types.GenerateContentConfig(
            system_instruction=system,
            max_output_tokens=1024,
            temperature=0.4,
        ),
        contents=contents,
    )
    text   = resp.text or ""
    tokens = (resp.usage_metadata.prompt_token_count or 0) + \
             (resp.usage_metadata.candidates_token_count or 0)
    return text, tokens


# ── Async streaming response ──────────────────────────────────────────────────
async def get_agent_response_stream(
    category: str,
    user_message: str,
    conversation_history: list = None,
):
    import asyncio
    system   = AGENT_PROMPTS.get(category, GENERAL_PROMPT)
    contents = _build_contents(conversation_history, user_message)

    # Use the async client for non-blocking streaming
    async for chunk in await _client.aio.models.generate_content_stream(
        model=RESPONSE_MODEL,
        config=types.GenerateContentConfig(
            system_instruction=system,
            max_output_tokens=1024,
            temperature=0.4,
        ),
        contents=contents,
    ):
        if chunk.text:
            yield chunk.text
            await asyncio.sleep(0)   # yield control back to event loop
