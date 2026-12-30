"""Monsieur Cuisine (inoffiziell) – Rezepte aus Home Assistant aufs Gerät.

Inoffizielle Integration, keine Verbindung zu Lidl, SilverCrest oder Tecpal.
"""
from __future__ import annotations

import asyncio
import base64
import binascii
import logging
import re
import secrets
import tempfile
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from urllib.parse import urlparse

import voluptuous as vol
from aiohttp import ClientError, ClientTimeout

from homeassistant.components import persistent_notification
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.helpers.network import NoURLAvailableError, get_url
from homeassistant.helpers.typing import ConfigType
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .card import async_ensure_card
from .const import (
    AI_TIMEOUT,
    ATTR_ADD_SETTINGS,
    ATTR_AI_TASK,
    ATTR_DRY_RUN,
    ATTR_PHOTOS,
    ATTR_RECIPE,
    ATTR_RECIPE_ID,
    ATTR_BACKGROUND,
    ATTR_INSTRUCTION,
    ATTR_JOB_ID,
    ATTR_REQUEST,
    DATA_JOBS,
    DATA_PHOTOS,
    DATA_STOCK,
    MAX_PHOTOS,
    SERVICE_REMOVE_JOB,
    SERVICE_RETRY,
    ATTR_RETURN_ERRORS,
    ATTR_SHOPPING,
    ATTR_TEXT,
    ATTR_URL,
    CONF_AI_TASK,
    CONF_KEEP_VIDEO,
    CONF_TWO_VERSIONS,
    CONF_STT,
    CONF_VISION,
    CONF_VIDEO_HELPER,
    CONF_COMPANION_APP_ID,
    CONF_COOKIDOO_COOKIE,
    CONF_COOKIDOO_TOKEN,
    CONF_JWT,
    CONF_USER_ID,
    COOKIDOO_COOKIE_PATH,
    COOKIDOO_HOSTS,
    DATA_ACCOUNT,
    DATA_EXTRAS,
    DATA_FRAMES,
    DATA_LIVE,
    DEFAULT_IMAGE_FILE,
    DOMAIN,
    EVENT_RECIPE_SENT,
    MAX_TEXT_INPUT,
    SERVICE_SEND_RECIPE,
    VIDEO_HOSTS,
    VIDEO_TIMEOUT,
)
from .cookidoo_fetch import cookidoo_headers_for_url
from .cookidoo_http import ensure_cookidoo_view
from .extras import Extras, ensure_extras
from .appliances import move_air_fryer
from .jobs import Jobs, ensure_jobs, set_stage
from .photos import ensure_photos
from .presence import Presence
from .stock import ensure_stock, register_stock_service
from .manage import apply_wish, ask_version, create_classic, estimate_amounts, estimate_times, preselected, put_on_list, register_manage_services
from .migration import CURRENT_VERSION, migrate_data
from .coordinator import McAccountCoordinator, McCoordinator, McLiveCoordinator
from .http import ensure_views
from .mcbridge import STATUS_DRAFT, STATUS_PRIVATE, build_payload, from_html, from_schema_org
from .mcbridge.ai_extract import (
    READ_FRAMES,
    build_idea,
    build_instructions,
    clean_text,
    has_amounts,
    is_german,
    page_text,
    parse_answer,
    parse_idea,
)
from .mcbridge.edit import add_missing_scales, has_machine_steps, mark_estimates, name_amounts, scales_only, weigh_without_ai
from .mcbridge.photo import READ_RECIPE, cut, parse_recipe_photo
from .mcbridge.article import find_linked_recipe, recipe_links, same_dish
from .mcbridge.client import JwtAuth, McApiError, McClient
from .mcbridge.models import Recipe
from .mcbridge.pictures import build_best, build_check, build_pick, crops, landscape, parse_best, parse_check, parse_pick, sheets, small
from .mcbridge.wish import find_wish, is_swap, split_link
from .mcbridge.sources import fill_times, looks_merged

_LOGGER = logging.getLogger(__name__)
PLATFORMS = [Platform.BINARY_SENSOR, Platform.CALENDAR, Platform.SENSOR, Platform.TODO]

# Keine YAML-Konfiguration – Einrichtung nur über die Oberfläche (Config-Entries).
# Macht hassfest zufrieden (async_setup ohne eigenes Schema).
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Einmalige Einrichtung: Empfangs-Adresse und Anmelde-Hilfsseite."""
    hass.data.setdefault(DOMAIN, {})
    ensure_views(hass)
    await ensure_extras(hass)
    await ensure_jobs(hass)
    ensure_photos(hass)
    await ensure_stock(hass)
    await async_ensure_card(hass)
    return True

SEND_SCHEMA = vol.Schema(
    {
        vol.Exclusive(ATTR_URL, "quelle"): cv.url,
        vol.Exclusive(ATTR_RECIPE, "quelle"): dict,
        vol.Exclusive(ATTR_TEXT, "quelle"): vol.All(cv.string, vol.Length(min=20, max=MAX_TEXT_INPUT)),
        vol.Exclusive(ATTR_REQUEST, "quelle"): vol.All(cv.string, vol.Length(min=3, max=MAX_TEXT_INPUT)),
        vol.Exclusive(ATTR_PHOTOS, "quelle"): vol.All(cv.ensure_list, [cv.matches_regex(r"^[0-9a-f]{32}$")], vol.Length(min=1, max=MAX_PHOTOS)),
        vol.Optional(ATTR_INSTRUCTION): vol.All(cv.string, vol.Length(min=1, max=1000)),
        vol.Optional(ATTR_SHOPPING, default=False): cv.boolean,
        vol.Optional(ATTR_RECIPE_ID): vol.Coerce(int),
        vol.Optional(ATTR_DRY_RUN, default=False): cv.boolean,
        vol.Optional(ATTR_AI_TASK): cv.entities_domain("ai_task"),
        vol.Optional(ATTR_ADD_SETTINGS): cv.boolean,
        vol.Optional(ATTR_RETURN_ERRORS, default=False): cv.boolean,
        vol.Optional(ATTR_BACKGROUND, default=False): cv.boolean,
    }
)


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Config-Eintrag auf das aktuelle Format heben.

    HA ruft das bei jedem Versionssprung des Eintrags auf – entscheidend fürs
    Update: Ein neuer Code darf das gespeicherte Format ändern, ohne dass sich
    der Nutzer neu anmelden muss. Die Anmeldung (Tokens) bleibt erhalten; nur
    die Felder ziehen um (siehe ``migration.migrate_data``).
    """
    _LOGGER.debug("MC-Migration: Eintrag Version %s", entry.version)
    if entry.version > CURRENT_VERSION:
        # Neuerer Eintrag als dieser Code (Herabstufung) – nicht migrierbar.
        _LOGGER.warning(
            "MC-Migration: Eintrag Version %s ist neuer als unterstützt (%s)",
            entry.version, CURRENT_VERSION,
        )
        return False
    if entry.version < CURRENT_VERSION:
        neu = migrate_data(entry.version, dict(entry.data))
        hass.config_entries.async_update_entry(entry, data=neu, version=CURRENT_VERSION)
        _LOGGER.info("MC-Migration: Eintrag auf Version %s gehoben", CURRENT_VERSION)
    return True


def _ensure_cookidoo_token(hass: HomeAssistant, entry: ConfigEntry) -> str:
    """Zufälliges Token für die Cookidoo-Cookie-Adresse sicherstellen.

    Liegt in ``entry.data`` (nicht ``options``), weil es sich – anders als
    der Cookie selbst – nie ändert, solange der Eintrag besteht.
    """
    token = entry.data.get(CONF_COOKIDOO_TOKEN)
    if not token:
        token = secrets.token_urlsafe(24)
        hass.config_entries.async_update_entry(
            entry, data={**entry.data, CONF_COOKIDOO_TOKEN: token}
        )
    return token


def _notify_cookidoo_webhook_url(hass: HomeAssistant, entry: ConfigEntry, token: str) -> None:
    """Hinweis-Benachrichtigung mit der fertigen Cookidoo-Adresse.

    Die Adresse muss der Nutzer in den Optionen des Browser-Helfers
    eintragen (``browser-helper/options.html``). Das Token bleibt pro
    Eintrag gleich, die Adresse muss also nur einmal eingetragen werden.
    """
    try:
        base_url = get_url(hass, prefer_external=False)
    except NoURLAvailableError:
        _LOGGER.warning(
            "Cookidoo-Cookie-Adresse: keine HA-Basis-Adresse ermittelbar, "
            "Hinweis wird übersprungen."
        )
        return
    webhook_url = f"{base_url}{COOKIDOO_COOKIE_PATH}/{entry.entry_id}/{token}"
    persistent_notification.async_create(
        hass,
        title="Monsieur Cuisine – Cookidoo einrichten",
        message=(
            "Damit Cookidoo-Rezepte importiert werden können, trage diese "
            "Adresse in den Optionen des Browser-Helfers "
            "(`chrome://extensions` → Monsieur-Cuisine-Add-on → Details → "
            "Optionen) ein, dann einmal bei Cookidoo anmelden:\n\n"
            f"`{webhook_url}`\n\n"
            "Der Helfer übermittelt danach automatisch den Sitzungs-Cookie – "
            "kein manuelles Kopieren nötig."
        ),
        notification_id=f"{DOMAIN}_{entry.entry_id}_cookidoo_webhook",
    )


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    move_air_fryer(hass, entry)
    session = async_get_clientsession(hass)

    ensure_cookidoo_view(hass)
    cookidoo_token = _ensure_cookidoo_token(hass, entry)
    # Nur erinnern, solange noch kein Cookie angekommen ist
    if not entry.options.get(CONF_COOKIDOO_COOKIE):
        _notify_cookidoo_webhook_url(hass, entry, cookidoo_token)

    def _save_jwt(jwt: str) -> None:
        # Der JWT wird ~stündlich erneuert → neuen Wert sofort speichern
        hass.config_entries.async_update_entry(entry, data={**entry.data, CONF_JWT: jwt})

    auth = JwtAuth(
        session,
        entry.data[CONF_JWT],
        entry.data[CONF_COMPANION_APP_ID],
        on_refresh=_save_jwt,
        user_id=entry.data.get(CONF_USER_ID),
    )
    client = McClient(session, auth)  # Rezepte bisher nur auf Deutsch getestet
    coordinator = McCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()

    # Konto-Daten (Einkaufsliste, Wochenplaner). Dürfen die Einrichtung nicht
    # aufhalten: ein Fehler lässt nur todo/calendar vorerst leer, der Rest läuft.
    account = McAccountCoordinator(hass, entry, client)
    await account.async_refresh()

    # Live-Status (Push über gRPC). Läuft neben dem regelmäßigen Abruf und
    # darf die Einrichtung nicht aufhalten: schlägt der Strom fehl, bleiben nur
    # die Live-Entitäten unbestimmt.
    live = McLiveCoordinator(hass, entry, auth, client)
    live.presence = Presence(hass, entry, live, coordinator)
    live.async_start()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = {
        "client": client, "coordinator": coordinator,
        DATA_ACCOUNT: account, DATA_LIVE: live,
    }
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    live.presence.start()
    entry.async_on_unload(live.presence.stop)
    _register_services(hass)
    hass.data[DOMAIN][DATA_JOBS].resume()
    hass.data[DOMAIN][DATA_STOCK].attach()

    async def options_changed(hass: HomeAssistant, _: ConfigEntry) -> None:
        hass.data[DOMAIN][DATA_STOCK].attach()
        live.presence.attach()

    entry.async_on_unload(entry.add_update_listener(options_changed))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if ok:
        daten = hass.data[DOMAIN].pop(entry.entry_id, None) or {}
        if live := daten.get(DATA_LIVE):
            await live.async_stop()
    return ok


def _cover(data: bytes, content_type: str) -> tuple[bytes, str]:
    """Hochkantbilder auf Querformat bringen, WebP und Ähnliches umwandeln. Klappt das nicht, bleibt das Original."""
    try:
        return landscape(data), "image/jpeg"
    except (ImportError, OSError, ValueError):
        return data, content_type


async def _upload_recipe_image(hass: HomeAssistant, client: McClient, image_url: str) -> dict | None:
    """Lädt das Rezeptbild von der Quelle und bei Monsieur Cuisine hoch.

    Gibt bei Erfolg {"detailsImage": ..., "thumbnail": ...} für build_payload
    zurück. Jeder Fehler (Netzwerk, falscher Inhaltstyp, Tecpal-API) führt nur
    zu None statt einer Exception: ein nicht ladbares Bild darf das Anlegen
    des Rezepts nicht verhindern – es bleibt dann eben als Entwurf stehen.
    """
    if image_url.startswith("data:image/"):  # vom Video-Dienst gleich mitgeliefert
        try:
            image_bytes = base64.b64decode(image_url.partition(",")[2], validate=True)
            return await client.upload_recipe_image(*await hass.async_add_executor_job(_cover, image_bytes, "image/jpeg"))
        except (binascii.Error, McApiError) as err:
            _LOGGER.warning("MC: Videobild nicht übertragen: %s", err)
            return None
    session = async_get_clientsession(hass)
    try:
        async with session.get(image_url, headers={"user-agent": "Mozilla/5.0 (Home Assistant)"}) as resp:
            if resp.status != 200:
                _LOGGER.warning("MC: Rezeptbild-Download fehlgeschlagen (HTTP %s): %s", resp.status, image_url)
                return None
            content_type = (resp.content_type or "image/jpeg").split(";")[0].strip()
            if not content_type.startswith("image/"):
                content_type = "image/jpeg"
            image_bytes = await resp.read()
    except Exception:  # noqa: BLE001 - Netzwerkfehler dürfen das Senden nicht abbrechen
        _LOGGER.warning("MC: Rezeptbild konnte nicht geladen werden: %s", image_url)
        return None

    image_bytes, content_type = await hass.async_add_executor_job(_cover, image_bytes, content_type)
    try:
        return await client.upload_recipe_image(image_bytes, content_type)
    except McApiError as err:
        _LOGGER.warning("MC: Bild-Upload bei Monsieur Cuisine fehlgeschlagen: %s", err)
        return None


async def _upload_default_image(hass: HomeAssistant, client: McClient) -> dict | None:
    """Ersatzbild hochladen, damit das Rezept trotzdem am Gerät erscheint."""
    path = Path(__file__).parent / "www" / DEFAULT_IMAGE_FILE
    try:
        return await client.upload_recipe_image(await hass.async_add_executor_job(path.read_bytes), "image/jpeg")
    except (McApiError, OSError) as err:
        _LOGGER.warning("MC: Ersatzbild nicht übertragen: %s", err)
        return None


def _account(hass: HomeAssistant) -> dict[str, Any]:
    """Daten des ersten geladenen Kontos."""
    # hass.data[DOMAIN] hält neben den Eintrags-Daten (je entry_id) auch eigene
    # Marker wie DATA_VIEW_REGISTERED, deshalb der Weg über die Einträge.
    domain_data = hass.data.get(DOMAIN, {})
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.state is ConfigEntryState.LOADED and entry.entry_id in domain_data:
            return domain_data[entry.entry_id]
    raise HomeAssistantError("Monsieur Cuisine ist nicht eingerichtet")


def _ai_entities(hass: HomeAssistant, requested: list[str] | None) -> list[str]:
    """KI-Aufgaben aus dem Aufruf, sonst die aus den Optionen."""
    if requested is not None:
        return requested
    for entry in hass.config_entries.async_entries(DOMAIN):
        if chosen := entry.options.get(CONF_AI_TASK):
            return list(chosen)
    return []


async def _publish_private(client: McClient, recipe: Recipe, created: dict, images: dict) -> dict:
    """Neues Rezept auf "Privat" stellen, damit es am Gerät erscheint.

    Die Schnittstelle legt neue Rezepte immer als Entwurf an, auch wenn
    "private-publish" mitgeschickt wird (geprüft am 29.12.2026); erst das
    anschließende Aktualisieren übernimmt den Status. Scheitert das, bleibt der
    Entwurf bestehen – ein Fehler würde beim nächsten Versuch ein Duplikat anlegen.
    """
    try:
        existing = await client.get_own_recipe(created["id"])
        return await client.update_recipe(created["id"], build_payload(
            recipe, existing=existing, status=STATUS_PRIVATE,
            details_image=images["detailsImage"], thumbnail=images["thumbnail"],
        ))
    except (McApiError, KeyError) as err:
        _LOGGER.warning("MC: Rezept %s bleibt Entwurf: %s", created.get("id"), err)
        recipe.warnings.append(
            "Rezept wurde angelegt, bleibt aber Entwurf – bitte auf monsieur-cuisine.com auf \"Privat\" stellen."
        )
        return created


def _is_cookidoo(url: str) -> bool:
    """Cookidoo-Seiten sind an die Anmeldung gebunden und gehen nie an eine KI."""
    return _host_in(url, COOKIDOO_HOSTS)


def _host(url: str) -> str:
    return (urlparse(url).hostname or "").removeprefix("www.")


def _host_in(url: str, hosts: tuple[str, ...]) -> bool:
    host = (urlparse(url).hostname or "").lower()
    return any(host == h or host.endswith(f".{h}") for h in hosts)


async def _recipe_from_text(hass: HomeAssistant, text: str, image: str, ai_entities: list[str],
                            missing_steps: bool = False) -> Recipe:
    """Rezept aus freiem Text lesen, z. B. einer kopierten Bildunterschrift."""
    if not ai_entities:
        raise HomeAssistantError("Für Text und Videos bitte in den Einstellungen der Integration eine KI auswählen.")
    error = ""
    for entity_id in ai_entities:
        try:
            return await _recipe_from_ai(hass, entity_id, clean_text(text), image, missing_steps)
        except (ValueError, HomeAssistantError, TimeoutError) as err:
            error = str(err) or "Die KI hat nicht rechtzeitig geantwortet"
            _LOGGER.warning("MC: Rezepttext per %s nicht lesbar: %s", entity_id, error)
    raise HomeAssistantError(error)


async def _transcribe(hass: HomeAssistant, entity_id: str, pcm: bytes) -> str:
    """Ton (16 kHz, mono, 16 Bit) mit einer Spracherkennung von Home Assistant abschreiben."""
    from homeassistant.components import stt

    engine = stt.async_get_speech_to_text_entity(hass, entity_id) if "stt" in hass.config.components else None
    if engine is None:
        raise HomeAssistantError(f"Die Spracherkennung {entity_id} ist nicht verfügbar")
    wanted = hass.config.language.split("-")[0]
    languages = list(engine.supported_languages)
    language = next((x for x in languages if x.split("-")[0].lower() == wanted), languages[0] if languages else wanted)

    async def chunks():
        for start in range(0, len(pcm), 32000):
            yield pcm[start:start + 32000]

    async with asyncio.timeout(AI_TIMEOUT):
        result = await engine.internal_async_process_audio_stream(stt.SpeechMetadata(
            language=language, format=stt.AudioFormats.WAV, codec=stt.AudioCodecs.PCM,
            bit_rate=stt.AudioBitRates.BITRATE_16, sample_rate=stt.AudioSampleRates.SAMPLERATE_16000,
            channel=stt.AudioChannels.CHANNEL_MONO,
        ), chunks())
    if result.result != stt.SpeechResultState.SUCCESS or not result.text:
        raise HomeAssistantError("Die Spracherkennung hat im Video nichts verstanden")
    return result.text


async def _ask_helper(session: Any, helper: str, url: str, **wanted: bool) -> dict[str, Any]:
    try:
        async with asyncio.timeout(VIDEO_TIMEOUT):
            async with session.post(f"{helper.rstrip('/')}/extract", json={"url": url, **wanted}) as resp:
                data = await resp.json(content_type=None)
    except (ClientError, OSError, ValueError, TimeoutError) as err:
        raise HomeAssistantError("Der Video-Dienst ist nicht erreichbar") from err
    if resp.status != 200 or not isinstance(data, dict):
        reason = data.get("error") if isinstance(data, dict) else ""
        raise HomeAssistantError(f"Video nicht lesbar: {reason or 'unbekannter Fehler'}")
    return data


async def _recipe_from_video(hass: HomeAssistant, session: Any, url: str, ai_entities: list[str]) -> Recipe:
    """Kurzvideo lesen: Beschreibung, sonst Ton, sonst fehlende Zubereitung ergänzen."""
    options = [e.options for e in hass.config_entries.async_entries(DOMAIN)]
    helper = next((o[CONF_VIDEO_HELPER] for o in options if o.get(CONF_VIDEO_HELPER)), "")
    speech = next((o[CONF_STT] for o in options if o.get(CONF_STT)), "")
    hint = "Kopiere stattdessen die Bildunterschrift mit dem Rezept und füge sie als Text ein."
    if not helper:
        raise HomeAssistantError(f"Für Videos ist kein Video-Dienst eingerichtet. {hint}")
    try:
        data = await _ask_helper(session, helper, url, audio=False)
    except HomeAssistantError as err:
        raise HomeAssistantError(f"{err}. {hint}") from err
    text, image = str(data.get("text") or ""), str(data.get("image") or "")
    # Viele verlinken das vollständige Rezept: genauer als alles andere
    for link in recipe_links(text):
        try:
            recipe = await _recipe_from_url(hass, session, link, {"user-agent": "Mozilla/5.0 (Home Assistant)"}, [])
        except HomeAssistantError as err:
            _LOGGER.debug("MC: verlinktes Rezept %s nicht lesbar: %s", link, err)
            continue
        if recipe.groups and recipe.steps and same_dish(recipe.title, text):
            recipe.warnings.append(f"Rezept von der im Video verlinkten Seite {_host(link)} übernommen.")
            return recipe
    if data.get("recipe"):
        try:
            return await _recipe_from_text(hass, text, image, ai_entities)
        except HomeAssistantError as err:
            _LOGGER.debug("MC: Beschreibung reicht nicht: %s", err)

    notes: list[str] = []
    problems: list[str] = []
    try:
        heard = await _ask_helper(session, helper, url, audio=True)
        if heard.get("spoken"):
            text = str(heard.get("text") or "")
        elif not speech:
            raise HomeAssistantError("Für den Ton bitte in den Einstellungen der Integration eine Spracherkennung wählen")
        else:
            spoken = await _transcribe(hass, speech, base64.b64decode(heard.get("pcm") or ""))
            text = f"{text}\n\nGesprochener Text:\n{spoken}"
        notes.append("Teile stammen aus dem gesprochenen Ton – Mengen bitte mit dem Video vergleichen.")
        if has_amounts(text):
            recipe = await _recipe_from_text(hass, text, image, ai_entities)
            recipe.warnings += notes
            return recipe
    except (HomeAssistantError, binascii.Error, TimeoutError) as err:
        problems.append(str(err) or "Der Ton war nicht rechtzeitig abgeschrieben")

    # Weder Beschreibung noch Ton reichen: nachsehen, was im Bild steht
    try:
        data = await _ask_helper(session, helper, url, frames=True)
        seen = await _read_frames(hass, data, ai_entities)
        text = f"{text}\n\nIm Bild zu sehen:\n{seen}"
        notes.append("Teile wurden aus den Videobildern gelesen – Zutaten und Mengen bitte mit dem Video vergleichen.")
    except (HomeAssistantError, OSError, TimeoutError) as err:
        problems.append(str(err) or "Die Videobilder waren nicht rechtzeitig gelesen")
    _LOGGER.debug("MC: Video %s: %s", url, problems)
    if notes or data.get("recipe"):
        for missing in (False, True):
            try:
                recipe = await _recipe_from_text(hass, text, image, ai_entities, missing_steps=missing)
                recipe.warnings += notes
                recipe.stills = _stills(data)
                return recipe
            except HomeAssistantError as err:
                last = str(err)
        problems.append(last)
    reason = " ".join(f"{p.rstrip('.')}." for p in dict.fromkeys(problems))
    raise HomeAssistantError(f"Im Video wurde kein Rezept gefunden. {reason} {hint}")


async def _read_frames(hass: HomeAssistant, data: dict[str, Any], ai_entities: list[str]) -> str:
    """Bildbögen von einer KI mit Bilderkennung beschreiben lassen."""
    frames = [base64.b64decode(f) for f in (data.get("frames") or [])[:12]]
    if not frames:
        raise HomeAssistantError("Der Video-Dienst hat keine Bilder geliefert")

    def read(answer: Any) -> str:
        seen = re.sub(r"<think>.*?</think>", "", str(answer or ""), flags=re.S).strip()
        if not seen or "KEIN REZEPT" in seen[:40]:
            raise ValueError("In den Videobildern ist kein Rezept zu erkennen")
        return seen

    return await _look(hass, frames, ai_entities, "Videobilder lesen", READ_FRAMES, read)


def _seeing(hass: HomeAssistant, ai_entities: list[str]) -> list[str]:
    """KI-Aufgaben, die Bilder verstehen."""
    chosen = [e.options[CONF_VISION] for e in hass.config_entries.async_entries(DOMAIN) if e.options.get(CONF_VISION)]
    return [e for e in dict.fromkeys(chosen + ai_entities)
            if (state := hass.states.get(e)) and int(state.attributes.get("supported_features") or 0) & 2]


async def _look(hass: HomeAssistant, pictures: list[bytes], ai_entities: list[str], task: str, instructions: str, read: Any) -> Any:
    """Bilder einer KI zeigen. ``read`` prüft die Antwort und wirft ValueError, wenn sie unbrauchbar ist."""
    entities = _seeing(hass, ai_entities)
    if not entities:
        raise HomeAssistantError("Dafür bitte in den Einstellungen der Integration eine KI mit Bilderkennung wählen.")
    store = hass.data[DOMAIN].setdefault(DATA_FRAMES, {})
    names: list[str] = []

    def write(folder: str) -> list[Path]:
        paths = [Path(folder) / f"{number:02d}.jpg" for number in range(len(pictures))]
        for path, picture in zip(paths, pictures, strict=True):
            path.write_bytes(picture)
        return paths

    folder = await hass.async_add_executor_job(tempfile.TemporaryDirectory)
    try:
        for path in await hass.async_add_executor_job(write, folder.name):
            names.append(secrets.token_hex(16))
            store[names[-1]] = path
        attachments = [{"media_content_id": f"media-source://{DOMAIN}/{n}", "media_content_type": "image/jpeg"} for n in names]
        error = ""
        for entity_id in entities:
            try:
                return read(await _ask_ai(hass, entity_id, task, instructions, attachments))
            except ValueError as err:
                error = str(err)
            except (HomeAssistantError, TimeoutError) as err:
                error = "Die KI konnte die Bilder nicht lesen"
                _LOGGER.warning("MC: Bilder per %s nicht lesbar: %s", entity_id, err)
        raise HomeAssistantError(error)
    finally:
        for name in names:
            store.pop(name, None)
        await hass.async_add_executor_job(folder.cleanup)


def _stills(data: dict[str, Any]) -> list[bytes]:
    return [base64.b64decode(x) for x in (data.get("stills") or [])[:40]]


def _keep_video(hass: HomeAssistant, recipe_id: int, url: str) -> None:
    """Video im Hintergrund zum Rezept speichern; das Hinzufügen wartet nicht darauf."""
    options = [e.options for e in hass.config_entries.async_entries(DOMAIN)]
    helper = next((o[CONF_VIDEO_HELPER] for o in options if o.get(CONF_VIDEO_HELPER)), "")
    if not helper or not any(o.get(CONF_KEEP_VIDEO, True) for o in options):
        return

    async def save() -> None:
        try:
            async with asyncio.timeout(2 * VIDEO_TIMEOUT):
                async with async_get_clientsession(hass).post(f"{helper.rstrip('/')}/video", json={"url": url}, timeout=ClientTimeout(total=None)) as resp:
                    if resp.status != 200 or resp.content_type != "video/mp4":
                        _LOGGER.warning("MC: Video nicht gespeichert: %s", (await resp.text())[:300])
                        return
                    await hass.data[DOMAIN][DATA_EXTRAS].save_clip(recipe_id, resp.content.iter_chunked(1 << 18))
        except (ClientError, OSError, ValueError, TimeoutError) as err:
            _LOGGER.warning("MC: Video nicht gespeichert: %s", err or "Zeitüberschreitung")

    hass.async_create_background_task(save(), f"{DOMAIN} video {recipe_id}")


async def _only_fitting(hass: HomeAssistant, ai_entities: list[str], pictures: list[bytes | None], steps: list[str]) -> list[bytes | None]:
    """Zweiter Blick: Nur Bilder behalten, die ihren Schritt wirklich zeigen. Im Zweifel lieber keins."""
    used = [n for n, p in enumerate(pictures) if p]
    if not used:
        return pictures
    try:
        pages = await hass.async_add_executor_job(sheets, [pictures[n] for n in used])
        good = await _look(hass, pages, ai_entities, "Schrittbilder prüfen", build_check([steps[n] for n in used]),
                           lambda answer: parse_check(answer, len(used)))
    except (HomeAssistantError, OSError, ValueError) as err:
        _LOGGER.debug("MC: Schrittbilder nicht geprüft: %s", err)
        good = set()
    keep = {used[n - 1] for n in good}
    return [p if n in keep else None for n, p in enumerate(pictures)]


async def _video_pictures(hass: HomeAssistant, url: str, recipe: Recipe, ai_entities: list[str]) -> tuple[bytes | None, list[bytes | None]]:
    """Aus dem Video das beste Rezeptbild und passende Schrittbilder wählen lassen."""
    if not _seeing(hass, ai_entities):
        raise HomeAssistantError("Dafür bitte in den Einstellungen der Integration eine KI mit Bilderkennung wählen")
    stills = recipe.stills
    if not stills:
        helper = next((e.options[CONF_VIDEO_HELPER] for e in hass.config_entries.async_entries(DOMAIN)
                       if e.options.get(CONF_VIDEO_HELPER)), "")
        if not helper:
            raise HomeAssistantError("Für Videos ist kein Video-Dienst eingerichtet")
        stills = _stills(await _ask_helper(async_get_clientsession(hass), helper, url, frames=True))
    if not stills:
        raise HomeAssistantError("Der Video-Dienst liefert keine Einzelbilder, bitte das Add-on aktualisieren")
    try:
        pages = await hass.async_add_executor_job(sheets, stills)
    except (ImportError, OSError, ValueError) as err:
        raise HomeAssistantError("Die Videobilder sind nicht lesbar") from err
    steps = [s.description or s.title for s in recipe.steps]
    covers, chosen = await _look(hass, pages, ai_entities, "Videobilder auswählen", build_pick(recipe.title, steps),
                                lambda answer: parse_pick(answer, len(stills), len(steps)))

    def cut() -> tuple[list[bytes], list[bytes], list[bytes | None]]:
        parts = [c for n in covers for c in crops(stills[n - 1])]
        return parts, sheets(parts) if len(parts) > 1 else [], [small(stills[n - 1]) if n else None for n in chosen]

    parts, pages, pictures = await hass.async_add_executor_job(cut)
    pictures = await _only_fitting(hass, ai_entities, pictures, steps)
    best = min(2, len(parts))  # erstes Bild, mittlerer Ausschnitt
    if pages:
        try:
            best = await _look(hass, pages, ai_entities, "Rezeptbild auswählen", build_best(recipe.title),
                               lambda answer: parse_best(answer, len(parts)))
        except HomeAssistantError as err:
            _LOGGER.debug("MC: Ausschnitt nicht gewählt: %s", err)
    return parts[best - 1] if parts else None, pictures


async def _recipe_from_photos(hass: HomeAssistant, pictures: list[bytes], ai_entities: list[str]) -> Recipe:
    """Abfotografiertes Rezept: abschreiben, dann wie kopierten Text lesen."""
    text, dish = await _look(hass, pictures, ai_entities, "Rezeptfoto lesen", READ_RECIPE,
                             lambda answer: parse_recipe_photo(answer, len(pictures)))
    recipe = await _recipe_from_text(hass, text, "", ai_entities)
    if "[unleserlich]" in text:
        recipe.warnings.append("Auf dem Foto war nicht alles lesbar. Bitte mit dem Original vergleichen.")
    if dish:
        try:
            picture = await hass.async_add_executor_job(cut, pictures[dish[0]], dish[1])
            recipe.image_url = f"data:image/jpeg;base64,{base64.b64encode(picture).decode()}"
        except (OSError, ValueError) as err:
            _LOGGER.debug("MC: Kein Bild aus dem Rezeptfoto: %s", err)
    return recipe


async def _recipe_from_wish(hass: HomeAssistant, text: str, ai_entities: list[str]) -> Recipe:
    """Getippter oder gesprochener Text: fertiges Rezept übernehmen, sonst eines nach Wunsch schreiben."""
    if has_amounts(text):
        for missing in (False, True):
            try:
                return await _recipe_from_text(hass, text, "", ai_entities, missing_steps=missing)
            except HomeAssistantError as err:
                _LOGGER.debug("MC: Text ist kein fertiges Rezept: %s", err)
    if not ai_entities:
        raise HomeAssistantError("Dafür bitte in den Einstellungen der Integration eine KI auswählen.")
    error = ""
    for entity_id in ai_entities:
        try:
            data, warnings = parse_idea(await _ask_ai(hass, entity_id, "Rezept entwickeln", build_idea(text)))
            recipe = from_schema_org(data)
            recipe.warnings = warnings + recipe.warnings
            return recipe
        except (ValueError, HomeAssistantError, TimeoutError) as err:
            error = str(err) or "Die KI hat nicht rechtzeitig geantwortet"
            _LOGGER.warning("MC: Rezeptwunsch von %s nicht erfüllt: %s", entity_id, error)
    raise HomeAssistantError(error)


async def _two_versions(hass: HomeAssistant, call: Any, recipe: Recipe, private: bool) -> tuple[Recipe, Recipe | None]:
    """→ (Version für die Maschine, klassische Version). Ein Fehler verhindert das Senden nie."""
    wanted = call.data.get(ATTR_ADD_SETTINGS)
    if wanted is None:
        wanted = any(e.options.get(CONF_TWO_VERSIONS, True) for e in hass.config_entries.async_entries(DOMAIN))
    if not wanted:
        return recipe, None
    if private:  # nie an eine KI, Wiegeschritte gehen auch ohne
        weigh_without_ai(recipe)
        return recipe, None
    entities = _ai_entities(hass, call.data.get(ATTR_AI_TASK))

    async def ask(entity_id: str, task: str, instructions: str) -> Any:
        return await _ask_ai(hass, entity_id, task, instructions)

    await estimate_amounts(recipe, entities, ask)
    if not has_machine_steps(recipe):
        await estimate_times(recipe, entities, ask)
    if has_machine_steps(recipe):
        add_missing_scales(recipe)
        name_amounts(recipe)
        mark_estimates(recipe)
        try:
            return recipe, await create_classic(recipe, entities, ask) if entities else None
        except HomeAssistantError as err:
            recipe.warnings.append(f"Ohne klassische Version gespeichert. {err}")
            return recipe, None
    try:
        machine = await ask_version(recipe, entities, ask) if entities else scales_only(recipe)
    except HomeAssistantError as err:
        machine = scales_only(recipe)
        machine.warnings.append(f"Nur die Waage wird benutzt, Stufen fehlen. {err}")
    machine.warnings = recipe.warnings + machine.warnings
    machine.video_url = recipe.video_url
    return machine, recipe


async def _pictures_or_none(hass: HomeAssistant, recipe: Recipe, entities: list[str]) -> tuple[bytes | None, list[bytes | None]]:
    if not recipe.video_url or not _seeing(hass, entities):
        return None, []
    try:
        return await _video_pictures(hass, recipe.video_url, recipe, entities)
    except (HomeAssistantError, OSError, ValueError, TimeoutError) as err:
        _LOGGER.warning("MC: Keine Bilder aus dem Video: %s", err)
        return None, []


async def _load_page(session: Any, url: str, headers: dict) -> tuple[int, str]:
    try:
        async with asyncio.timeout(30):
            async with session.get(url, headers=headers) as resp:
                return resp.status, await resp.text(errors="replace")
    except (ClientError, OSError, TimeoutError, UnicodeError) as err:
        raise HomeAssistantError("Die Seite ist nicht erreichbar") from err


async def _recipe_from_url(hass, session, url: str, headers: dict, ai_entities: list[str]) -> Recipe:
    """Rezeptseite laden und lesen: Rezeptdaten, Artikel, verlinktes Rezept, KI."""
    status, html = await _load_page(session, url, headers)
    ok = status < 400
    recipe: Recipe | None = None
    error = "Kein Rezept auf der Seite gefunden"
    try:
        recipe = from_html(html)
    except ValueError as err:
        error = str(err)
        # Video-Beiträge verlinken nur auf das eigentliche Rezept
        if linked := find_linked_recipe(html, url):
            status, html = await _load_page(session, linked, headers)
            ok = status < 400
            try:
                recipe = from_html(html)
            except ValueError as err2:
                error = str(err2)
    foreign = recipe is not None and not is_german(" ".join(s.description for s in recipe.steps))
    if recipe is not None and recipe.groups and recipe.steps and not (ai_entities and (foreign or looks_merged(recipe))):
        return recipe

    if ok and ai_entities and not _is_cookidoo(url):
        text, image = page_text(html)
        for entity_id in ai_entities:
            try:
                return await _recipe_from_ai(hass, entity_id, text, image)
            except (ValueError, HomeAssistantError, TimeoutError) as err:
                error = str(err) or "Die KI hat nicht rechtzeitig geantwortet"
                _LOGGER.warning("MC: Rezept per %s nicht lesbar: %s", entity_id, error)
    if recipe is not None:
        return recipe
    if not ok:
        error = f"Die Seite hat den Abruf abgelehnt (HTTP {status}). Kopiere den Rezepttext und füge ihn als Text ein."
    raise HomeAssistantError(error)


async def _ask_ai(hass: HomeAssistant, entity_id: str, task: str, instructions: str,
                  attachments: list[dict[str, str]] | None = None) -> Any:
    async with asyncio.timeout(AI_TIMEOUT):
        answer = await hass.services.async_call(
            "ai_task", "generate_data",
            {"task_name": task, "entity_id": entity_id, "instructions": instructions,
             **({"attachments": attachments} if attachments else {})},
            blocking=True, return_response=True,
        )
    return (answer or {}).get("data")


async def _recipe_from_ai(hass: HomeAssistant, entity_id: str, text: str, image: str,
                          missing_steps: bool = False) -> Recipe:
    answer = await _ask_ai(hass, entity_id, "Rezept auslesen", build_instructions(text, missing_steps))
    data, warnings = parse_answer(answer, text, image, missing_steps)
    recipe = from_schema_org(data)
    recipe.warnings = warnings + recipe.warnings
    return recipe


def _register_services(hass: HomeAssistant) -> None:
    if hass.services.has_service(DOMAIN, SERVICE_SEND_RECIPE):
        return

    async def send_recipe(call: ServiceCall) -> ServiceResponse:
        try:
            if call.data[ATTR_DRY_RUN]:
                return await send(call)
            jobs: Jobs = hass.data[DOMAIN][DATA_JOBS]
            job, task = jobs.add(dict(call.data))
            if call.data[ATTR_BACKGROUND]:
                return {"job_id": job["id"], "title": job["title"]}
            await asyncio.wait([task])  # läuft weiter, auch wenn der Aufrufer nicht mehr wartet
            if task.cancelled():
                raise HomeAssistantError("Abgebrochen")
            return task.result()
        except HomeAssistantError as err:
            if call.data[ATTR_RETURN_ERRORS] and call.return_response:
                return {"error": str(err)}
            raise

    async def send(call: ServiceCall | SimpleNamespace) -> ServiceResponse:
        account = _account(hass)
        client: McClient = account["client"]

        url, before, after = call.data.get(ATTR_URL), "", ""
        if not url:
            before, url, after = split_link(call.data.get(ATTR_REQUEST) or "")
            # Geteilter Beitrag mit ganzer Bildunterschrift: Der Text reicht
            if has_amounts(f"{before} {after}") and not is_swap(after) and not _is_cookidoo(url):
                url = ""
        if url and _is_cookidoo(url) and (call.data.get(ATTR_INSTRUCTION) or find_wish(before, after)):
            raise HomeAssistantError("Cookidoo-Rezepte werden nie an eine KI geschickt, deshalb lässt sich hier kein Wunsch einarbeiten. "
                                     "Bitte nur den Link einfügen und das Rezept danach selbst bearbeiten.")
        if url:
            session = async_get_clientsession(hass)
            headers = {
                "user-agent": "Mozilla/5.0 (Home Assistant)",
                "accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.8",
                "accept-language": "de-DE,de;q=0.9,en;q=0.7",
                **cookidoo_headers_for_url(hass, url),
            }
            entities = _ai_entities(hass, call.data.get(ATTR_AI_TASK))
            if _host_in(url, VIDEO_HOSTS):
                set_stage("video")
                recipe = await _recipe_from_video(hass, session, url, entities)
                recipe.video_url = url
            else:
                recipe = await _recipe_from_url(hass, session, url, headers, entities)
        elif names := call.data.get(ATTR_PHOTOS):
            set_stage("photo")
            recipe = await _recipe_from_photos(hass, await hass.data[DOMAIN][DATA_PHOTOS].load(names), _ai_entities(hass, call.data.get(ATTR_AI_TASK)))
        elif text := call.data.get(ATTR_REQUEST):
            set_stage("creating")
            recipe = await _recipe_from_wish(hass, text, _ai_entities(hass, call.data.get(ATTR_AI_TASK)))
        elif text := call.data.get(ATTR_TEXT):
            recipe = await _recipe_from_text(hass, text, "", _ai_entities(hass, call.data.get(ATTR_AI_TASK)))
        elif data := call.data.get(ATTR_RECIPE):
            recipe = from_schema_org(data)
        else:
            raise HomeAssistantError("Bitte 'url', 'text', 'request', 'photos' oder 'recipe' angeben")

        if wish := call.data.get(ATTR_INSTRUCTION) or (find_wish(before, after, recipe.title) if url else ""):
            set_stage("wish", recipe.title)
            recipe = await apply_wish(recipe, wish, _ai_entities(hass, call.data.get(ATTR_AI_TASK)), lambda *a: _ask_ai(hass, *a))

        source, private = recipe, _is_cookidoo(url or "")
        set_stage(None if private else "writing", recipe.title)
        if call.data[ATTR_DRY_RUN]:
            recipe, classic = await _two_versions(hass, call, source, private)
            cover, pictures = None, []
        else:
            (recipe, classic), (cover, pictures) = await asyncio.gather(
                _two_versions(hass, call, source, private),
                _pictures_or_none(hass, source, _ai_entities(hass, call.data.get(ATTR_AI_TASK))))
        fill_times(recipe)
        set_stage("saving")
        # Ein Foto der verlinkten Rezeptseite ist besser als ein Videobild
        if cover and not source.image_url.startswith("http"):
            recipe.image_url = f"data:image/jpeg;base64,{base64.b64encode(cover).decode()}"

        response = {
            "title": recipe.title,
            "steps": [
                {"title": s.title, "setting": s.setting.describe() if s.setting else None}
                for s in recipe.steps
            ],
            "warnings": recipe.warnings,
            # Flache Zutatenliste (Gruppen eingeebnet) fuers automatische
            # Uebertragen in externe Einkaufslisten (z. B. Bring!) durch eine
            # Automation, die diesen Service mit return_response aufruft.
            "ingredients": [
                {"name": i.name, "amount": i.amount, "unit": i.unit}
                for g in recipe.groups
                for i in g.ingredients
            ],
        }
        if call.data[ATTR_DRY_RUN]:
            response["preview"] = recipe.preview()
            response["classic"] = [{"title": s.title, "text": s.description} for s in classic.steps] if classic else []
            return response

        # Rezeptbild automatisch von der Quelle holen und bei Monsieur Cuisine
        # hochladen. Nur damit darf der Status "private-publish" ("Privat")
        # werden – erst dann erscheint das Rezept auf dem Gerät selbst.
        # Klappt das Bild nicht (keine image_url, Download- oder Upload-
        # fehler), bleibt es wie bisher beim unsichtbaren Entwurf, aber das
        # Senden selbst schlägt nicht fehl.
        images = await _upload_recipe_image(hass, client, recipe.image_url) if recipe.image_url else None
        if images is None and not call.data.get(ATTR_RECIPE_ID):
            images = await _upload_default_image(hass, client)
            recipe.warnings.append(
                "Kein eigenes Rezeptbild gefunden, Ersatzbild verwendet." if images else
                "Rezeptbild konnte nicht übertragen werden – Rezept bleibt als Entwurf "
                "(ohne Bild zeigt das Gerät es nicht in \"Meine Rezepte\" an)."
            )
        status = STATUS_PRIVATE if images else STATUS_DRAFT

        try:
            if rid := call.data.get(ATTR_RECIPE_ID):
                existing = await client.get_own_recipe(rid)
                payload = build_payload(
                    recipe, existing=existing,
                    status=status if images else existing.get("status", STATUS_DRAFT),
                    details_image=(images or {}).get("detailsImage"),
                    thumbnail=(images or {}).get("thumbnail"),
                )
                result = await client.update_recipe(rid, payload)
            else:
                payload = build_payload(
                    recipe, status=status,
                    details_image=(images or {}).get("detailsImage"),
                    thumbnail=(images or {}).get("thumbnail"),
                )
                result = await client.create_recipe(payload)
                if images and result.get("status") != STATUS_PRIVATE:
                    result = await _publish_private(client, recipe, result, images)
        except McApiError as err:
            raise HomeAssistantError(f"Monsieur Cuisine: {err}") from err

        response.update(recipe_id=result.get("id"), status=result.get("status"))
        if names := call.data.get(ATTR_PHOTOS):  # erst jetzt: bis hierher könnte man es noch einmal versuchen
            await hass.data[DOMAIN][DATA_PHOTOS].remove(names)
        extras: Extras = hass.data[DOMAIN][DATA_EXTRAS]
        try:
            # Wird ein Rezept überschrieben, passt die alte klassische Version nicht mehr
            await extras.remove(result["id"])
            if classic:
                await extras.set_versions(result["id"], recipe, classic)
                if any(pictures) and classic is source:
                    await extras.set_pictures(result["id"], pictures)
            if recipe.video_url or _is_cookidoo(url or ""):
                await extras.put(result["id"], video=recipe.video_url, private=_is_cookidoo(url or ""))
            if recipe.video_url:
                _keep_video(hass, result["id"], recipe.video_url)
        except (KeyError, OSError) as err:
            recipe.warnings.append("Die klassische Version konnte nicht gespeichert werden.")
            _LOGGER.warning("MC: Klassische Version nicht gespeichert: %s", err)
        if call.data[ATTR_SHOPPING]:
            # Das Rezept ist schon gespeichert: ein Fehler hier darf es nicht als gescheitert melden
            try:
                response["shopping"] = await put_on_list(hass, recipe.title, await preselected(hass, response["ingredients"]))
            except (HomeAssistantError, vol.Invalid) as err:
                recipe.warnings.append(f"Nicht auf die Einkaufsliste gesetzt: {err}")
        hass.bus.async_fire(EVENT_RECIPE_SENT, {"recipe_id": result.get("id"), "title": recipe.title, "warnings": recipe.warnings})
        await account["coordinator"].async_request_refresh()
        return response

    hass.services.async_register(DOMAIN, SERVICE_SEND_RECIPE, send_recipe, schema=SEND_SCHEMA,
                                 supports_response=SupportsResponse.OPTIONAL)

    jobs: Jobs = hass.data[DOMAIN][DATA_JOBS]
    jobs.work = lambda data: send(SimpleNamespace(data=data))

    async def retry_job(call: ServiceCall) -> None:
        jobs.retry(call.data[ATTR_JOB_ID])

    async def remove_job(call: ServiceCall) -> None:
        jobs.remove(call.data[ATTR_JOB_ID])

    for name, action in ((SERVICE_RETRY, retry_job), (SERVICE_REMOVE_JOB, remove_job)):
        hass.services.async_register(DOMAIN, name, action, schema=vol.Schema({vol.Required(ATTR_JOB_ID): cv.string}))

    async def refresh_pictures(recipe: Recipe, url: str) -> tuple[dict | None, list[bytes | None]]:
        if not _host_in(url, VIDEO_HOSTS):
            raise HomeAssistantError("Bitte einen Link zu Instagram, TikTok oder YouTube angeben")
        cover, pictures = await _video_pictures(hass, url, recipe, _ai_entities(hass, None))
        images = await _account(hass)["client"].upload_recipe_image(cover, "image/jpeg") if cover else None
        return images, pictures

    def can_see() -> bool:
        return bool(_seeing(hass, _ai_entities(hass, None))) and any(
            e.options.get(CONF_VIDEO_HELPER) for e in hass.config_entries.async_entries(DOMAIN))

    async def ask_shelf_life(task: str, instructions: str) -> Any:
        return await _ask_ai(hass, _ai_entities(hass, None)[0], task, instructions)

    async def look(pictures: list[bytes], task: str, instructions: str, read: Any) -> Any:
        return await _look(hass, pictures, _ai_entities(hass, None), task, instructions, read)

    register_stock_service(hass, ask_shelf_life, lambda: bool(_ai_entities(hass, None)), look, lambda: bool(_seeing(hass, _ai_entities(hass, None))))
    register_manage_services(hass, _account, _ai_entities, _ask_ai, refresh_pictures, can_see,
                             lambda recipe_id, url: _keep_video(hass, recipe_id, url),
                             lambda: bool(_seeing(hass, _ai_entities(hass, None))))
