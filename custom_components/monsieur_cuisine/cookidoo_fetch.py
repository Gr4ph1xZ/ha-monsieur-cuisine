"""Cookidoo-Cookie an passende Anfragen anhängen.

Cookidoo liefert sein Rezept-HTML mit demselben schema.org/Recipe-JSON-LD wie
Chefkoch (siehe ``mcbridge.sources``) – es fehlt nur die Anmeldung. Der
Browser-Helfer hinterlegt dafür einen Sitzungs-Cookie (siehe
``cookidoo_http.py``); diese Datei hängt ihn bei einem Abruf einer
Cookidoo-Adresse als ``Cookie``-Header an, genau wie es ein Browser täte.
"""
from __future__ import annotations

from urllib.parse import urlsplit

from homeassistant.core import HomeAssistant

from .const import CONF_COOKIDOO_COOKIE, COOKIDOO_HOSTS, DOMAIN


def is_cookidoo_url(url: str) -> bool:
    """Ist ``url`` eine Cookidoo-Adresse (auch Unterdomains wie www.)?"""
    host = (urlsplit(url).hostname or "").lower()
    return any(host == h or host.endswith(f".{h}") for h in COOKIDOO_HOSTS)


def cookidoo_headers_for_url(hass: HomeAssistant, url: str) -> dict[str, str]:
    """``Cookie``-Header für ``url``, falls Cookidoo-Adresse mit hinterlegtem
    Cookie – sonst ein leeres dict (kein Fehler, einfach kein Zusatz-Header).

    Der Cookie liegt in den *Options* des Config-Eintrags, nicht im
    Laufzeit-``hass.data`` – siehe ``cookidoo_http.McCookidooCookieView``.
    """
    if not is_cookidoo_url(url):
        return {}
    for entry in hass.config_entries.async_entries(DOMAIN):
        if cookie := entry.options.get(CONF_COOKIDOO_COOKIE):
            return {"Cookie": cookie}
    return {}
