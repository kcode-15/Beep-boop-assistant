"""Websocket API for Beep Boop."""

from __future__ import annotations

import base64
import logging
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import (
    CONF_ASSISTANT_NAME,
    CONF_ELEVENLABS_API_KEY,
    CONF_ELEVENLABS_VOICE_ID,
    CONF_GROQ_API_KEY,
    CONF_HOME_NOTES,
    CONF_LANGUAGE,
    CONF_MODEL,
    CONF_SPOTIFY_CLIENT_ID,
    CONF_STYLE,
    CONF_TTS_VOICE,
    CONF_WEATHER_LOCATION,
    CONF_WEB_SEARCH,
    DEFAULT_MODEL,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)

GROQ_CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_STT_URL = "https://api.groq.com/openai/v1/audio/transcriptions"
GROQ_STT_MODEL = "whisper-large-v3-turbo"
ELEVENLABS_STT_URL = "https://api.elevenlabs.io/v1/speech-to-text"
ELEVENLABS_TTS_URL = "https://api.elevenlabs.io/v1/text-to-speech"
FALLBACK_MODEL = "openai/gpt-oss-20b"


def _entry(hass: HomeAssistant):
    entries = hass.data.get(DOMAIN) or {}
    return next(iter(entries.values()), None)


def _options(hass: HomeAssistant) -> dict:
    entry = _entry(hass)
    return dict(entry.options) if entry else {}


def _public_state(hass: HomeAssistant) -> dict:
    """Return non-secret options for the panel."""
    opts = _options(hass)
    return {
        "configured": bool(opts.get(CONF_GROQ_API_KEY)),
        "model": opts.get(CONF_MODEL) or DEFAULT_MODEL,
        "tts_voice": opts.get(CONF_TTS_VOICE, ""),
        "spotify_client_id": opts.get(CONF_SPOTIFY_CLIENT_ID, ""),
        "weather_location": opts.get(CONF_WEATHER_LOCATION, ""),
        "web_search": bool(opts.get(CONF_WEB_SEARCH)),
        "assistant_name": opts.get(CONF_ASSISTANT_NAME, "Beep Boop"),
        "style": opts.get(CONF_STYLE, "friendly and concise"),
        "home_notes": opts.get(CONF_HOME_NOTES, ""),
        "language": opts.get(CONF_LANGUAGE, ""),
        "stt_elevenlabs": bool(opts.get(CONF_ELEVENLABS_API_KEY)),
        "tts_elevenlabs": bool(
            opts.get(CONF_ELEVENLABS_API_KEY) and opts.get(CONF_ELEVENLABS_VOICE_ID)
        ),
    }


async def _groq_chat(hass: HomeAssistant, opts: dict, messages: list, model: str):
    session = async_get_clientsession(hass)
    body: dict = {"model": model, "messages": messages}
    if "gpt-oss" in model:
        body["reasoning_effort"] = "low"
        if opts.get(CONF_WEB_SEARCH):
            body["tools"] = [{"type": "browser_search"}]
    return await session.post(
        GROQ_CHAT_URL,
        headers={
            "Authorization": f"Bearer {opts[CONF_GROQ_API_KEY]}",
            "Content-Type": "application/json",
        },
        json=body,
    )


async def async_setup(hass: HomeAssistant) -> None:
    """Register websocket commands."""
    if hass.data.get(f"{DOMAIN}_ws_registered"):
        return
    hass.data[f"{DOMAIN}_ws_registered"] = True

    websocket_api.async_register_command(hass, websocket_get_state)
    websocket_api.async_register_command(hass, websocket_chat)
    websocket_api.async_register_command(hass, websocket_stt)
    websocket_api.async_register_command(hass, websocket_tts)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/get_state"})
@callback
def websocket_get_state(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Return the panel's public configuration."""
    connection.send_result(msg["id"], _public_state(hass))


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/chat",
        vol.Required("messages"): list,
        vol.Optional("model"): str,
    }
)
@websocket_api.async_response
async def websocket_chat(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Proxy a chat completion to Groq using the stored API key."""
    opts = _options(hass)
    if not opts.get(CONF_GROQ_API_KEY):
        connection.send_error(
            msg["id"],
            "not_configured",
            "Beep Boop isn't configured yet — add a Groq API key in "
            "Settings → Devices & Services → Beep Boop → Configure.",
        )
        return
    messages = msg["messages"]
    model = msg.get("model") or opts.get(CONF_MODEL) or DEFAULT_MODEL

    try:
        response = await _groq_chat(hass, opts, messages, model)
        if (
            not response.ok
            and response.status not in (401, 403)
            and model != FALLBACK_MODEL
        ):
            response = await _groq_chat(hass, opts, messages, FALLBACK_MODEL)
        if not response.ok:
            detail = ""
            try:
                detail = (await response.json()).get("error", {}).get("message", "")
            except Exception:
                detail = ""
            hint = (
                " (Groq's free tier is busy — try again in a minute)"
                if any(
                    s in detail.lower()
                    for s in ("rate", "limit", "overload", "capacity")
                )
                else ""
            )
            connection.send_error(
                msg["id"],
                "groq_error",
                f"Groq request failed ({response.status}): {detail or 'unknown error'}{hint}",
            )
            return
        payload = await response.json()
    except Exception as err:
        _LOGGER.exception("Beep Boop chat request failed")
        connection.send_error(msg["id"], "request_failed", str(err))
        return
    content = payload.get("choices", [{}])[0].get("message", {}).get("content")
    connection.send_result(msg["id"], {"content": content or ""})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/stt",
        vol.Required("audio"): str,
        vol.Optional("mime", default="audio/webm"): str,
    }
)
@websocket_api.async_response
async def websocket_stt(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Transcribe audio via ElevenLabs or Groq Whisper."""
    opts = _options(hass)
    audio_b64 = msg["audio"]
    if "," in audio_b64:
        audio_b64 = audio_b64.split(",", 1)[1]
    try:
        audio_bytes = base64.b64decode(audio_b64)
    except Exception:
        connection.send_error(msg["id"], "invalid_audio", "Audio payload is not valid base64.")
        return
    mime = msg["mime"]
    extension = (
        "m4a"
        if "mp4" in mime or "m4a" in mime
        else ("ogg" if "ogg" in mime else "webm")
    )

    session = async_get_clientsession(hass)
    try:
        eleven_key = opts.get(CONF_ELEVENLABS_API_KEY)
        if eleven_key:
            response = await session.post(
                ELEVENLABS_STT_URL,
                headers={"xi-api-key": eleven_key},
                data={"model_id": "scribe_v1"},
                files={"file": (f"recording.{extension}", audio_bytes, mime)},
            )
        elif opts.get(CONF_GROQ_API_KEY):
            response = await session.post(
                GROQ_STT_URL,
                headers={"Authorization": f"Bearer {opts[CONF_GROQ_API_KEY]}"},
                data={"model": GROQ_STT_MODEL},
                files={"file": (f"recording.{extension}", audio_bytes, mime)},
            )
        else:
            connection.send_error(
                msg["id"],
                "not_configured",
                "No speech-to-text key configured — add a Groq API key in the integration options.",
            )
            return
        if not response.ok:
            detail = ""
            try:
                detail = (await response.text())[:200]
            except Exception:
                pass
            connection.send_error(
                msg["id"], "stt_error", f"Speech-to-text failed ({response.status}): {detail}"
            )
            return
        data = await response.json()
    except Exception as err:
        _LOGGER.exception("Beep Boop STT request failed")
        connection.send_error(msg["id"], "request_failed", str(err))
        return
    connection.send_result(msg["id"], {"text": (data.get("text") or "").strip()})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/tts",
        vol.Required("text"): str,
    }
)
@websocket_api.async_response
async def websocket_tts(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Synthesize speech via ElevenLabs using stored credentials."""
    opts = _options(hass)
    api_key = opts.get(CONF_ELEVENLABS_API_KEY)
    voice_id = opts.get(CONF_ELEVENLABS_VOICE_ID)
    if not (api_key and voice_id):
        connection.send_error(msg["id"], "not_configured", "ElevenLabs TTS is not configured.")
        return
    session = async_get_clientsession(hass)
    try:
        response = await session.post(
            f"{ELEVENLABS_TTS_URL}/{voice_id}",
            headers={
                "xi-api-key": api_key,
                "Content-Type": "application/json",
                "Accept": "audio/mpeg",
            },
            json={
                "text": msg["text"],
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
            connection.send_error(
                msg["id"], "tts_error", f"ElevenLabs TTS failed ({response.status}): {detail}"
            )
            return
        audio = await response.read()
    except Exception as err:
        _LOGGER.exception("Beep Boop TTS request failed")
        connection.send_error(msg["id"], "request_failed", str(err))
        return
    connection.send_result(
        msg["id"], {"audio": base64.b64encode(audio).decode("ascii")}
    )
