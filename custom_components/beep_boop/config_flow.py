"""Config flow for Beep Boop."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    OptionsFlow,
)

try:
    from homeassistant.config_entries import ConfigFlowResult
except ImportError:  # HA < 2024.12
    from homeassistant.flow_manager import FlowResult as ConfigFlowResult
from homeassistant.core import callback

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
    DEFAULT_TTS_VOICE,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)


def _options_schema(defaults: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Optional(CONF_GROQ_API_KEY, default=defaults.get(CONF_GROQ_API_KEY, "")): str,
            vol.Optional(CONF_MODEL, default=defaults.get(CONF_MODEL, DEFAULT_MODEL)): str,
            vol.Optional(CONF_TTS_VOICE, default=defaults.get(CONF_TTS_VOICE, DEFAULT_TTS_VOICE)): str,
            vol.Optional(CONF_ELEVENLABS_API_KEY, default=defaults.get(CONF_ELEVENLABS_API_KEY, "")): str,
            vol.Optional(CONF_ELEVENLABS_VOICE_ID, default=defaults.get(CONF_ELEVENLABS_VOICE_ID, "")): str,
            vol.Optional(CONF_SPOTIFY_CLIENT_ID, default=defaults.get(CONF_SPOTIFY_CLIENT_ID, "")): str,
            vol.Optional(CONF_WEATHER_LOCATION, default=defaults.get(CONF_WEATHER_LOCATION, "")): str,
            vol.Optional(CONF_WEB_SEARCH, default=defaults.get(CONF_WEB_SEARCH, False)): bool,
            vol.Optional(CONF_ASSISTANT_NAME, default=defaults.get(CONF_ASSISTANT_NAME, "Beep Boop")): str,
            vol.Optional(CONF_STYLE, default=defaults.get(CONF_STYLE, "friendly and concise")): str,
            vol.Optional(CONF_HOME_NOTES, default=defaults.get(CONF_HOME_NOTES, "")): str,
            vol.Optional(CONF_LANGUAGE, default=defaults.get(CONF_LANGUAGE, "")): str,
        }
    )


class BeepBoopConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Beep Boop."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Create the config entry; all settings live in the options flow."""
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title="Beep Boop", data={})

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> BeepBoopOptionsFlow:
        """Get the options flow for this handler."""
        return BeepBoopOptionsFlow()


class BeepBoopOptionsFlow(OptionsFlow):
    """Handle Beep Boop options."""

    def __init__(self) -> None:
        """Initialize options flow."""
        self._defaults: dict[str, Any] = {}

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage the options."""
        entry = getattr(self, "config_entry", None) or self._config_entry
        self._defaults = {**entry.options}

        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        return self.async_show_form(
            step_id="init", data_schema=_options_schema(self._defaults)
        )
