"""Küchengeräte aus dem Rezept heraus einstellen und starten.

Jedes Gerät ist ein Untereintrag der Integration ("Küchengerät hinzufügen") und
nennt nur die Entitäten, die es bedienen. Damit funktioniert alles, was Home
Assistant steuern kann, auch Geräte, die erst später dazukommen.
"""
from __future__ import annotations

import asyncio
import re
from types import MappingProxyType
from typing import Any

from homeassistant.config_entries import ConfigEntry, ConfigSubentry
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant, State
from homeassistant.exceptions import HomeAssistantError

from .const import APPLIANCE_NAMES, CONF_KIND, CONF_METER, CONF_MODE, CONF_NAME, CONF_PLUG, CONF_START, CONF_TEMPERATURE, CONF_TIME, CONF_WORDS, DOMAIN, SUBENTRY_APPLIANCE
from .power import bring_back

_TIMEOUT = 45
_BOIL = re.compile(r"boil|koch|sied", re.I)
_KEEP = re.compile(r"keep|warm|halt", re.I)
_START = {"button": "press", "input_button": "press", "script": "turn_on", "switch": "turn_on", "input_boolean": "turn_on",
          "water_heater": "turn_on", "climate": "turn_on"}
_THERMOSTATS = ("water_heater", "climate")


def move_air_fryer(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """v0.18 hatte die Fritteuse in den Optionen. Nur diese drei Felder umziehen, alles andere bleibt."""
    old = {new: entry.options.get(f"air_fryer_{key}") or "" for key, new in (("temperature", CONF_TEMPERATURE), ("time", CONF_TIME), ("start", CONF_START))}
    keys = [k for k in entry.options if k.startswith("air_fryer_")]
    if not keys:
        return
    if old[CONF_TEMPERATURE] and old[CONF_TIME]:
        name = default_name(hass, "air_fryer")
        hass.config_entries.async_add_subentry(entry, ConfigSubentry(
            data=MappingProxyType({CONF_KIND: "air_fryer", CONF_NAME: name, CONF_WORDS: "", **old}),
            subentry_type=SUBENTRY_APPLIANCE, title=name, unique_id=None))
    hass.config_entries.async_update_entry(entry, options={k: v for k, v in entry.options.items() if k not in keys})


def default_name(hass: HomeAssistant, kind: str) -> str:
    return APPLIANCE_NAMES[kind][0 if hass.config.language.startswith("de") else 1]


def appliances(hass: HomeAssistant) -> list[dict[str, Any]]:
    """Eingerichtete Geräte in der Form, die ``suggest`` und die Karte brauchen."""
    return [{"id": sub.subentry_id, "kind": sub.data[CONF_KIND], "name": sub.title, "start": bool(sub.data.get(CONF_START)),
             "has_temperature": bool(sub.data.get(CONF_TEMPERATURE)), "has_time": bool(sub.data.get(CONF_TIME)),
             "words": [w.strip() for w in (sub.data.get(CONF_WORDS) or "").split(",") if w.strip()]}
            for entry in hass.config_entries.async_entries(DOMAIN)
            for sub in entry.subentries.values() if sub.subentry_type == SUBENTRY_APPLIANCE]


def _find(hass: HomeAssistant, wanted: str) -> ConfigSubentry:
    subs = [s for e in hass.config_entries.async_entries(DOMAIN) for s in e.subentries.values() if s.subentry_type == SUBENTRY_APPLIANCE]
    for sub in subs:
        if wanted == sub.subentry_id or wanted.lower() in (sub.title.lower(), sub.data[CONF_KIND]):
            return sub
    raise HomeAssistantError(f"Kein Küchengerät „{wanted}“ eingerichtet. In den Einstellungen der Integration: Küchengerät hinzufügen.")


def _value(state: State, wanted: float, what: str, name: str) -> float:
    """Auf die Schritte des Geräts runden; was es nicht kann, wird abgelehnt statt still geändert."""
    a = state.attributes
    low, high = float(a.get("min", a.get("min_temp", 0))), float(a.get("max", a.get("max_temp", 1000)))
    step = float(a.get("step") or a.get("target_temp_step") or 1)
    value = round(wanted / step) * step
    if not low <= value <= high:
        raise HomeAssistantError(f"{name}: {what} geht nur von {low:g} bis {high:g}.")
    return value


def pick_mode(state: State, boil: bool) -> str | None:
    """Aufkochen oder auf Temperatur bringen? Manche Integrationen nennen nur Nummern, dann helfen ``mode_labels``."""
    labels = state.attributes.get("mode_labels") or {}
    options = {o: str(labels.get(o, o)) for o in state.attributes.get("options") or []}
    if boil:
        return next((o for o, x in options.items() if _BOIL.search(x) and not _KEEP.search(x)), None) or next((o for o, x in options.items() if _BOIL.search(x)), None)
    return next((o for o, x in options.items() if not _BOIL.search(x) and re.search(r"heat|heiz|hitz|temp|warm|manu", x, re.I)), None)


async def set_appliance(hass: HomeAssistant, wanted: str, temperature: int | None, minutes: int | None, start: bool) -> dict[str, Any]:
    sub = _find(hass, wanted)
    name, data = sub.title, sub.data
    if start and not data.get(CONF_START):
        raise HomeAssistantError(f"{name}: In den Einstellungen ist kein Start gewählt.")
    heat = data.get(CONF_TEMPERATURE) if temperature else ""
    clock = data.get(CONF_TIME) if minutes else ""
    mode = data.get(CONF_MODE) if heat else ""
    used = [i for i in (heat, clock, mode, data.get(CONF_START) if start else "") if i]
    if not used:
        raise HomeAssistantError(f"{name}: Hier gibt es nichts einzustellen.")
    def missing() -> bool:
        return any((s := hass.states.get(i)) is None or s.state == STATE_UNAVAILABLE for i in used)

    restarted = missing() and bool(data.get(CONF_PLUG))
    if restarted:
        await bring_back(hass, used, data[CONF_PLUG], data.get(CONF_METER) or "", name)
    states = {i: hass.states.get(i) for i in used}
    if missing():
        raise HomeAssistantError(f"{name} ist nicht erreichbar. Steckt der Stecker und ist das Gerät im WLAN?")

    calls: list[tuple[str, str, str, dict[str, Any]]] = []
    result: dict[str, Any] = {"name": name, "temperature": None, "minutes": None, "started": start, "restarted": restarted}
    if heat:
        result["temperature"] = value = _value(states[heat], temperature, "Die Temperatur", name)
        domain = heat.split(".")[0]
        calls.append((heat, domain, "set_temperature", {"temperature": value}) if domain in _THERMOSTATS else (heat, domain, "set_value", {"value": value}))
        boil = value >= 100
        if mode and (option := pick_mode(states[mode], boil)) is not None:
            # Aufkochen zuletzt wählen: Eine neue Temperatur könnte den Modus sonst wieder umstellen
            calls.insert(len(calls) if boil else 0, (mode, mode.split(".")[0], "select_option", {"option": option}))
    if clock:
        factor = {"s": 60, "sec": 60, "seconds": 60, "h": 1 / 60, "hours": 1 / 60}.get(states[clock].attributes.get("unit_of_measurement"), 1)
        value = _value(states[clock], minutes * factor, "Die Zeit", name)
        result["minutes"] = round(value / factor)
        calls.append((clock, clock.split(".")[0], "set_value", {"value": value}))
    if start:
        domain = data[CONF_START].split(".")[0]
        calls.append((data[CONF_START], domain, _START[domain], {}))
    try:
        async with asyncio.timeout(_TIMEOUT):
            for entity_id, domain, service, values in calls:
                await hass.services.async_call(domain, service, {"entity_id": entity_id, **values}, blocking=True)
    except TimeoutError as err:
        raise HomeAssistantError(f"{name} antwortet nicht. Bitte am Gerät nachsehen, ob es läuft.") from err
    return result
