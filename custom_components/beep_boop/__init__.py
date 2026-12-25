"""The Beep Boop integration."""

from __future__ import annotations

from pathlib import Path

from homeassistant.components import frontend
from homeassistant.components.http import StaticPathConfig
from homeassistant.components.panel_custom import async_register_panel
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType

from .const import APP_VERSION, DOMAIN, PANEL_ELEMENT, PANEL_URL_PATH

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

WWW_DIR = Path(__file__).parent / "www"
STATIC_URL = f"/{DOMAIN}"
APP_JS_URL = f"{STATIC_URL}/app.js?v={APP_VERSION}"


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up Beep Boop: serve the panel app and register the sidebar panel."""
    await hass.http.async_register_static_paths(
        [StaticPathConfig(f"{STATIC_URL}/app.js", str(WWW_DIR / "app.js"), False)]
    )

    await async_register_panel(
        hass,
        frontend_url_path=PANEL_URL_PATH,
        webcomponent_name=PANEL_ELEMENT,
        sidebar_title="Beep Boop",
        sidebar_icon="mdi:robot-happy",
        module_url=APP_JS_URL,
        require_admin=False,
    )

    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Beep Boop from a config entry."""
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = entry

    from . import api

    await api.async_setup(hass)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    hass.data[DOMAIN].pop(entry.entry_id, None)
    return True
