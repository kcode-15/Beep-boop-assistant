"""Beep Boop app server — serves the assistant UI and proxies AI APIs.

API keys come from the app's Supervisor options (/data/options.json or
the Supervisor API) so they never reach the browser. The UI talks to
Home Assistant through window.parent.hass inside the ingress iframe.
"""

from __future__ import annotations

import asyncio
import base64
import json
import logging
import os
import re
import time
from pathlib import Path
from urllib.parse import quote, unquote, urlparse

import aiohttp
from aiohttp import web

_LOGGER = logging.getLogger("beep_boop")

BASE_DIR = Path(__file__).parent
WEB_DIR = BASE_DIR / "web"
PERSONALITY_FILE = BASE_DIR / "personality.md"
CUSTOM_PERSONALITY_FILE = Path("/data/personality.md")
PORT = 8099

GROQ_CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_STT_URL = "https://api.groq.com/openai/v1/audio/transcriptions"
GROQ_STT_MODEL = "whisper-large-v3"
ELEVENLABS_STT_URL = "https://api.elevenlabs.io/v1/speech-to-text"
ELEVENLABS_TTS_URL = "https://api.elevenlabs.io/v1/text-to-speech"
DEFAULT_MODEL = "openai/gpt-oss-120b"
FALLBACK_MODEL = "openai/gpt-oss-20b"


OPTION_KEYS = (
    "groq_api_key",
    "model",
    "tts_voice",
    "elevenlabs_api_key",
    "elevenlabs_voice_id",
    "weather_location",
    "web_search",
    "assistant_name",
    "style",
    "home_notes",
    "language",
)

_OPTIONS_CACHE = {"at": 0.0, "data": {}}
_OPTIONS_TTL = 15.0


def _unwrap_options(payload) -> dict:
    """Unwrap Supervisor API/file payloads down to the options dict."""
    if not isinstance(payload, dict):
        return {}
    # REST API wraps responses as {"result": "...", "data": {...}}.
    data = payload.get("data")
    if not isinstance(data, dict):
        data = payload
    # Some endpoints nest the options under an "options" key.
    inner = data.get("options")
    if isinstance(inner, dict):
        return inner
    return data


async def _options() -> dict:
    """Read app options: Supervisor API, then /data/options.json, then env."""
    now = time.monotonic()
    if _OPTIONS_CACHE["at"] and now - _OPTIONS_CACHE["at"] < _OPTIONS_TTL:
        return _OPTIONS_CACHE["data"]

    opts: dict = {}
    # 1) Live options from the Supervisor API (reflects mid-run changes).
    token = os.environ.get("SUPERVISOR_TOKEN") or os.environ.get("HASSIO_TOKEN")
    if token:
        try:
            timeout = aiohttp.ClientTimeout(total=10)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(
                    "http://supervisor/addons/self/options/config",
                    headers={"Authorization": f"Bearer {token}"},
                ) as response:
                    if response.ok:
                        opts.update(_unwrap_options(await response.json()))
        except Exception as err:
            _LOGGER.debug("Supervisor options API failed: %s", err)

    # 2) The Supervisor writes validated options here on every app start.
    if not opts:
        try:
            options_file = Path("/data/options.json")
            if options_file.exists():
                parsed = json.loads(options_file.read_text())
                opts.update(_unwrap_options(parsed))
        except Exception:
            pass

    # 3) Last resort: individual env vars (legacy mode).
    for key in OPTION_KEYS:
        for env_name in (key, key.upper()):
            value = os.environ.get(env_name)
            if value not in (None, "", "null"):
                opts.setdefault(key, value)
                break

    for key, value in list(opts.items()):
        if isinstance(value, str):
            opts[key] = value.strip()

    if isinstance(opts.get("web_search"), str):
        opts["web_search"] = opts["web_search"].strip().lower() in ("1", "true", "yes", "on")

    _OPTIONS_CACHE["at"] = now
    _OPTIONS_CACHE["data"] = opts
    return opts


def _load_personality() -> str:
    """Load personality.md from /data override or bundled app directory."""
    for candidate in (CUSTOM_PERSONALITY_FILE, PERSONALITY_FILE):
        try:
            if candidate.exists():
                text = candidate.read_text(encoding="utf-8").strip()
                if text:
                    return text[:12000]
        except Exception as err:
            _LOGGER.debug("Failed reading %s: %s", candidate, err)
    return ""


def _public_state(opts: dict) -> dict:
    return {
        "configured": bool(opts.get("groq_api_key")),
        "model": opts.get("model") or DEFAULT_MODEL,
        "tts_voice": opts.get("tts_voice", ""),
        "weather_location": opts.get("weather_location", ""),
        "web_search": bool(opts.get("web_search")),
        "assistant_name": opts.get("assistant_name", "Beep Boop"),
        "style": opts.get("style", "friendly and concise"),
        "home_notes": opts.get("home_notes", ""),
        "language": opts.get("language", ""),
        "personality": _load_personality(),
        "stt_elevenlabs": bool(opts.get("elevenlabs_api_key")),
        "tts_elevenlabs": bool(
            opts.get("elevenlabs_api_key") and opts.get("elevenlabs_voice_id")
        ),
    }


async def _json(request: web.Request) -> dict:
    try:
        return await request.json()
    except Exception:
        return {}


async def handle_index(request: web.Request) -> web.Response:
    return web.FileResponse(WEB_DIR / "index.html")


async def handle_app_js(request: web.Request) -> web.Response:
    return web.FileResponse(WEB_DIR / "app.js")


async def handle_styles(request: web.Request) -> web.Response:
    return web.FileResponse(WEB_DIR / "styles.css")


async def handle_personality(request: web.Request) -> web.Response:
    return web.Response(text=_load_personality(), content_type="text/markdown")


async def handle_state(request: web.Request) -> web.Response:
    return web.json_response(_public_state(await _options()))


async def _groq_chat(session: aiohttp.ClientSession, opts: dict, messages: list, model: str, use_tools: bool = True):
    body: dict = {"model": model, "messages": messages}
    if "gpt-oss" in model:
        body["reasoning_effort"] = "low"
        if use_tools and opts.get("web_search"):
            body["tools"] = [{"type": "browser_search"}]
    for attempt in range(2):
        response = await session.post(
            GROQ_CHAT_URL,
            headers={
                "Authorization": f"Bearer {opts['groq_api_key']}",
                "Content-Type": "application/json",
            },
            json=body,
        )
        if response.status != 429 or attempt == 1:
            return response
        retry_after = 0.0
        try:
            retry_after = float(response.headers.get("Retry-After") or 0)
        except ValueError:
            pass
        await response.release()
        wait = min(max(retry_after, 2.0), 20.0)
        _LOGGER.info("groq rate limited (429); retrying in %.1fs", wait)
        await asyncio.sleep(wait)


async def handle_chat(request: web.Request) -> web.Response:
    opts = await _options()
    if not opts.get("groq_api_key"):
        return web.json_response(
            {"error": "Beep Boop isn't configured — add a Groq API key in the app's settings."},
            status=400,
        )
    data = await _json(request)
    messages = data.get("messages")
    if not isinstance(messages, list) or not messages:
        return web.json_response({"error": "messages must be a non-empty list"}, status=400)
    model = data.get("model") or opts.get("model") or DEFAULT_MODEL

    timeout = aiohttp.ClientTimeout(total=120)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        try:
            response = await _groq_chat(session, opts, messages, model)
            remaining = response.headers.get("x-ratelimit-remaining-tokens")
            if remaining is not None:
                _LOGGER.info("groq tokens remaining: %s", remaining)
            if not response.ok and response.status not in (401, 403) and model != FALLBACK_MODEL:
                response = await _groq_chat(session, opts, messages, FALLBACK_MODEL)
            if not response.ok and opts.get("web_search"):
                # Tool calling can make gpt-oss fail outright — retry without tools.
                await response.release()
                retry = await _groq_chat(session, opts, messages, model, use_tools=False)
                if retry.ok:
                    response = retry
            if not response.ok:
                raw = await response.text()
                detail = ""
                try:
                    detail = json.loads(raw).get("error", {}).get("message", "")
                except Exception:
                    detail = raw[:200]
                remaining = response.headers.get("x-ratelimit-remaining-tokens")
                _LOGGER.warning(
                    "groq upstream %s: %s (tokens remaining: %s)",
                    response.status, detail or "unknown error", remaining or "?",
                )
                return web.json_response(
                    {"error": f"Groq request failed ({response.status}): {detail or 'unknown error'}"},
                    status=502,
                )
            payload = await response.json()
        except Exception as err:
            _LOGGER.exception("chat proxy failed")
            return web.json_response({"error": str(err)}, status=502)
    message = (payload.get("choices") or [{}])[0].get("message") or {}
    content = message.get("content")
    if not content and message.get("tool_calls") and opts.get("web_search"):
        # gpt-oss answered with a tool call instead of JSON content —
        # retry once without tools so the reply protocol stays intact.
        _LOGGER.info("groq returned tool_calls; retrying without tools")
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=120)) as retry_session:
            try:
                retry = await _groq_chat(retry_session, opts, messages, model, use_tools=False)
                if retry.ok:
                    payload = await retry.json()
                    content = ((payload.get("choices") or [{}])[0].get("message") or {}).get("content")
            except Exception as err:
                _LOGGER.debug("tool-less retry failed: %s", err)
    return web.json_response({"content": content or ""})


async def handle_stt(request: web.Request) -> web.Response:
    opts = await _options()
    data = await _json(request)
    audio_b64 = data.get("audio") or ""
    if "," in audio_b64:
        audio_b64 = audio_b64.split(",", 1)[1]
    try:
        audio_bytes = base64.b64decode(audio_b64)
    except Exception:
        return web.json_response({"error": "invalid audio payload"}, status=400)
    mime = data.get("mime") or "audio/webm"
    subtype = mime.split("/")[-1].split(";")[0].strip().lower()
    extension = {
        "mp4": "m4a", "m4a": "m4a", "x-m4a": "m4a", "aac": "m4a",
        "mpeg": "mp3", "mp3": "mp3", "mpga": "mp3",
        "ogg": "ogg", "oga": "ogg", "opus": "ogg",
        "wav": "wav", "x-wav": "wav", "wave": "wav",
        "flac": "flac", "webm": "webm",
    }.get(subtype, "webm")

    timeout = aiohttp.ClientTimeout(total=60)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        try:
            form = aiohttp.FormData()
            form.add_field("file", audio_bytes, filename=f"recording.{extension}", content_type=mime)
            eleven_key = opts.get("elevenlabs_api_key")
            if eleven_key:
                form.add_field("model_id", "scribe_v1")
                response = await session.post(
                    ELEVENLABS_STT_URL,
                    headers={"xi-api-key": eleven_key},
                    data=form,
                )
            elif opts.get("groq_api_key"):
                form.add_field("model", GROQ_STT_MODEL)
                response = await session.post(
                    GROQ_STT_URL,
                    headers={"Authorization": f"Bearer {opts['groq_api_key']}"},
                    data=form,
                )
            else:
                return web.json_response(
                    {"error": "No speech-to-text key configured — add a Groq API key in the app settings."},
                    status=400,
                )
            if not response.ok:
                detail = ""
                try:
                    detail = (await response.text())[:300]
                except Exception:
                    pass
                _LOGGER.warning("stt upstream %s: %s", response.status, detail)
                return web.json_response(
                    {"error": f"Speech-to-text failed ({response.status}): {detail}"},
                    status=502,
                )
            result = await response.json()
        except Exception as err:
            _LOGGER.exception("stt proxy failed")
            return web.json_response({"error": str(err)}, status=502)
    return web.json_response({"text": (result.get("text") or "").strip()})


async def handle_tts(request: web.Request) -> web.Response:
    opts = await _options()
    api_key = opts.get("elevenlabs_api_key")
    voice_id = opts.get("elevenlabs_voice_id")
    if not (api_key and voice_id):
        return web.json_response({"error": "ElevenLabs TTS is not configured."}, status=400)
    data = await _json(request)
    text = data.get("text") or ""
    if not text:
        return web.json_response({"error": "text is required"}, status=400)

    timeout = aiohttp.ClientTimeout(total=60)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        try:
            response = await session.post(
                f"{ELEVENLABS_TTS_URL}/{voice_id}",
                headers={
                    "xi-api-key": api_key,
                    "Content-Type": "application/json",
                    "Accept": "audio/mpeg",
                },
                json={
                    "text": text,
                    "model_id": "eleven_multilingual_v2",
                    "voice_settings": {"stability": 0.5, "similarity_boost": 0.75},
                },
            )
            if not response.ok:
                detail = ""
                try:
                    detail = (await response.text())[:200]
                except Exception:
                    pass
                return web.json_response(
                    {"error": f"ElevenLabs TTS failed ({response.status}): {detail}"},
                    status=502,
                )
            audio = await response.read()
        except Exception as err:
            _LOGGER.exception("tts proxy failed")
            return web.json_response({"error": str(err)}, status=502)
    return web.json_response({"audio": base64.b64encode(audio).decode("ascii")})


# ---------------- recipe scraper ----------------

RECIPE_BLOCKED_DOMAINS = (
    "pinterest.", "facebook.", "instagram.", "tiktok.", "youtube.",
    "youtu.be", "amazon.", "reddit.", "quora.", "yelp.", "tripadvisor.",
    "twitter.", "x.com", "wikipedia.",
)
RECIPE_LD_RE = re.compile(
    r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
    re.IGNORECASE | re.DOTALL,
)
ISO_DURATION_RE = re.compile(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", re.IGNORECASE)


def _iso_minutes(value) -> int | None:
    if not isinstance(value, str):
        return None
    m = ISO_DURATION_RE.search(value)
    if not m or not any(m.groups()):
        return None
    hours, minutes, seconds = (int(g) if g else 0 for g in m.groups())
    return hours * 60 + minutes + (1 if seconds >= 30 else 0)


def _recipe_nodes(node):
    """Yield dicts that look like schema.org Recipe nodes from JSON-LD."""
    if isinstance(node, list):
        for item in node:
            yield from _recipe_nodes(item)
        return
    if not isinstance(node, dict):
        return
    graph = node.get("@graph")
    if isinstance(graph, list):
        yield from _recipe_nodes(graph)
    node_type = node.get("@type")
    types = node_type if isinstance(node_type, list) else [node_type]
    if any(isinstance(t, str) and t.lower() == "recipe" for t in types):
        yield node


def _as_list(value):
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def _instruction_texts(value) -> list[str]:
    texts = []
    for item in _as_list(value):
        if isinstance(item, str):
            texts.append(item.strip())
        elif isinstance(item, dict):
            if isinstance(item.get("itemListElement"), list):  # HowToSection
                texts.extend(_instruction_texts(item["itemListElement"]))
            elif item.get("text"):
                texts.append(str(item["text"]).strip())
            elif item.get("name"):
                texts.append(str(item["name"]).strip())
    return [t for t in texts if t]


def _recipe_from_html(page: str) -> dict | None:
    for match in RECIPE_LD_RE.finditer(page):
        try:
            data = json.loads(match.group(1))
        except Exception:
            continue
        for node in _recipe_nodes(data):
            name = node.get("name")
            if not name:
                continue
            image = node.get("image")
            if isinstance(image, list):
                image = image[0] if image else None
            if isinstance(image, dict):
                image = image.get("url")
            author = node.get("author")
            if isinstance(author, list):
                author = author[0] if author else None
            if isinstance(author, dict):
                author = author.get("name")
            ingredients = [
                str(i).strip()
                for i in _as_list(node.get("recipeIngredient"))
                if str(i).strip()
            ]
            instructions = _instruction_texts(node.get("recipeInstructions"))
            yield_count = node.get("recipeYield")
            if isinstance(yield_count, list):
                yield_count = yield_count[0] if yield_count else None
            rating = node.get("aggregateRating")
            rating_value = rating.get("ratingValue") if isinstance(rating, dict) else None
            return {
                "title": str(name).strip(),
                "image": image if isinstance(image, str) else None,
                "author": str(author).strip() if author else None,
                "total_minutes": _iso_minutes(node.get("totalTime")),
                "prep_minutes": _iso_minutes(node.get("prepTime")),
                "cook_minutes": _iso_minutes(node.get("cookTime")),
                "servings": str(yield_count).strip() if yield_count else None,
                "ingredients": ingredients[:60],
                "instructions": instructions[:60],
                "rating": rating_value,
            }
    return None


async def handle_recipe(request: web.Request) -> web.Response:
    query = (request.rel_url.query.get("q") or "").strip()
    if not query:
        return web.json_response({"error": "q is required"}, status=400)
    timeout = aiohttp.ClientTimeout(total=45)
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15",
        "Accept-Language": "en-US,en;q=0.9",
    }
    try:
        async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
            search = await session.get(
                f"https://lite.duckduckgo.com/lite/?q={quote(query + ' recipe')}",
            )
            if not search.ok:
                return web.json_response({"error": f"recipe search failed ({search.status})"}, status=502)
            html = await search.text()
            links = []
            seen = set()
            for raw in re.findall(r'uddg=([^&"\']+)', html):
                url = unquote(raw)
                host = urlparse(url).netloc.lower()
                if any(b in host for b in RECIPE_BLOCKED_DOMAINS):
                    continue
                if url in seen:
                    continue
                seen.add(url)
                links.append(url)
                if len(links) >= 6:
                    break
            for url in links[:4]:
                try:
                    page_resp = await session.get(url)
                    if not page_resp.ok:
                        continue
                    page_html = await page_resp.text()
                except Exception:
                    continue
                recipe = _recipe_from_html(page_html)
                if recipe:
                    recipe["source_url"] = url
                    return web.json_response(recipe)
    except Exception as err:
        _LOGGER.exception("recipe scrape failed")
        return web.json_response({"error": str(err)}, status=502)
    return web.json_response({"error": "No recipe found — try a different dish or simpler query."}, status=404)


def _youtube_search_sync(query: str) -> dict | None:
    import yt_dlp

    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "extract_flat": "in_playlist",
        "socket_timeout": 15,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(f"ytsearch3:{query}", download=False)
    for entry in info.get("entries") or []:
        if entry and entry.get("id"):
            return {
                "videoId": entry["id"],
                "title": entry.get("title") or query,
                "author": entry.get("uploader") or "",
                "duration": entry.get("duration") or 0,
            }
    return None


async def handle_youtube_search(request: web.Request) -> web.Response:
    query = (request.rel_url.query.get("q") or "").strip()
    if not query:
        return web.json_response({"error": "q is required"}, status=400)
    try:
        result = await asyncio.wait_for(
            asyncio.to_thread(_youtube_search_sync, query), timeout=30
        )
    except Exception as err:
        _LOGGER.warning("youtube search failed for %r: %s", query, err)
        return web.json_response({"error": f"music search failed: {err}"}, status=502)
    if not result:
        return web.json_response({"error": "No video found — try a different search"}, status=404)
    return web.json_response(result)


async def on_startup(app: web.Application) -> None:
    opts = await _options()
    _LOGGER.info(
        "Beep Boop starting — model=%s, chat_configured=%s, options_src=%s, keys_set=%s",
        opts.get("model") or DEFAULT_MODEL,
        bool(opts.get("groq_api_key")),
        "api" if (os.environ.get("SUPERVISOR_TOKEN") or os.environ.get("HASSIO_TOKEN")) else "file/env",
        sorted(k for k, v in opts.items() if v not in (None, "", False)),
    )


@web.middleware
async def referrer_policy_middleware(request: web.Request, handler):
    response = await handler(request)
    # YouTube embeds throw Error 153 if the browser strips the Referer header.
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    return response


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    app = web.Application(middlewares=[referrer_policy_middleware])
    app.on_startup.append(on_startup)
    app.router.add_get("/", handle_index)
    app.router.add_get("/index.html", handle_index)
    app.router.add_get("/app.js", handle_app_js)
    app.router.add_get("/styles.css", handle_styles)
    app.router.add_get("/personality.md", handle_personality)
    app.router.add_post("/api/state", handle_state)
    app.router.add_post("/api/chat", handle_chat)
    app.router.add_post("/api/stt", handle_stt)
    app.router.add_post("/api/tts", handle_tts)
    app.router.add_get("/api/recipe", handle_recipe)
    app.router.add_get("/api/youtube/search", handle_youtube_search)
    web.run_app(app, host="0.0.0.0", port=PORT, print=None)


if __name__ == "__main__":
    main()
