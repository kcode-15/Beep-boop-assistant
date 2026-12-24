# Home Assistant AI Assistant Card

A full-dashboard Lovelace voice assistant with a matte-black screen, soft blue eyes, clock/date header, and microphone control inspired by the supplied Alexa-replacement screenshot. Hold the card or microphone to speak, or type a question. The assistant sends the request to an OpenRouter model, speaks and displays the answer, and can call Home Assistant services.

## Install

1. Add this repository to HACS as a custom **Dashboard** repository.
2. Install **Home Assistant AI Assistant Card** and reload the browser.
3. Add a **Home Assistant AI Assistant** card to a dashboard tab. The first launch takes you through a three-step setup wizard if the card is not configured yet.
4. Enter an OpenRouter API key and model ID. The default `openrouter/free` routes to a currently available free model; free model availability and limits are controlled by OpenRouter.
5. Answer the personalization questions, review the generated Markdown, and save.

HACS cannot launch a frontend-card wizard during installation, so setup starts the first time the card is launched. Select **Settings** on the card any time to run the wizard again.

## Use

- Press and hold the card background or microphone button to record; release to send the recognized speech.
- Type into the question box when voice recognition is unavailable or not preferred.
- Replies appear on screen and are spoken using the browser's speech synthesis.
- Routine light, switch, fan, media, and input-boolean controls can run without another prompt. Locks, covers, alarms, scripts, climate controls, scenes, and all other services require confirmation.
- Service calls are limited to supported domains, existing entities, and services Home Assistant exposes.

Speech recognition depends on browser support and microphone permission. Use a secure Home Assistant connection (HTTPS) for microphone access.

## Privacy and credentials

This is a browser-only HACS card; it does not include a Home Assistant backend. The OpenRouter key and generated personalization Markdown are saved in the dashboard card configuration when entered in the dashboard editor, and in browser local storage when changed through the card's **Settings** screen. Use a dedicated OpenRouter key with a spending limit. Requests send the question, personalization answers, and up to 250 supported entity IDs, names, and current states to OpenRouter. Browser speech recognition may also use your browser vendor's speech service. Do not include sensitive details in the personalization answers.

## Troubleshooting

- If microphone access is unavailable, use the text input.
- If OpenRouter reports an invalid model, enter another free model ID currently offered by OpenRouter.
- If a service call fails, check that the entity and service are available in Home Assistant and that the card's user can control the entity.
