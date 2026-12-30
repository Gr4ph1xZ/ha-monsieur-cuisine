"""Geräte über ihre Steckdose neu starten, wenn sie nicht mehr erreichbar sind."""
from __future__ import annotations

import asyncio
from collections.abc import Callable
from datetime import datetime
from typing import Any

from homeassistant.const import STATE_OFF, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant, State
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er

ON_WATT = 1          # darunter ist das Gerät ganz aus, auch wenn die Cloud es noch für verbunden hält
BUSY_WATT = 15       # darüber arbeitet das Gerät wohl gerade
OFF_SECONDS = 10
WAIT_SECONDS = 100
RELOAD_AFTER = (35, 70)
_POLL = 1.0


def watt(state: State | None) -> float | None:
    try:
        value = float(state.state) if state else None
    except ValueError:
        return None
    return value * 1000 if value is not None and state is not None and state.attributes.get("unit_of_measurement") == "kW" else value


def _watt(hass: HomeAssistant, meter: str) -> float | None:
    return watt(hass.states.get(meter) if meter else None)


def powered_off(hass: HomeAssistant, meter: str, seen: datetime | None = None) -> bool:
    """Der Strommesser weiß früher als die Cloud, dass ein Gerät aus ist. Ohne Messwert: nein.

    ``seen``: letzte Meldung des Geräts selbst. Ist sie jünger als der Messwert, gilt sie,
    denn viele Steckdosen messen nur alle paar Minuten.
    """
    if seen and (state := hass.states.get(meter)) and seen > state.last_reported:
        return False
    return (power := _watt(hass, meter)) is not None and power < ON_WATT


async def restart(hass: HomeAssistant, plug: str, meter: str, name: str) -> None:
    """Strom kurz weg und wieder an. Nie, während das Gerät gerade arbeitet."""
    state = hass.states.get(plug)
    if state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
        raise HomeAssistantError(f"{name}: Die Steckdose ist auch nicht erreichbar.")
    if (power := _watt(hass, meter)) is not None and power > BUSY_WATT:
        raise HomeAssistantError(f"{name} ist nicht erreichbar, zieht aber {power:.0f} Watt und arbeitet wohl gerade. Deshalb bleibt der Strom an.")

    async def switch(on: bool) -> None:
        await hass.services.async_call("homeassistant", "turn_on" if on else "turn_off", {"entity_id": plug}, blocking=True)

    async def cycle() -> None:
        try:
            if state.state != STATE_OFF:
                await switch(False)
                await asyncio.sleep(OFF_SECONDS)
        finally:
            await switch(True)

    # Auch wenn der Aufruf abgebrochen wird: Der Strom kommt immer wieder
    await asyncio.shield(hass.async_create_task(cycle()))


async def wait_for(ready: Callable[[], bool], step: Callable[[int], Any] | None = None) -> bool:
    waited = 0.0
    while not ready():
        if waited >= WAIT_SECONDS:
            return False
        await asyncio.sleep(_POLL)
        waited += _POLL
        if step and waited in RELOAD_AFTER:
            await step(int(waited))
    return True


async def bring_back(hass: HomeAssistant, entities: list[str], plug: str, meter: str, name: str) -> None:
    """Neu starten und warten, bis die Entitäten wieder da sind."""
    await restart(hass, plug, meter, name)

    def ready() -> bool:
        return all((s := hass.states.get(e)) is not None and s.state != STATE_UNAVAILABLE for e in entities)

    async def reload(_: int) -> None:
        # Manche Integrationen suchen ein Gerät nur beim Laden
        entry = er.async_get(hass).async_get(entities[0])
        if entry and entry.config_entry_id:
            await hass.config_entries.async_reload(entry.config_entry_id)

    if not await wait_for(ready, reload):
        raise HomeAssistantError(f"{name} meldet sich auch nach einem Neustart der Steckdose nicht. Bitte am Gerät und im WLAN nachsehen.")
