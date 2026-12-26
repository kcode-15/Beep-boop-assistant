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

### Cards

Ask and a card pops up above the chat feed — swipe between them:

| Card | Say things like | Shows |
|---|---|---|
| Weather | "what's the weather", "weather in Paris" | Current conditions, feels-like, 3-day forecast (Open-Meteo, °C/°F aware) |
| Scores | "how are the Lakers doing" | Live/final scoreboard for NBA, NBL, NHL, NFL, MLB, EPL (ESPN) |
| Recipe | "recipe for chicken parm" | Scraped recipe: photo, time, servings, rating, ingredients, steps |
| Now Playing | "what's playing" | Spotify track art, progress bar, device |
| Todo / Shopping | "what's on the shopping list" | Items from your HA `todo.*` lists, done state |
| Energy / Solar | "how's the solar" | Live solar/power/energy sensor readings |
| Timers | "what timers are running" | Active/finished `timer.*` entities |
| News | "any news" | Top headlines from BBC + Guardian |
| Home status | "what's happening at home" | Lights on, climate, locks, playing media, alarms |
| Distance / ETA | "how far is Sydney" | Geocoded route distance + drive time (OSRM) |
| Currency | "100 USD to AUD" | Live conversion (Frankfurter/ECB rates) |
| QR code | "QR code for my wifi" | Scannable QR of any text/link |
| Workout | "how do I do a burpee" | Exercise info from the wger database |
| Fact | "tell me about the Great Barrier Reef" | Wikipedia summary + image |
| Rock Paper Scissors | "let's play rock paper scissors" | Clickable buttons, plays a round |

## Install as an app (recommended)

Beep Boop is a Home Assistant **app** (like ESPHome Builder) — it runs as a small container and adds itself to your sidebar automatically.

1. Make sure the Docker image has been built: push to `main` triggers a GitHub Action that publishes `ghcr.io/kcode-15/beep-boop-app:latest` (amd64 + arm64). The GHCR package must be set to **public** in GitHub → Packages, or Supervisor can't pull it.
2. In Home Assistant: **Settings → Apps → ⋮ → Repositories → Add repository** → enter `https://github.com/kcode-15/Beep-boop-assistant` → **Beep Boop** appears → **Install**.
3. Open **Beep Boop** in the sidebar — it takes over the full screen.
4. Click the app's **Configuration** tab (Settings → Apps → Beep Boop) and set:
   - **Groq API key** — free at [console.groq.com](https://console.groq.com). Powers chat and speech-to-text.
   - **Model ID** — default `openai/gpt-oss-120b`; `openai/gpt-oss-20b` is the faster fallback.
   - Optional: ElevenLabs key/voice ID, Spotify Client ID, home city for weather, web search toggle, assistant name/style/notes/language.

API keys live inside the app container — they are never exposed to the browser. The app talks to Home Assistant through the ingress iframe, so entities, services, calendars, and navigation all work natively.

## Install as an integration (alternative)

The repo also contains a `custom_components/beep_boop` integration that provides the same panel without Docker. Add the repo to HACS as a custom **Integration**, install, then **Settings → Devices & Services → Add Integration → Beep Boop → Configure**.

## Notes

- Groq's free tier is roughly 100 requests/day and ~200k tokens/day; each question sends several thousand tokens of context, so expect a few dozen questions per day.
- Spotify playback control requires Spotify Premium. Create a free app at [developer.spotify.com/dashboard](https://developer.spotify.com/dashboard) and add your HA URL (e.g. `https://homeassistant.local:8123/beep-boop`) as a Redirect URI.
- **Spotify without the app** — Beep Boop's Spotify commands need a "Connect" device to play through, but that device doesn't have to be the official Spotify app. On macOS, `brew install go-librespot` installs a lightweight (~17 MB) open-source Connect receiver; run it once, log in via the browser link it prints, and your Mac appears in Beep Boop's Music tab device picker as a speaker using your normal audio output. Other options: `spotifyd` on Linux, `Raspotify` on Raspberry Pi, or any speaker/TV with Spotify Connect built in.
- The panel registers at `/beep-boop`. The fullscreen toggle button (or Esc) exits the takeover; it persists per browser.
- The legacy Lovelace card (`home-assistant-ai-assistant-card.js`) remains in the repo for anyone still using the frontend-card version — it works standalone with keys entered in the card wizard.
