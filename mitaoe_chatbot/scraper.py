"""
MITAOE Website Scraper
Fetches live data from mitaoe.ac.in for each agent category.

Design:
  - Each agent category is mapped to 2-4 MITAOE website URLs
  - Content is scraped, cleaned, and stored in SQLite cache (6-hour TTL)
  - On cache miss → fetch fresh, store, return
  - On network failure → return cached (even if stale) or empty string
  - Background auto-refresh runs every 6 hours via FastAPI startup
"""
import asyncio
import hashlib
import re
import sqlite3
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

import httpx
from bs4 import BeautifulSoup, Tag

# ── Cache config ──────────────────────────────────────────────────────────────
CACHE_TTL_SECONDS = 6 * 60 * 60     # 6 hours
MAX_CHARS_PER_URL = 3000             # trim each page to this many chars
MAX_TOTAL_CHARS   = 8000             # total context per agent
DB_PATH = Path(__file__).parent / "mitaoe_chatbot.db"

BASE = "https://www.mitaoe.ac.in"

# ── URL map: which pages feed which agent ────────────────────────────────────
AGENT_URLS: dict[str, list[str]] = {
    "admission": [
        f"{BASE}/admission.php",
        f"{BASE}/BTech-Programs.php",
        f"{BASE}/mitaoe-FAQs.php",
        f"{BASE}/Admission_NRI/",
    ],
    "fees": [
        f"{BASE}/admission.php",           # contains fee tables
        f"{BASE}/Admission_NRI/",          # NRI fee table
        f"{BASE}/downloads.php",           # fee PDFs listed here
        f"{BASE}/mitaoe-FAQs.php",
    ],
    "syllabus": [
        f"{BASE}/BTech-Programs.php",
        f"{BASE}/mitaoe-academic-departments.php",
        f"{BASE}/mitaoe-academics-practices.php",
        f"{BASE}/mitaoe-academic-calendar.php",
    ],
    "existing_student": [
        f"{BASE}/mitaoe-student-affairs.php",
        f"{BASE}/exam-controllerexam.php",
        f"{BASE}/mitaoe-notice-board.php",
        f"{BASE}/student-clubs.php",
    ],
    "parent": [
        f"{BASE}/connect-with-us.php",
        f"{BASE}/mitaoe-FAQs.php",
        f"{BASE}/mitaoe-notice-board.php",
        f"{BASE}/mitaoe-committees.php",
    ],
    "career": [
        f"{BASE}/placement.php",
        f"{BASE}/corporate-relations.php",
        f"{BASE}/off-campus.php",
        f"{BASE}/international-relations.php",
    ],
    "general": [
        f"{BASE}/about-mitaoe.php",
        f"{BASE}/accreditation.php",
        f"{BASE}/mitaoe-awards-and-achievements.php",
        f"{BASE}/mitaoe-nirf.php",
    ],
}

# ── HTTP headers (polite scraping) ────────────────────────────────────────────
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (compatible; MITAOEChatbot/1.0; "
        "+https://www.mitaoe.ac.in)"
    ),
    "Accept": "text/html,application/xhtml+xml",
}


# ── Cache DB helpers ──────────────────────────────────────────────────────────

def _ensure_cache_table():
    with sqlite3.connect(str(DB_PATH)) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS web_cache (
                url_hash   TEXT PRIMARY KEY,
                url        TEXT NOT NULL,
                content    TEXT NOT NULL,
                fetched_at REAL NOT NULL
            )
        """)
        conn.commit()


def _cache_get(url: str) -> Optional[str]:
    url_hash = hashlib.md5(url.encode()).hexdigest()
    with sqlite3.connect(str(DB_PATH)) as conn:
        row = conn.execute(
            "SELECT content, fetched_at FROM web_cache WHERE url_hash = ?",
            (url_hash,)
        ).fetchone()
    if row:
        content, fetched_at = row
        age = time.time() - fetched_at
        if age < CACHE_TTL_SECONDS:
            return content          # fresh cache hit
        return content              # stale but usable as fallback
    return None


def _cache_is_fresh(url: str) -> bool:
    url_hash = hashlib.md5(url.encode()).hexdigest()
    with sqlite3.connect(str(DB_PATH)) as conn:
        row = conn.execute(
            "SELECT fetched_at FROM web_cache WHERE url_hash = ?",
            (url_hash,)
        ).fetchone()
    if row:
        return (time.time() - row[0]) < CACHE_TTL_SECONDS
    return False


def _cache_set(url: str, content: str):
    url_hash = hashlib.md5(url.encode()).hexdigest()
    with sqlite3.connect(str(DB_PATH)) as conn:
        conn.execute("""
            INSERT INTO web_cache (url_hash, url, content, fetched_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(url_hash) DO UPDATE SET
                content = excluded.content,
                fetched_at = excluded.fetched_at
        """, (url_hash, url, content, time.time()))
        conn.commit()


# ── HTML → clean text ─────────────────────────────────────────────────────────

def _html_to_text(html: str, url: str) -> str:
    soup = BeautifulSoup(html, "lxml")

    # Remove non-content tags
    for tag in soup(["script", "style", "nav", "header", "footer",
                     "noscript", "iframe", "svg", "img", "form",
                     "button", "input", "select", "meta", "link"]):
        tag.decompose()

    # Remove cookie banners, modals, ads by class/id keywords
    # Use isinstance(tag, Tag) guard — soup.find_all(True) can yield
    # NavigableString or other objects whose .attrs may be None.
    for tag in list(soup.find_all(True)):
        if not isinstance(tag, Tag) or tag.attrs is None:
            continue
        cls = " ".join(tag.attrs.get("class") or [])
        tid = tag.attrs.get("id") or ""
        if any(k in (cls + tid).lower() for k in
               ["cookie", "banner", "popup", "modal", "overlay",
                "social", "share", "newsletter", "sidebar", "breadcrumb"]):
            tag.decompose()

    # Get title
    title = soup.title.string.strip() if soup.title else url

    # Extract main content — prefer <main>, <article>, or <div id="content">
    main = (
        soup.find("main") or
        soup.find("article") or
        soup.find("div", {"id": re.compile(r"content|main|body", re.I)}) or
        soup.body
    )
    raw = (main or soup).get_text(separator="\n")

    # Clean whitespace
    lines = []
    for line in raw.splitlines():
        line = line.strip()
        if len(line) > 2:
            lines.append(line)

    # Deduplicate consecutive identical lines
    deduped = []
    prev = None
    for line in lines:
        if line != prev:
            deduped.append(line)
            prev = line

    text = f"[Source: {title}]\n" + "\n".join(deduped)
    return text[:MAX_CHARS_PER_URL]


# ── Async single-page fetch ───────────────────────────────────────────────────

async def _fetch_url_async(client: httpx.AsyncClient, url: str) -> str:
    """Fetch one URL asynchronously. Returns cleaned text."""
    # Return fresh cache immediately
    if _cache_is_fresh(url):
        return _cache_get(url) or ""

    try:
        resp = await client.get(url, headers=HEADERS, timeout=10, follow_redirects=True)
        resp.raise_for_status()
        text = _html_to_text(resp.text, url)
        _cache_set(url, text)
        return text
    except Exception as exc:
        # Network error → use stale cache if available
        stale = _cache_get(url)
        if stale:
            return stale
        return f"[Could not fetch {url}: {exc}]"


# ── Public API ────────────────────────────────────────────────────────────────

async def fetch_agent_context(category: str) -> str:
    """
    Return combined live text for an agent category.
    Fetches all mapped URLs concurrently; trims to MAX_TOTAL_CHARS.
    """
    _ensure_cache_table()
    urls = AGENT_URLS.get(category, AGENT_URLS["general"])

    async with httpx.AsyncClient() as client:
        results = await asyncio.gather(
            *[_fetch_url_async(client, url) for url in urls],
            return_exceptions=True
        )

    parts = []
    for r in results:
        if isinstance(r, str) and r.strip():
            parts.append(r.strip())

    combined = "\n\n---\n\n".join(parts)
    return combined[:MAX_TOTAL_CHARS]


def fetch_agent_context_sync(category: str) -> str:
    """Synchronous wrapper — used by sync get_agent_response."""
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # We're inside an async context — run in thread pool
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as pool:
                future = pool.submit(asyncio.run, fetch_agent_context(category))
                return future.result(timeout=15)
        else:
            return loop.run_until_complete(fetch_agent_context(category))
    except Exception:
        return ""


# ── Background refresh ────────────────────────────────────────────────────────

async def refresh_all_caches():
    """
    Refresh every mapped URL in the background.
    Called once at server startup and then every CACHE_TTL_SECONDS.
    """
    _ensure_cache_table()
    all_urls: set[str] = set()
    for urls in AGENT_URLS.values():
        all_urls.update(urls)

    print(f"[Scraper] Refreshing {len(all_urls)} MITAOE pages …")
    async with httpx.AsyncClient() as client:
        tasks = [_fetch_url_async(client, url) for url in all_urls]
        results = await asyncio.gather(*tasks, return_exceptions=True)

    ok  = sum(1 for r in results if isinstance(r, str) and not r.startswith("[Could not"))
    err = len(results) - ok
    print(f"[Scraper] Done — {ok} pages cached, {err} errors. "
          f"Next refresh in {CACHE_TTL_SECONDS // 3600}h.")


async def background_refresh_loop():
    """FastAPI background task — keep cache warm forever."""
    await refresh_all_caches()
    while True:
        await asyncio.sleep(CACHE_TTL_SECONDS)
        await refresh_all_caches()


# ── Cache status (for /api/cache/status endpoint) ────────────────────────────

def get_cache_status() -> dict:
    _ensure_cache_table()
    with sqlite3.connect(str(DB_PATH)) as conn:
        rows = conn.execute(
            "SELECT url, fetched_at FROM web_cache ORDER BY fetched_at DESC"
        ).fetchall()

    now = time.time()
    entries = []
    for url, fetched_at in rows:
        age_min = int((now - fetched_at) / 60)
        entries.append({
            "url": url,
            "age_minutes": age_min,
            "fresh": age_min < (CACHE_TTL_SECONDS / 60),
            "fetched_at": datetime.fromtimestamp(fetched_at).strftime("%Y-%m-%d %H:%M"),
        })

    return {
        "total_cached": len(entries),
        "cache_ttl_hours": CACHE_TTL_SECONDS // 3600,
        "entries": entries,
    }
