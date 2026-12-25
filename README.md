# Beep Boop

Beep Boop is a full-dashboard Lovelace voice assistant with a matte-black screen, soft blue eyes, clock/date header, and microphone control inspired by the supplied Alexa-replacement screenshot. Hold the card or microphone to speak, or type a question. Beep Boop sends the request to a Groq model, speaks and displays the answer, and can call Home Assistant services.

For the best experience, add Beep Boop to a **panel** dashboard view (Settings → Dashboards → Add Dashboard → view type: Panel) so it fills the entire screen edge-to-edge. You can also enable **Full screen mode** in the setup wizard to remove the card border radius.

The setup wizard's review step also offers a **Create fullscreen dashboard** button: it adds a dedicated "Beep Boop" dashboard (with a panel view) to your sidebar and opens it — one click, no YAML needed. Dashboard creation requires an admin user. The fullscreen toggle button in the card's top bar does the same takeover on any dashboard.

## Install

1. Add this repository to HACS as a custom **Dashboard** repository.
2. Install **Beep Boop** and reload the browser.
3. Add a **Beep Boop** card to a dashboard tab. The first launch takes you through a three-step setup wizard if the card is not configured yet.
4. Enter a Groq API key (free at console.groq.com) and model ID. The default `openai/gpt-oss-120b` is Groq's strongest free model; `openai/gpt-oss-20b` is the faster fallback. One Groq key powers both chat and speech-to-text. Free tier limits apply (roughly 100 requests/day).
5. Answer the personalization questions, review the generated Markdown, and save.

HACS cannot launch a frontend-card wizard during installation, so setup starts the first time the card is launched. Select **Settings** on the card any time to run the wizard again.

## Use

- Press and hold the card background or microphone button to record; release to send the recognized speech.
- Type into the question box when voice recognition is unavailable or not preferred.
- Replies appear on screen and are spoken using ElevenLabs text-to-speech, Google Translate TTS accents, or the browser's built-in speech synthesis.
- Spotify integration: enter a Spotify Client ID in the setup wizard, register the shown Redirect URI in your Spotify app settings, then connect via the music note button. Ask Beep Boop to play songs, artists, albums, or playlists, or use "skip", "pause", "resume". A now-playing card shows album art, track info, progress, and transport controls. Playback control requires Spotify Premium. You can also queue tracks and set volume by voice.
- **Memory**: Beep Boop remembers facts you share ("my favorite band is X", "remember that I like dark humor") across sessions. Memories live in browser local storage — view and delete them in Settings → Personalization, or say "forget that" out loud.
- **Weather**: enter your home city in the setup wizard and Beep Boop gets live weather (via Open-Meteo, no key needed) injected into every answer.
- **Context**: the card sends recent conversation history (last 20 messages), the current date/time, now-playing track, weather, and memories to the model so answers stay coherent.
- **HA Assist bridge**: when your Home Assistant has a conversation agent configured, Beep Boop can delegate requests to it — unlocking every integration Assist knows about (calendars, todo apps, etc.).
- **Navigate & images**: ask it to open a dashboard page ("take me to the kitchen view") or show pictures ("what does the Eiffel Tower look like" — pulls from Wikipedia).
- **Live scores**: say "put on the NBA game" or "what's the NBL score" and Beep Boop pulls the live scoreboard from ESPN and shows a score card — supports NBA, NBL, NHL, NFL, MLB, and the Premier League.
- **Web search**: enable it in the setup wizard to give GPT-OSS models Groq's built-in browser search for current events and live facts.
- **More devices**: timers, todo lists, vacuums, counters, input helpers (text/number/select/datetime), buttons, updates, and notifications can all be controlled — notifications and update installs always ask for confirmation first.
- Routine light, switch, fan, media, timer, todo, vacuum, and input-boolean controls can run without another prompt. Locks, covers, alarms, scripts, climate controls, scenes, and all other services require confirmation.
- Service calls are limited to supported domains, existing entities, and services Home Assistant exposes.

Speech recognition requires a secure context (HTTPS). If you access Home Assistant over plain HTTP, voice input will be unavailable and the card falls back to text input. To enable voice, set up HTTPS (e.g. via Let's Encrypt, Nabu Casa, or a reverse proxy with a valid certificate).

Voice providers are configurable in the setup wizard:

- **Speech-to-text**: ElevenLabs Scribe (if an ElevenLabs API key is set), Groq Whisper `whisper-large-v3-turbo` (if a free Groq API key is set — get one at console.groq.com), or the browser's built-in speech recognition as fallback.
- **Text-to-speech**: pick a voice in the wizard — "ElevenLabs" uses your ElevenLabs voice ID, the "Google" options use the free Google Translate TTS service with no key needed (English text spoken with US, British, French, German, Japanese, and other accents), or "Browser default" uses built-in speech synthesis.

Get ElevenLabs keys and voice IDs from [elevenlabs.io](https://elevenlabs.io). All voice processing happens in your browser via direct API calls to the respective services.

## Privacy and credentials

This is a browser-only HACS card; it does not include a Home Assistant backend. The Groq key and generated personalization Markdown are saved in the dashboard card configuration when entered in the dashboard editor, and in browser local storage when changed through the card's **Settings** screen. Use a dedicated Groq key. Requests send the question, personalization answers, and up to 250 supported entity IDs, names, and current states to Groq. Browser speech recognition may also use your browser vendor's speech service. Do not include sensitive details in the personalization answers.

## Troubleshooting

- If microphone access is unavailable, use the text input.
- If Groq reports an invalid model, enter another model ID currently offered by Groq (e.g. `openai/gpt-oss-120b` or `openai/gpt-oss-20b`).
- If a service call fails, check that the entity and service are available in Home Assistant and that the card's user can control the entity.
