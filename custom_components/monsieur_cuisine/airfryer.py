"""Heißluftfritteuse aus dem Rezept heraus einstellen und starten.

Bedient nur Entitäten, die in den Einstellungen gewählt wurden. Damit
funktioniert jede Fritteuse, die Home Assistant kennt.
"""
from __future__ import annotations

import asyncio
from typing import Any

from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant, State
from homeassistant.exceptions import HomeAssistantError

from .const import CONF_FRYER_START, CONF_FRYER_TEMPERATURE, CONF_FRYER_TIME

_TIMEOUT = 20
_START = {"button": "press", "input_button": "press", "script": "turn_on", "switch": "turn_on"}


def _value(state: State, wanted: float, what: str) -> float:
    """Auf die Schritte des Geräts runden; was es nicht kann, wird abgelehnt statt still geändert."""
    low, high = float(state.attributes.get("min", 0)), float(state.attributes.get("max", 1000))
    step = float(state.attributes.get("step") or 1)
    value = round(wanted / step) * step
    if not low <= value <= high:
        raise HomeAssistantError(f"{what} geht an der Fritteuse nur von {low:g} bis {high:g}.")
    return value


async def set_air_fryer(hass: HomeAssistant, options: dict[str, Any], temperature: int, minutes: int, start: bool) -> dict[str, Any]:
    ids = [options.get(key) or "" for key in (CONF_FRYER_TEMPERATURE, CONF_FRYER_TIME)]
    button = options.get(CONF_FRYER_START) or ""
    if not all(ids):
        raise HomeAssistantError("Bitte zuerst in den Einstellungen der Integration die Fritteuse auswählen.")
    if start and not button:
        raise HomeAssistantError("In den Einstellungen ist kein Start für die Fritteuse gewählt.")
    used = [*ids, *([button] if start else [])]
    states = {i: hass.states.get(i) for i in used}
    if any(s is None or s.state == STATE_UNAVAILABLE for s in states.values()):
        raise HomeAssistantError("Die Fritteuse ist nicht erreichbar. Steckt der Stecker und ist sie im WLAN?")
    seconds = states[ids[1]].attributes.get("unit_of_measurement") in ("s", "sec", "seconds")
    values = [_value(states[ids[0]], temperature, "Die Temperatur"), _value(states[ids[1]], minutes * (60 if seconds else 1), "Die Zeit")]
    try:
        async with asyncio.timeout(_TIMEOUT):
            for entity_id, value in zip(ids, values, strict=True):
                await hass.services.async_call(entity_id.split(".")[0], "set_value", {"entity_id": entity_id, "value": value}, blocking=True)
            if start:
                domain = button.split(".")[0]
                await hass.services.async_call(domain, _START[domain], {"entity_id": button}, blocking=True)
    except TimeoutError as err:
        raise HomeAssistantError("Die Fritteuse antwortet nicht. Bitte am Gerät nachsehen, ob sie läuft.") from err
    return {"temperature": values[0], "minutes": round(values[1] / 60) if seconds else values[1], "started": start}
