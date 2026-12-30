"""Vorrat: jedem Eintrag ein ungefähres Ablaufdatum geben und aus Korrekturen lernen.

Beobachtet die gewählte To-do-Liste. Dadurch wirkt es überall, wo etwas
eingetragen wird: Karte, Sprache, Handy oder eine andere Integration.
"""
from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from datetime import date, timedelta
from typing import Any

import voluptuous as vol

from homeassistant.components.todo import TodoListEntityFeature
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.event import async_track_state_change_event, async_track_state_report_event, async_track_time_change
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import ATTR_DRY_RUN, CONF_PANTRY, CONF_SHOPPING, DATA_STOCK, DOMAIN, SERVICE_ADD_TO_PANTRY
from .mcbridge.shelf import LONG, MAX_DAYS, build_question, key, parse, parse_guess, shelf_life

_LOGGER = logging.getLogger(__name__)
SOON_DAYS = 3
NOTE = "Richtwert"  # Kennzeichen im Eintrag: Datum ist geschätzt
_AT_ONCE = 20


def _due(item: dict[str, Any]) -> str | None:
    return str(item["due"])[:10] if item.get("due") else None


class Stock:
    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass
        self._store: Store = Store(hass, 1, f"{DOMAIN}.pantry")
        self._seen: dict[str, dict[str, Any]] = {}      # uid → Name, Datum, seit wann
        self._corrected: dict[str, list[int]] = {}      # was ihr zuletzt eingestellt habt
        self._guesses: dict[str, int | None] = {}       # Antworten der KI, damit sie nur einmal gefragt wird
        self._entity = ""
        self._stop: list[Callable[[], None]] = []
        self._listeners: list[Callable[[], None]] = []
        self._again = False
        self._task: asyncio.Task | None = None
        self._asking: asyncio.Task | None = None
        self.items: list[dict[str, Any]] = []
        self.ask: Callable[[str, str], Any] | None = None  # KI, falls eingerichtet

    async def load(self) -> None:
        data = await self._store.async_load() or {}
        self._seen, self._corrected, self._guesses = data.get("seen", {}), data.get("corrected", {}), data.get("guesses", {})
        async_track_time_change(self._hass, self._midnight, hour=0, minute=0, second=5)

    def _save(self) -> None:
        self._store.async_delay_save(lambda: {"seen": self._seen, "corrected": self._corrected, "guesses": self._guesses}, 1)

    @callback
    def _midnight(self, _: Any) -> None:
        self._notify()

    @callback
    def listen(self, update: Callable[[], None]) -> Callable[[], None]:
        self._listeners.append(update)
        return lambda: self._listeners.remove(update)

    def _notify(self) -> None:
        for update in list(self._listeners):
            update()

    def option(self, name: str) -> str:
        return next((e.options[name] for e in self._hass.config_entries.async_entries(DOMAIN) if e.options.get(name)), "")

    @callback
    def attach(self) -> None:
        """Die in den Einstellungen gewählte Liste beobachten."""
        entity = self.option(CONF_PANTRY)
        if entity == self._entity:
            return
        for stop in self._stop:
            stop()
        self._entity, self._stop, self.items = entity, [], []
        if entity:
            self._stop = [async_track_state_change_event(self._hass, entity, self._changed),
                          async_track_state_report_event(self._hass, entity, self._changed)]
            self._changed()
        self._notify()

    @property
    def entity(self) -> str:
        return self._entity

    @property
    def soon(self) -> int:
        limit = (dt_util.now().date() + timedelta(days=SOON_DAYS)).isoformat()
        return sum(bool(i["due"]) and i["due"] <= limit for i in self.items)

    @property
    def learned(self) -> dict[str, int]:
        """Eigene Korrekturen vor KI-Schätzungen; bei mehreren zählt die mittlere, im Zweifel die kürzere."""
        return ({k: v for k, v in self._guesses.items() if v is not None}
                | {k: sorted(v)[(len(v) - 1) // 2] for k, v in self._corrected.items() if v})

    @callback
    def _changed(self, _: Any = None) -> None:
        self._again = True
        if self._task is None or self._task.done():
            self._task = self._hass.async_create_background_task(self._run(), f"{DOMAIN} pantry")

    async def _run(self) -> None:
        while self._again:
            self._again = False
            try:
                await self._tidy()
            except HomeAssistantError as err:
                _LOGGER.warning("MC: Vorrat nicht lesbar: %s", err)

    def _features(self) -> int:
        state = self._hass.states.get(self._entity)
        return int(state.attributes.get("supported_features") or 0) if state else 0

    async def _open(self) -> list[dict[str, Any]] | None:
        state = self._hass.states.get(self._entity)
        if state is None or state.state == "unavailable":
            return None
        answer = await self._hass.services.async_call("todo", "get_items", {"entity_id": self._entity, "status": ["needs_action"]},
                                                      blocking=True, return_response=True)
        return [i for i in ((answer or {}).get(self._entity) or {}).get("items") or [] if i.get("uid") and (i.get("summary") or "").strip()]

    async def _set(self, uid: str, **values: Any) -> None:
        if not self._features() & TodoListEntityFeature.SET_DESCRIPTION_ON_ITEM:
            values.pop("description", None)
        if values:
            await self._hass.services.async_call("todo", "update_item", {"entity_id": self._entity, "item": uid, **values}, blocking=True)

    async def _tidy(self) -> None:
        entity = self._entity
        if not entity or (items := await self._open()) is None or entity != self._entity:
            return
        today, unknown, view = dt_util.now().date(), {}, []
        dated = bool(self._features() & TodoListEntityFeature.SET_DUE_DATE_ON_ITEM)
        for item in items:
            uid, name, due = item["uid"], item["summary"].strip(), _due(item)
            guess = (item.get("description") or "").startswith(NOTE)
            old = self._seen.get(uid)
            if old is None or not due and old["due"] is None and old["name"] != name:  # neu oder umbenannt
                if not due and dated:
                    found = parse(name, today, self.learned)
                    values: dict[str, Any] = {}
                    if len(found) == 1 and found[0]["due"]:
                        due, guess = found[0]["due"], found[0]["estimated"]
                        if not guess and found[0]["name"] != name:  # "Milch bis 5.1."
                            name = values["rename"] = found[0]["name"]
                    elif len(found) != 1 and (days := shelf_life(name, self.learned)):
                        due, guess = (today + timedelta(days=days)).isoformat(), True
                    if due:
                        await self._set(uid, due_date=due, **values, **({"description": NOTE} if guess and not item.get("description") else {}))
                self._seen[uid] = {"name": name, "due": due, "since": today.isoformat()}
            elif due != old["due"]:  # von Hand geändert
                if due:
                    self._learn(name, (date.fromisoformat(due) - date.fromisoformat(old["since"])).days)
                    if guess and item["description"] == NOTE:
                        await self._set(uid, description=None)
                    guess = False
                old.update(due=due, name=name)
                old["mine"] = True
            entry = self._seen[uid]
            if not due and not entry.get("mine") and shelf_life(name, self.learned) is None and key(name) not in self._guesses and not entry.get("asked"):
                unknown[uid] = name
            view.append({"uid": uid, "name": name, "due": due, "estimated": guess, "long": not due and shelf_life(name, self.learned) == LONG,
                         "guessing": uid in unknown and dated and self.ask is not None})
        self._seen = {i["uid"]: self._seen[i["uid"]] for i in items}
        self.items = sorted(view, key=lambda i: (i["due"] is None, i["due"] or "", i["name"].lower()))
        self._save()
        self._notify()
        if unknown and dated and self.ask and (self._asking is None or self._asking.done()):
            self._asking = self._hass.async_create_background_task(self._guess(dict(list(unknown.items())[:_AT_ONCE])), f"{DOMAIN} shelf life")

    def _learn(self, name: str, days: int) -> None:
        if not 1 <= days <= MAX_DAYS:
            return
        if (usual := shelf_life(name)) and usual <= 2 and days > usual:
            return  # Hack, Fisch, Geflügel: eine lange haltbare Packung sagt nichts über die nächste
        self._corrected[key(name)] = [*self._corrected.get(key(name), []), days][-3:]

    async def _guess(self, names: dict[str, str]) -> None:
        """Was die Tabelle nicht kennt, schätzt die KI im Hintergrund."""
        for uid in names:
            if uid in self._seen:
                self._seen[uid]["asked"] = True
        wanted = list(dict.fromkeys(names.values()))
        try:
            found = parse_guess(await self.ask("Haltbarkeit schätzen", build_question(wanted)), wanted)
        except (HomeAssistantError, TimeoutError) as err:
            _LOGGER.warning("MC: Haltbarkeit nicht geschätzt: %s", err)
            self._changed()
            return
        for name in wanted:
            self._guesses[key(name)] = found.get(name)
        while len(self._guesses) > 500:
            self._guesses.pop(next(iter(self._guesses)))
        self._save()
        for item in await self._open() or []:
            uid, days = item["uid"], found.get(item["summary"].strip())
            if uid in names and days and not _due(item):
                due = (dt_util.now().date() + timedelta(days=days)).isoformat()
                self._seen.get(uid, {})["due"] = due  # nicht für eine Korrektur von Hand halten
                await self._set(uid, due_date=due, **({} if item.get("description") else {"description": NOTE}))
        self._changed()

    async def add(self, text: str, dry_run: bool) -> dict[str, Any]:
        self.attach()
        if not self._entity:
            raise HomeAssistantError("Bitte zuerst in den Einstellungen der Integration eine Vorratsliste auswählen.")
        items = parse(text, dt_util.now().date(), self.learned)
        for item in items:
            item["long"] = item["known"] and not item["due"]
            item["ask"] = not item["known"] and self.ask is not None and self._guesses.get(key(item["name"]), "?") == "?"
        if dry_run:
            return {"items": items}
        if not items:
            raise HomeAssistantError("Bitte mindestens ein Lebensmittel angeben.")
        features = self._features()
        for item in items:
            data = {"entity_id": self._entity, "item": item["name"]}
            if item["due"] and features & TodoListEntityFeature.SET_DUE_DATE_ON_ITEM:
                data["due_date"] = item["due"]
                if item["estimated"] and features & TodoListEntityFeature.SET_DESCRIPTION_ON_ITEM:
                    data["description"] = NOTE
            await self._hass.services.async_call("todo", "add_item", data, blocking=True)
        self._changed()
        return {"items": items}

    def attributes(self) -> dict[str, Any]:
        return {"items": self.items, "list": self._entity, "shopping_list": self.option(CONF_SHOPPING)}


async def ensure_stock(hass: HomeAssistant) -> Stock:
    data = hass.data.setdefault(DOMAIN, {})
    if DATA_STOCK not in data:
        data[DATA_STOCK] = Stock(hass)
        await data[DATA_STOCK].load()
    return data[DATA_STOCK]


def register_stock_service(hass: HomeAssistant, ask: Callable[[str, str], Any], has_ai: Callable[[], bool]) -> None:
    stock: Stock = hass.data[DOMAIN][DATA_STOCK]

    async def add(call: ServiceCall) -> ServiceResponse:
        stock.ask = ask if has_ai() else None
        return await stock.add(call.data["items"], call.data[ATTR_DRY_RUN])

    stock.ask = ask if has_ai() else None
    hass.services.async_register(DOMAIN, SERVICE_ADD_TO_PANTRY, add, supports_response=SupportsResponse.OPTIONAL, schema=vol.Schema({
        vol.Required("items"): vol.All(cv.string, vol.Length(max=2000)), vol.Optional(ATTR_DRY_RUN, default=False): cv.boolean}))
