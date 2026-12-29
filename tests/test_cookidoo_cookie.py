"""Cookidoo-Cookie: Empfangs-Adresse und Zuordnung beim Abruf.

Cookidoo hat keinen einfachen Passwort-Login (siehe cookidoo_http.py/
cookidoo_fetch.py), daher hinterlegt der Browser-Helfer einen
Sitzungs-Cookie über eine eigene, per Zufalls-Token abgesicherte
Empfangs-Adresse. Diese Tests prüfen HA-frei:
  - nur ein gültiges Token wird angenommen,
  - der Cookie landet in den Options des richtigen Config-Eintrags,
  - cookidoo_fetch erkennt Cookidoo-Adressen (auch Subdomains) und hängt den
    hinterlegten Cookie nur dort an.
"""
import asyncio
import datetime as dt
import sys
import types
from pathlib import Path

import pytest

COMPONENT = Path(__file__).resolve().parents[1] / "custom_components" / "monsieur_cuisine"


def _stub(name, **attrs):
    mod = types.ModuleType(name)
    for k, v in attrs.items():
        setattr(mod, k, v)
    sys.modules[name] = mod
    return mod


class JsonResponse:
    """Ersatz für aiohttp.web.json_response – merkt sich nur Daten/Status."""

    def __init__(self, data, status=200):
        self.data = data
        self.status = status


def _json_response(data, status=200):
    return JsonResponse(data, status=status)


class Request:
    def __init__(self, hass, json_payload=None, json_error=False):
        self.app = {"hass": hass}
        self._json_payload = json_payload
        self._json_error = json_error

    async def json(self):
        if self._json_error:
            raise ValueError("ungültiges JSON")
        return self._json_payload


class FakeEntry:
    def __init__(self, entry_id, domain="monsieur_cuisine", data=None, options=None):
        self.entry_id = entry_id
        self.domain = domain
        self.data = data or {}
        self.options = options or {}


class FakeConfigEntries:
    def __init__(self, entries):
        self._entries = {e.entry_id: e for e in entries}

    def async_get_entry(self, entry_id):
        return self._entries.get(entry_id)

    def async_update_entry(self, entry, options=None, data=None):
        if options is not None:
            entry.options = options
        if data is not None:
            entry.data = data

    def async_entries(self, domain):
        return [e for e in self._entries.values() if e.domain == domain]


class FakeHass:
    def __init__(self, entries):
        self.config_entries = FakeConfigEntries(entries)
        self.data = {}


def _load_module(filename: str, extra_stubs: dict | None = None):
    if str(COMPONENT) not in sys.path:
        sys.path.append(str(COMPONENT))

    web = _stub("aiohttp.web", Response=object, json_response=_json_response)
    _stub("aiohttp", web=web)
    _stub("homeassistant")
    _stub("homeassistant.components")
    _stub("homeassistant.components.http",
          HomeAssistantView=type("HomeAssistantView", (), {}))
    _stub("homeassistant.core", HomeAssistant=object)
    _stub("homeassistant.util")
    _stub("homeassistant.util.dt",
          utcnow=lambda: dt.datetime(2026, 12, 29, 12, 0, 0))

    const_ns = {}
    exec(compile((COMPONENT / "const.py").read_text(), "const.py", "exec"), const_ns)
    pkg = types.ModuleType("mcpkg")
    pkg.__path__ = []
    sys.modules["mcpkg"] = pkg
    _stub("mcpkg.const", **{k: v for k, v in const_ns.items() if not k.startswith("__")})

    source = (COMPONENT / filename).read_text().replace(
        "from .const import", "from mcpkg.const import")
    ns = {}
    exec(compile(source, filename, "exec"), ns)
    return ns, const_ns


HTTP_NS, CONST = _load_module("cookidoo_http.py")
FETCH_NS, _ = _load_module("cookidoo_fetch.py")


# --- cookidoo_http: Empfangs-Adresse --------------------------------------

def _post(entry, token, hass=None, payload=None, json_error=False):
    view = HTTP_NS["McCookidooCookieView"]()
    hass = hass if hass is not None else FakeHass([entry])
    request = Request(hass, json_payload=payload, json_error=json_error)
    return asyncio.run(view.post(request, entry.entry_id, token))


def test_gueltiges_token_speichert_cookie_in_options():
    entry = FakeEntry("e1", data={CONST["CONF_COOKIDOO_TOKEN"]: "geheim123"})
    resp = _post(entry, "geheim123", payload={"cookie": "v-authenticated=abc"})
    assert resp.status == 200
    assert entry.options[CONST["CONF_COOKIDOO_COOKIE"]] == "v-authenticated=abc"
    assert CONST["CONF_COOKIDOO_COOKIE_UPDATED"] in entry.options


def test_falsches_token_wird_abgelehnt():
    entry = FakeEntry("e1", data={CONST["CONF_COOKIDOO_TOKEN"]: "geheim123"})
    resp = _post(entry, "falsch", payload={"cookie": "x=y"})
    assert resp.status == 403
    assert CONST["CONF_COOKIDOO_COOKIE"] not in entry.options


def test_unbekannter_eintrag_gibt_404():
    entry = FakeEntry("e1", data={CONST["CONF_COOKIDOO_TOKEN"]: "geheim123"})
    hass = FakeHass([entry])
    view = HTTP_NS["McCookidooCookieView"]()
    resp = asyncio.run(view.post(Request(hass, json_payload={"cookie": "x=y"}),
                                  "anderer-eintrag", "geheim123"))
    assert resp.status == 404


def test_fehlender_cookie_gibt_400():
    entry = FakeEntry("e1", data={CONST["CONF_COOKIDOO_TOKEN"]: "geheim123"})
    resp = _post(entry, "geheim123", payload={})
    assert resp.status == 400


def test_ungueltiges_json_gibt_400():
    entry = FakeEntry("e1", data={CONST["CONF_COOKIDOO_TOKEN"]: "geheim123"})
    resp = _post(entry, "geheim123", json_error=True)
    assert resp.status == 400


def test_zu_langer_cookie_gibt_400():
    entry = FakeEntry("e1", data={CONST["CONF_COOKIDOO_TOKEN"]: "geheim123"})
    resp = _post(entry, "geheim123", payload={"cookie": "a" * 9000})
    assert resp.status == 400


# --- cookidoo_fetch: Zuordnung beim Abruf ---------------------------------

@pytest.mark.parametrize("url,expected", [
    ("https://cookidoo.de/recipes/recipe/de-DE/r903753", True),
    ("https://www.cookidoo.de/foundation/de-DE/explore", True),
    ("https://chefkoch.de/rezepte/123", False),
    ("https://evilcookidoo.de/foo", False),
    ("not a url", False),
])
def test_is_cookidoo_url(url, expected):
    assert FETCH_NS["is_cookidoo_url"](url) == expected


def test_cookidoo_headers_liefert_cookie_wenn_hinterlegt():
    entry = FakeEntry("e1", options={CONST["CONF_COOKIDOO_COOKIE"]: "v-authenticated=abc"})
    hass = FakeHass([entry])
    headers = FETCH_NS["cookidoo_headers_for_url"](
        hass, "https://cookidoo.de/recipes/recipe/de-DE/r903753")
    assert headers == {"Cookie": "v-authenticated=abc"}


def test_cookidoo_headers_leer_ohne_hinterlegten_cookie():
    entry = FakeEntry("e1")
    hass = FakeHass([entry])
    headers = FETCH_NS["cookidoo_headers_for_url"](
        hass, "https://cookidoo.de/recipes/recipe/de-DE/r903753")
    assert headers == {}


def test_cookidoo_headers_leer_fuer_andere_hosts():
    entry = FakeEntry("e1", options={CONST["CONF_COOKIDOO_COOKIE"]: "v-authenticated=abc"})
    hass = FakeHass([entry])
    headers = FETCH_NS["cookidoo_headers_for_url"](hass, "https://chefkoch.de/rezepte/123")
    assert headers == {}
