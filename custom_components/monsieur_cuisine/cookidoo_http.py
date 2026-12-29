"""Empfangs-Adresse für den Cookidoo-Sitzungs-Cookie.

Cookidoo (Thermomix-Rezeptportal) hat keinen einfachen Passwort-Login wie
Lidl/Tecpal, sondern einen vollen OAuth2/OIDC-Flow über einen externen
Anbieter (Keycloak-artiges System von Vorwerk). Eine vollautomatische,
wartungsfreie Anmeldung ist damit nicht realistisch nachzubauen, ohne
dauerhaft einen Browser mitlaufen zu lassen.

Pragmatischer Weg: Der Browser-Helfer (``browser-helper/``) liest nach einem
Cookidoo-Login die Sitzungs-Cookies direkt aus dem Browser (das kann nur eine
Erweiterung, kein normales Webseiten-JavaScript) und schickt sie hierher.
Die Integration hängt den Cookie dann bei jedem Cookidoo-Abruf an.

Da diese Adresse ohne HA-Anmeldung erreichbar sein muss (der Helfer hat kein
HA-Token), ist sie zusätzlich durch ein zufälliges, pro Eintrag erzeugtes
Token im Pfad abgesichert – ohne das kann niemand einen falschen Cookie
unterschieben.
"""
from __future__ import annotations

import hmac
import logging

from aiohttp import web

from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .const import (
    CONF_COOKIDOO_COOKIE,
    CONF_COOKIDOO_COOKIE_UPDATED,
    CONF_COOKIDOO_TOKEN,
    COOKIDOO_COOKIE_PATH,
    DATA_COOKIDOO_VIEW_REGISTERED,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)

# Cookie-Strings können lang werden (mehrere Sitzungs-/CSRF-Cookies), aber
# nicht beliebig – das begrenzt Missbrauch über diese offene Adresse.
_MAX_COOKIE_LEN = 8192


def ensure_cookidoo_view(hass: HomeAssistant) -> None:
    """Empfangs-Adresse für den Cookidoo-Cookie registrieren (einmalig)."""
    data = hass.data.setdefault(DOMAIN, {})
    if data.get(DATA_COOKIDOO_VIEW_REGISTERED):
        return
    hass.http.register_view(McCookidooCookieView())
    data[DATA_COOKIDOO_VIEW_REGISTERED] = True


class McCookidooCookieView(HomeAssistantView):
    """Nimmt den Cookidoo-Sitzungs-Cookie vom Browser-Helfer entgegen."""

    url = f"{COOKIDOO_COOKIE_PATH}/{{entry_id}}/{{token}}"
    name = f"api:{DOMAIN}:cookidoo_cookie"
    requires_auth = False  # wird vom Browser-Add-on ohne HA-Token aufgerufen

    async def post(self, request: web.Request, entry_id: str, token: str) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        entry = hass.config_entries.async_get_entry(entry_id)
        if entry is None or entry.domain != DOMAIN:
            return web.json_response({"error": "unknown_entry"}, status=404)

        expected = entry.data.get(CONF_COOKIDOO_TOKEN)
        if not expected or not hmac.compare_digest(str(token), str(expected)):
            _LOGGER.warning("Cookidoo-Cookie: ungültiges Token für Eintrag %s", entry_id)
            return web.json_response({"error": "invalid_token"}, status=403)

        try:
            payload = await request.json()
        except Exception:  # noqa: BLE001
            return web.json_response({"error": "invalid_json"}, status=400)

        cookie = payload.get("cookie")
        if not cookie or not isinstance(cookie, str):
            return web.json_response({"error": "missing_cookie"}, status=400)
        if len(cookie) > _MAX_COOKIE_LEN:
            return web.json_response({"error": "cookie_too_long"}, status=400)

        hass.config_entries.async_update_entry(
            entry,
            options={
                **entry.options,
                CONF_COOKIDOO_COOKIE: cookie,
                CONF_COOKIDOO_COOKIE_UPDATED: dt_util.utcnow().isoformat(),
            },
        )
        _LOGGER.debug(
            "Cookidoo-Cookie aktualisiert (Eintrag %s, Länge=%d)", entry_id, len(cookie)
        )
        return web.json_response({"ok": True})
