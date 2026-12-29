"""Dashboard-Karte „Meine Rezepte“ mit der Integration ausliefern."""
from __future__ import annotations

from pathlib import Path

from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant
from homeassistant.loader import async_get_integration

from .const import CARD_FILE, CARD_URL, DATA_CARD_REGISTERED, DOMAIN


async def async_ensure_card(hass: HomeAssistant) -> None:
    """Datei bereitstellen und in die Oberfläche laden (einmalig)."""
    data = hass.data.setdefault(DOMAIN, {})
    if data.get(DATA_CARD_REGISTERED):
        return
    data[DATA_CARD_REGISTERED] = True
    path = Path(__file__).parent / "www" / CARD_FILE
    await hass.http.async_register_static_paths([StaticPathConfig(CARD_URL, str(path), True)])
    if "frontend" in hass.config.components:
        from homeassistant.components.frontend import add_extra_js_url

        # Versionsnummer in der Adresse, damit Updates nicht im Zwischenspeicher hängen
        version = (await async_get_integration(hass, DOMAIN)).version
        add_extra_js_url(hass, f"{CARD_URL}?v={version}")
