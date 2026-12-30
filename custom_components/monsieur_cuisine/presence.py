"""Ist die Maschine an, aus oder nur gerade nicht erreichbar?

Sie schaltet sich nach einigen Minuten selbst ganz ab. Das ist normal und soll
nicht wie eine Störung aussehen. Kommt der Strom zurück, wird sofort neu
verbunden, statt auf den nächsten regelmäßigen Abruf zu warten.
"""
from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_ON
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.event import async_call_later, async_track_state_change_event, async_track_time_interval

from .const import CONF_MACHINE_METER, CONF_MACHINE_PLUG, DOMAIN, LIVE_MODEL
from .power import ON_WATT, powered_off, watt

_CHECK = timedelta(minutes=1)
_LOOK_AGAIN = (45, 120)  # so lange braucht die Maschine, bis sie sich in der Cloud meldet


class Presence:
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, live: Any, devices: Any) -> None:
        self._hass, self._entry, self._live, self._devices = hass, entry, live, devices
        self._always: list[Callable[[], None]] = []
        self._watch: list[Callable[[], None]] = []
        self._later: list[Callable[[], None]] = []
        self._sources: tuple[str, str] = ("", "")
        self._shown: tuple[bool, bool] | None = None

    @property
    def meter(self) -> str:
        return self._entry.options.get(CONF_MACHINE_METER) or ""

    @property
    def asleep(self) -> bool:
        """Sicher ausgeschaltet. Bei Zweifeln (Cloud antwortet nicht): nein."""
        if powered_off(self._hass, self.meter, self._live.last_event):
            return True
        if not self._live.stale or not self._devices.last_update_success:
            return False
        machines = [d for d in (self._devices.data or {}).get("devices", {}).values() if LIVE_MODEL in (d.get("modelName") or "")]
        return bool(machines) and all(d.get("iotConnectionStatus") != "CONNECT" for d in machines)

    @callback
    def start(self) -> None:
        self._always = [self._devices.async_add_listener(self._check), async_track_time_interval(self._hass, self._check, _CHECK)]
        self.attach()

    @callback
    def attach(self) -> None:
        """Strommesser und Steckdose aus den Einstellungen beobachten."""
        sources = (self.meter, self._entry.options.get(CONF_MACHINE_PLUG) or "")
        if sources == self._sources:
            return
        self._sources = sources
        self._clear(self._watch)
        if used := [s for s in sources if s]:
            self._watch.append(async_track_state_change_event(self._hass, used, self._changed))
        self._check()

    @callback
    def stop(self) -> None:
        for group in (self._always, self._watch, self._later):
            self._clear(group)

    @staticmethod
    def _clear(group: list[Callable[[], None]]) -> None:
        while group:
            group.pop()()

    @callback
    def _check(self, _: datetime | None = None) -> None:
        now = (self.asleep, self._live.stale)
        if now != self._shown:
            self._shown = now
            self._live.async_update_listeners()

    @callback
    def _changed(self, event: Event) -> None:
        old, new = event.data["old_state"], event.data["new_state"]
        if old and new and self._live.stale:
            if new.entity_id == self.meter:
                before, after = watt(old), watt(new)
                back = before is not None and after is not None and before < ON_WATT <= after
            else:
                back = old.state != STATE_ON and new.state == STATE_ON
            if back:
                self._came_back()
        self._check()

    @callback
    def _came_back(self) -> None:
        self._clear(self._later)
        self._hass.async_create_background_task(self._live.async_reconnect(), f"{DOMAIN} reconnect")

        async def look(_: datetime) -> None:
            if self._live.stale:
                await self._devices.async_request_refresh()

        self._later = [async_call_later(self._hass, seconds, look) for seconds in _LOOK_AGAIN]
