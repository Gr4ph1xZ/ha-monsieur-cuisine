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
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    ATTR_DRY_RUN,
    ATTR_PHOTOS,
    CONF_FRIDGE_CAMERA,
    CONF_PANTRY,
    CONF_SHOPPING,
    DATA_PHOTOS,
    DATA_STOCK,
    DOMAIN,
    MAX_PHOTOS,
    SERVICE_ADD_TO_PANTRY,
    SERVICE_GET_SHELF,
    SERVICE_READ_PHOTO,
    SERVICE_SET_SHELF,
)
from .mcbridge.photo import build_food, clean_photo, parse_food
from .mcbridge.shelf import LONG, MAX_DAYS, SPECIAL, build_question, foods, key, parse, parse_guess, shelf_life
from .photos import Photos, snapshot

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
        self._fixed: dict[str, dict[str, Any]] = {}     # selbst festgelegt: Name und Tage
        self._special: dict[str, int] = {}              # Tiefgekühltes, Angebrochenes, Gekochtes, Vorwarnung
        self._entity = ""
        self._stop: list[Callable[[], None]] = []
        self._listeners: list[Callable[[], None]] = []
        self._again = False
        self._task: asyncio.Task | None = None
        self._asking: asyncio.Task | None = None
        self.items: list[dict[str, Any]] = []
        self.ask: Callable[[str, str], Any] | None = None  # KI, falls eingerichtet
        self.look: Callable[..., Any] | None = None  # KI, die Bilder versteht
        self.can_look: Callable[[], bool] = lambda: False

    async def load(self) -> None:
        data = await self._store.async_load() or {}
        self._seen, self._corrected, self._guesses = data.get("seen", {}), data.get("corrected", {}), data.get("guesses", {})
        self._fixed, self._special = data.get("fixed", {}), data.get("special", {})
        async_track_time_change(self._hass, self._midnight, hour=0, minute=0, second=5)

    def _save(self) -> None:
        self._store.async_delay_save(lambda: {"seen": self._seen, "corrected": self._corrected, "guesses": self._guesses,
                                               "fixed": self._fixed, "special": self._special}, 1)

    @callback
    def _midnight(self, _: Any) -> None:
        for entry in self._seen.values():  # hat die KI gestern nicht geantwortet, heute noch einmal fragen
            entry.pop("asked", None)
        self._changed()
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
        limit = (dt_util.now().date() + timedelta(days=self.soon_days)).isoformat()
        return sum(bool(i["due"]) and i["due"] <= limit for i in self.items)

    @property
    def soon_days(self) -> int:
        return self._special.get("soon", SOON_DAYS)

    def life(self, name: str) -> int | None:
        return shelf_life(name, self.learned, {k: v["days"] for k, v in self._fixed.items()}, self._special)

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
                    found = parse(name, today, self.life)
                    values: dict[str, Any] = {}
                    if len(found) == 1 and found[0]["due"]:
                        due, guess = found[0]["due"], found[0]["estimated"]
                        if not guess and found[0]["name"] != name:  # "Milch bis 5.1."
                            name = values["rename"] = found[0]["name"]
                    elif len(found) != 1 and (days := self.life(name)):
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
            if not due and not entry.get("mine") and self.life(name) is None and key(name) not in self._guesses and not entry.get("asked"):
                unknown[uid] = name
            view.append({"uid": uid, "name": name, "due": due, "estimated": guess, "long": not due and self.life(name) == LONG,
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

    async def add(self, text: str | list[dict[str, Any]], dry_run: bool) -> dict[str, Any]:
        self.attach()
        if not self._entity:
            raise HomeAssistantError("Bitte zuerst in den Einstellungen der Integration eine Vorratsliste auswählen.")
        today = dt_util.now().date()
        if isinstance(text, str):
            items = parse(text, today, self.life)
        else:
            items = [self._item(i["name"], i.get("due"), today) for i in text]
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

    def _item(self, name: str, due: date | None, today: date) -> dict[str, Any]:
        """Ein Artikel, dessen Name schon feststeht, z. B. vom Foto."""
        days = (due - today).days if due else self.life(name)
        guessed = not due and bool(days)
        if guessed:
            due = today + timedelta(days=days)
        return {"name": name, "due": due.isoformat() if due else None, "days": days if due else None, "estimated": guessed, "known": days is not None}

    async def read_photo(self, pictures: list[bytes]) -> dict[str, Any]:
        """Lebensmittel auf Fotos erkennen. Eingetragen wird erst, was jemand bestätigt."""
        if not self.look or not self.can_look():
            raise HomeAssistantError("Bitte zuerst in den Einstellungen der Integration eine KI mit Bilderkennung wählen.")
        today = dt_util.now().date()
        found = await self.look(pictures, "Lebensmittel erkennen", build_food(self._hass.config.language), lambda answer: parse_food(answer, today))
        have = {key(i["name"]) for i in self.items}
        items = []
        for food in found:
            item = self._item(food["name"], date.fromisoformat(food["due"]) if food["due"] else None, today)
            items.append({**item, "read": bool(food["due"]), "long": item["known"] and not item["due"],
                          "ask": not item["known"] and self.ask is not None, "there": key(food["name"]) in have})
        return {"items": items}

    def shelf(self) -> dict[str, Any]:
        """Alles für die Einstellungsseite: eingebaut, selbst festgelegt, gelernt."""
        built_in = foods(self._hass.config.language)
        known = {f["key"] for f in built_in}
        rows = [{**f, "default": f["days"], "days": self._fixed.get(f["key"], f)["days"], "own": f["key"] in self._fixed} for f in built_in]
        rows += [{"key": k, "name": v["name"], "days": v["days"], "default": None, "own": True, "quick": False} for k, v in self._fixed.items() if k not in known]
        names = {f["key"]: f["name"] for f in built_in} | {key(e["name"]): e["name"] for e in self._seen.values()}
        learned = [{"key": k, "name": names.get(k, k.title()), "days": d, "by": "you" if self._corrected.get(k) else "ai"}
                   for k, d in self.learned.items() if k not in self._fixed]
        return {"foods": rows, "learned": sorted(learned, key=lambda r: r["name"]),
                "special": SPECIAL | {"soon": SOON_DAYS} | self._special, "special_default": SPECIAL | {"soon": SOON_DAYS}}

    async def set_shelf(self, name: str | None, days: int | None, special: str | None) -> dict[str, Any]:
        """Eine Haltbarkeit festlegen; ohne ``days`` wieder die eingebaute benutzen."""
        if special:
            if days is None:
                self._special.pop(special, None)
            else:
                self._special[special] = days
        elif name and (k := key(name)):
            if days is None:
                self._fixed.pop(k, None)
                self._corrected.pop(k, None)
                self._guesses.pop(k, None)
            else:
                self._fixed[k] = {"name": name.strip()[:1].upper() + name.strip()[1:80], "days": days}
        else:
            raise HomeAssistantError("Bitte ein Lebensmittel angeben.")
        self._save()
        await self._apply()
        return self.shelf()

    async def _apply(self) -> None:
        """Neue Haltbarkeiten auch für schon Eingetragenes übernehmen, solange das Datum nur geschätzt war."""
        for item in await self._open() or [] if self._entity else []:
            entry = self._seen.get(item["uid"])
            if not entry or entry.get("mine") or item.get("description") not in (NOTE, None, "") or _due(item) != entry["due"]:
                continue
            if entry["due"] and item.get("description") != NOTE:
                continue  # Datum von der Packung
            days = self.life(item["summary"].strip())
            due = (date.fromisoformat(entry["since"]) + timedelta(days=days)).isoformat() if days else None
            if due and due != entry["due"]:
                entry["due"] = due
                await self._set(item["uid"], due_date=due, description=NOTE)
        self._changed()
        self._notify()

    def attributes(self) -> dict[str, Any]:
        camera = self.option(CONF_FRIDGE_CAMERA)
        return {"items": self.items, "list": self._entity, "shopping_list": self.option(CONF_SHOPPING), "soon_days": self.soon_days,
                "photos": self.can_look(), "camera": camera if self.can_look() else ""}


async def ensure_stock(hass: HomeAssistant) -> Stock:
    data = hass.data.setdefault(DOMAIN, {})
    if DATA_STOCK not in data:
        data[DATA_STOCK] = Stock(hass)
        await data[DATA_STOCK].load()
    return data[DATA_STOCK]


_DAYS = vol.All(vol.Coerce(int), vol.Range(min=0, max=3650))


def register_stock_service(hass: HomeAssistant, ask: Callable[[str, str], Any], has_ai: Callable[[], bool],
                           look: Callable[..., Any], can_look: Callable[[], bool]) -> None:
    stock: Stock = hass.data[DOMAIN][DATA_STOCK]
    stock.look, stock.can_look = look, can_look

    @callback
    def started(_: HomeAssistant) -> None:  # erst jetzt sind die KI-Entitäten sicher da
        stock.attach()
        stock._changed()
        stock._notify()

    async_at_started(hass, started)

    async def read_photo(call: ServiceCall) -> ServiceResponse:
        photos: Photos = hass.data[DOMAIN][DATA_PHOTOS]
        stock.ask = ask if has_ai() else None
        if names := call.data[ATTR_PHOTOS]:
            try:
                return await stock.read_photo(await photos.load(names))
            finally:
                await photos.remove(names)
        if not (camera := call.data.get("camera") or stock.option(CONF_FRIDGE_CAMERA)):
            raise HomeAssistantError("Bitte Fotos angeben oder in den Einstellungen eine Kühlschrank-Kamera wählen.")
        try:
            picture = await hass.async_add_executor_job(clean_photo, await snapshot(hass, camera))
        except (OSError, ValueError, SyntaxError) as err:
            raise HomeAssistantError(f"{camera} liefert kein lesbares Bild.") from err
        return await stock.read_photo([picture])

    async def get_shelf(call: ServiceCall) -> ServiceResponse:
        return stock.shelf()

    async def set_shelf(call: ServiceCall) -> ServiceResponse:
        return await stock.set_shelf(call.data.get("name"), call.data.get("days"), call.data.get("special"))

    hass.services.async_register(DOMAIN, SERVICE_READ_PHOTO, read_photo, supports_response=SupportsResponse.ONLY, schema=vol.Schema({
        vol.Optional(ATTR_PHOTOS, default=[]): vol.All(cv.ensure_list, [cv.matches_regex(r"^[0-9a-f]{32}$")], vol.Length(max=MAX_PHOTOS)),
        vol.Optional("camera"): cv.entity_domain(["camera", "image"])}))
    hass.services.async_register(DOMAIN, SERVICE_GET_SHELF, get_shelf, supports_response=SupportsResponse.ONLY, schema=vol.Schema({}))
    hass.services.async_register(DOMAIN, SERVICE_SET_SHELF, set_shelf, supports_response=SupportsResponse.OPTIONAL, schema=vol.Schema({
        vol.Exclusive("name", "what"): vol.All(cv.string, vol.Length(min=1, max=80)),
        vol.Exclusive("special", "what"): vol.In([*SPECIAL, "soon"]), vol.Optional("days"): vol.Any(None, _DAYS)}))

    async def add(call: ServiceCall) -> ServiceResponse:
        stock.ask = ask if has_ai() else None
        return await stock.add(call.data["items"], call.data[ATTR_DRY_RUN])

    stock.ask = ask if has_ai() else None
    hass.services.async_register(DOMAIN, SERVICE_ADD_TO_PANTRY, add, supports_response=SupportsResponse.OPTIONAL, schema=vol.Schema({
        vol.Required("items"): vol.Any(
            vol.All(list, vol.Length(max=100), [{vol.Required("name"): vol.All(cv.string, vol.Length(min=1, max=120)), vol.Optional("due"): vol.Any(None, cv.date)}]),
            vol.All(cv.string, vol.Length(max=2000))),
         vol.Optional(ATTR_DRY_RUN, default=False): cv.boolean}))
