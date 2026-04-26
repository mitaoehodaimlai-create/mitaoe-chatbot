"""
MITAOE Multi-Agent Orchestrator
- Routes queries to specialist agents
- Injects LIVE data scraped from mitaoe.ac.in into every agent response
- Supports 4 AI providers: demo / groq / gemini / anthropic (set AI_PROVIDER in .env)
"""
import os
from prompts import (
    ORCHESTRATOR_PROMPT,
    ADMISSION_AGENT_PROMPT, EXISTING_STUDENT_PROMPT,
    PARENT_PROMPT, CAREER_PROMPT, SYLLABUS_PROMPT,
    FEES_PROMPT, GENERAL_PROMPT,
    build_agent_prompt,
)
from scraper import fetch_agent_context, fetch_agent_context_sync

AI_PROVIDER = os.getenv("AI_PROVIDER", "demo").lower().strip()

AGENT_NAMES = {
    "admission":        "Admissions Assistant",
    "existing_student": "Student Services",
    "parent":           "Parent Connect",
    "career":           "Career & Placement",
    "syllabus":         "Academic Advisor",
    "fees":             "Fees & Finance",
    "general":          "General Information",
}

BASE_PROMPTS = {
    "admission":        ADMISSION_AGENT_PROMPT,
    "existing_student": EXISTING_STUDENT_PROMPT,
    "parent":           PARENT_PROMPT,
    "career":           CAREER_PROMPT,
    "syllabus":         SYLLABUS_PROMPT,
    "fees":             FEES_PROMPT,
    "general":          GENERAL_PROMPT,
}


def _get_base_prompt(category: str) -> str:
    return BASE_PROMPTS.get(category, GENERAL_PROMPT)


def _build_messages(history: list, user_message: str) -> list:
    msgs = []
    for turn in (history or [])[-6:]:
        msgs.append({"role": "user",      "content": turn["user_message"]})
        msgs.append({"role": "assistant", "content": turn["bot_response"]})
    msgs.append({"role": "user", "content": user_message})
    return msgs


# ═══════════════════════════════════════════════════════════════════════════════
#  PROVIDER BACKENDS
# ═══════════════════════════════════════════════════════════════════════════════

if AI_PROVIDER == "anthropic":
    try:
        import anthropic as _anthropic
        import json as _json

        _sync_client  = _anthropic.Anthropic()
        _async_client = _anthropic.AsyncAnthropic()

        def classify_query(user_message: str) -> dict:
            try:
                resp = _sync_client.messages.create(
                    model="claude-haiku-4-5",
                    max_tokens=128,
                    system=ORCHESTRATOR_PROMPT,
                    messages=[{"role": "user", "content": user_message}],
                )
                text = resp.content[0].text.strip()
                if text.startswith("```"):
                    text = text.split("```")[1]
                    if text.startswith("json"):
                        text = text[4:]
                return _json.loads(text)
            except Exception:
                return {"category": "general", "confidence": 0.5, "intent": "general query"}

        def get_agent_response(category, user_message, conversation_history=None):
            live_data = fetch_agent_context_sync(category)
            system_text = build_agent_prompt(_get_base_prompt(category), live_data)
            system = [{"type": "text", "text": system_text,
                       "cache_control": {"type": "ephemeral"}}]
            resp = _sync_client.messages.create(
                model="claude-opus-4-7",
                max_tokens=1024,
                thinking={"type": "adaptive"},
                system=system,
                messages=_build_messages(conversation_history, user_message),
            )
            text   = next((b.text for b in resp.content if b.type == "text"), "")
            tokens = resp.usage.input_tokens + resp.usage.output_tokens
            return text, tokens

        async def get_agent_response_stream(category, user_message, conversation_history=None):
            live_data   = await fetch_agent_context(category)
            system_text = build_agent_prompt(_get_base_prompt(category), live_data)
            system = [{"type": "text", "text": system_text,
                       "cache_control": {"type": "ephemeral"}}]
            async with _async_client.messages.stream(
                model="claude-opus-4-7", max_tokens=1024,
                system=system,
                messages=_build_messages(conversation_history, user_message),
            ) as stream:
                async for chunk in stream.text_stream:
                    yield chunk

        print("✅ AI Provider: Anthropic (claude-opus-4-7) + Live MITAOE Data")

    except Exception as e:
        print(f"⚠️  Anthropic init failed ({e}) — falling back to demo mode")
        AI_PROVIDER = "demo"


elif AI_PROVIDER == "groq":
    try:
        from groq import Groq, AsyncGroq
        import json as _json, re as _re

        _GROQ_ROUTER   = "llama-3.1-8b-instant"
        _GROQ_RESPONSE = "llama-3.3-70b-versatile"
        _gsync  = Groq(api_key=os.getenv("GROQ_API_KEY"))
        _gasync = AsyncGroq(api_key=os.getenv("GROQ_API_KEY"))

        def classify_query(user_message: str) -> dict:
            try:
                resp = _gsync.chat.completions.create(
                    model=_GROQ_ROUTER, max_tokens=128, temperature=0,
                    messages=[{"role": "system", "content": ORCHESTRATOR_PROMPT},
                              {"role": "user",   "content": user_message}],
                )
                text = resp.choices[0].message.content.strip()
                text = _re.sub(r"```(?:json)?", "", text).strip().rstrip("`").strip()
                return _json.loads(text)
            except Exception:
                return {"category": "general", "confidence": 0.5, "intent": "general query"}

        def get_agent_response(category, user_message, conversation_history=None):
            live_data = fetch_agent_context_sync(category)
            system    = build_agent_prompt(_get_base_prompt(category), live_data)
            msgs = [{"role": "system", "content": system}] + \
                   _build_messages(conversation_history, user_message)
            resp   = _gsync.chat.completions.create(
                model=_GROQ_RESPONSE, max_tokens=1024, temperature=0.4, messages=msgs)
            text   = resp.choices[0].message.content
            tokens = resp.usage.prompt_tokens + resp.usage.completion_tokens
            return text, tokens

        async def get_agent_response_stream(category, user_message, conversation_history=None):
            live_data = await fetch_agent_context(category)
            system    = build_agent_prompt(_get_base_prompt(category), live_data)
            msgs = [{"role": "system", "content": system}] + \
                   _build_messages(conversation_history, user_message)
            stream = await _gasync.chat.completions.create(
                model=_GROQ_RESPONSE, max_tokens=1024, temperature=0.4,
                messages=msgs, stream=True)
            async for chunk in stream:
                delta = chunk.choices[0].delta.content
                if delta:
                    yield delta

        print("✅ AI Provider: Groq (llama-3.3-70b) + Live MITAOE Data")

    except Exception as e:
        print(f"⚠️  Groq init failed ({e}) — falling back to demo mode")
        AI_PROVIDER = "demo"


elif AI_PROVIDER == "gemini":
    try:
        from google import genai as _genai
        from google.genai import types as _types
        import json as _json, re as _re

        _GEMINI_ROUTER   = "gemini-2.0-flash-lite"
        _GEMINI_RESPONSE = "gemini-2.0-flash"
        _gclient = _genai.Client(api_key=os.getenv("GEMINI_API_KEY", ""))

        def _gemini_contents(history, user_message):
            contents = []
            for turn in (history or [])[-6:]:
                contents.append(_types.Content(role="user",
                    parts=[_types.Part(text=turn["user_message"])]))
                contents.append(_types.Content(role="model",
                    parts=[_types.Part(text=turn["bot_response"])]))
            contents.append(_types.Content(role="user",
                parts=[_types.Part(text=user_message)]))
            return contents

        def classify_query(user_message: str) -> dict:
            try:
                resp = _gclient.models.generate_content(
                    model=_GEMINI_ROUTER,
                    config=_types.GenerateContentConfig(
                        system_instruction=ORCHESTRATOR_PROMPT,
                        max_output_tokens=128, temperature=0.0),
                    contents=user_message,
                )
                text = resp.text.strip()
                text = _re.sub(r"```(?:json)?", "", text).strip().rstrip("`").strip()
                return _json.loads(text)
            except Exception:
                return {"category": "general", "confidence": 0.5, "intent": "general query"}

        def get_agent_response(category, user_message, conversation_history=None):
            live_data = fetch_agent_context_sync(category)
            system    = build_agent_prompt(_get_base_prompt(category), live_data)
            resp = _gclient.models.generate_content(
                model=_GEMINI_RESPONSE,
                config=_types.GenerateContentConfig(
                    system_instruction=system,
                    max_output_tokens=1024, temperature=0.4),
                contents=_gemini_contents(conversation_history, user_message),
            )
            text   = resp.text or ""
            tokens = (resp.usage_metadata.prompt_token_count or 0) + \
                     (resp.usage_metadata.candidates_token_count or 0)
            return text, tokens

        async def get_agent_response_stream(category, user_message, conversation_history=None):
            import asyncio
            live_data = await fetch_agent_context(category)
            system    = build_agent_prompt(_get_base_prompt(category), live_data)
            async for chunk in await _gclient.aio.models.generate_content_stream(
                model=_GEMINI_RESPONSE,
                config=_types.GenerateContentConfig(
                    system_instruction=system,
                    max_output_tokens=1024, temperature=0.4),
                contents=_gemini_contents(conversation_history, user_message),
            ):
                if chunk.text:
                    yield chunk.text
                    await asyncio.sleep(0)

        print("✅ AI Provider: Google Gemini (gemini-2.0-flash) + Live MITAOE Data")

    except Exception as e:
        print(f"⚠️  Gemini init failed ({e}) — falling back to demo mode")
        AI_PROVIDER = "demo"


# ═══════════════════════════════════════════════════════════════════════════════
#  DEMO MODE (default / fallback)
# ═══════════════════════════════════════════════════════════════════════════════
if AI_PROVIDER == "demo":
    from demo_responses import classify_demo, get_demo_response

    def classify_query(user_message: str) -> dict:
        return classify_demo(user_message)

    def get_agent_response(category, user_message, conversation_history=None):
        return get_demo_response(category, user_message)

    async def get_agent_response_stream(category, user_message, conversation_history=None):
        import asyncio
        response, _ = get_demo_response(category, user_message)
        words = response.split(" ")
        for i, word in enumerate(words):
            yield word + (" " if i < len(words) - 1 else "")
            if i % 8 == 0:
                await asyncio.sleep(0.03)

    print("✅ AI Provider: Demo Mode — no API key required")
