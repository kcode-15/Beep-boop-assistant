# Beep Boop

Beep Boop is a full-screen voice assistant **app** for Home Assistant — like ESPHome Builder, it installs as a real integration and adds its own panel to your sidebar automatically. Hold the mic or card to speak, or type a question. Beep Boop chats through Groq, speaks answers aloud, controls your Home Assistant devices, and can call Home Assistant services.

## What it can do

- **Voice + text chat** — Groq GPT-OSS models, with optional web search for current events
- **Speech-to-text** — Groq Whisper (or ElevenLabs Scribe) through the integration — no API key ever touches the browser
- **Text-to-speech** — browser speech, Google Translate voices, StreamElements, or ElevenLabs (key stays server-side)
- **Home control** — lights, switches, fans, media players, climate, locks (with confirmation), scenes, scripts, timers, todos, vacuums, counters, input helpers, buttons, and more
- **HA Assist bridge** — delegates to your Home Assistant Assist agent for calendars, todo apps, and every integration Assist supports
- **Memory** — remembers facts you tell it across sessions; managed in the panel settings
- **Spotify** — play, pause, skip, queue, volume, and a now-playing view (PKCE browser auth, Premium required for playback control)
- **Live context** — real date/time, weather for your home city (Open-Meteo), and live sports scores (NBA, NBL, NHL, NFL, MLB, Premier League via ESPN)
- **Pictures** — "what does the Eiffel Tower look like" pulls a Wikipedia image into the chat
- **Navigation** — "take me to the kitchen dashboard" routes the UI
- **Notifications** — "send me a notification" (always asks first)

## Install

1. Add this repository to HACS as a custom **Integration** repository.
2. Install **Beep Boop** and reload Home Assistant.
3. Go to **Settings → Devices & Services → Add Integration → Beep Boop** and submit.
4. Click **Configure** on the Beep Boop entry and fill in the options:
   - **Groq API key** — free at [console.groq.com](https://console.groq.com). Powers chat and speech-to-text.
   - **Model ID** — default `openai/gpt-oss-120b` (Groq's strongest free model); `openai/gpt-oss-20b` is the faster fallback.
   - Everything else is optional: ElevenLabs key/voice for premium TTS+STT, Spotify Client ID, home city for weather, web search toggle, assistant name/style/notes/language.
5. Open **Beep Boop** in the sidebar — it takes over the full screen. If it isn't configured yet, the panel links you straight to the options page.

API keys are stored in the integration's config entry on your Home Assistant server — they are never exposed to the browser.

## Notes

- Groq's free tier is roughly 100 requests/day and ~200k tokens/day; each question sends several thousand tokens of context, so expect a few dozen questions per day.
- Spotify playback control requires Spotify Premium. Create a free app at [developer.spotify.com/dashboard](https://developer.spotify.com/dashboard) and add your HA URL (e.g. `https://homeassistant.local:8123/beep-boop`) as a Redirect URI.
- The panel registers at `/beep-boop`. The fullscreen toggle button (or Esc) exits the takeover; it persists per browser.
- The legacy Lovelace card (`home-assistant-ai-assistant-card.js`) remains in the repo for anyone still using the frontend-card version — it works standalone with keys entered in the card wizard.
