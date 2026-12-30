"""Mahlzeiten planen: Rezepte im Wochenplaner des Kontos (also auch auf der Maschine), anderes im eigenen Kalender."""
from __future__ import annotations

import logging
import re
from datetime import date, datetime, time, timedelta
from typing import Any

from homeassistant.components.calendar import CalendarEntity
from homeassistant.components.calendar.const import DATA_COMPONENT
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from .const import DATA_ACCOUNT, PLANNER_WINDOW_DAYS
from .mcbridge.account import planner_meals

_LOGGER = logging.getLogger(__name__)


def find_recipe(title: str, recipes: list[dict[str, Any]], loose: bool = True) -> dict[str, Any] | None:
    """Eigenes Rezept zum Namen: erst genau, dann eindeutig über alle Wörter."""
    def plain(text: str) -> str:
        return " ".join(re.findall(r"\w+", text.lower()))

    wanted = plain(title)
    if exact := [r for r in recipes if plain(r["title"]) == wanted]:
        return exact[0]
    hits = [r for r in recipes if wanted and all(w in plain(r["title"]) for w in wanted.split())] if loose else []
    return hits[0] if len(hits) == 1 else None


def _own_calendar(hass: HomeAssistant, entity_id: str) -> CalendarEntity | None:
    component = hass.data.get(DATA_COMPONENT)
    return component.get_entity(entity_id) if component and entity_id else None


async def get_plan(hass: HomeAssistant, account: dict[str, Any], calendar: str, days: int) -> dict[str, Any]:
    today = dt_util.now().date()
    end = today + timedelta(days=days)
    meals = [m for m in planner_meals((account[DATA_ACCOUNT].data or {}).get("planner")) if today.isoformat() <= m["date"] < end.isoformat()]
    own = _own_calendar(hass, calendar)
    if own:
        zone = dt_util.get_default_time_zone()
        try:
            events = await own.async_get_events(hass, datetime.combine(today, time(), zone), datetime.combine(end, time(), zone))
        except HomeAssistantError as err:
            _LOGGER.warning("MC: Kalender %s nicht lesbar: %s", calendar, err)
            events = []
        for e in events:
            day = dt_util.as_local(e.start).date() if isinstance(e.start, datetime) else e.start
            meals.append({"id": f"cal:{e.uid}" if e.uid else "", "date": max(day, today).isoformat(), "title": e.summary, "recipe_id": None, "image": "", "minutes": 0})
    return {"today": today.isoformat(), "meals": sorted(meals, key=lambda m: m["date"]), "calendar": bool(own)}


async def plan_recipe(account: dict[str, Any], recipe_id: int, day: date) -> None:
    planner = account[DATA_ACCOUNT]
    if any(m["recipe_id"] == recipe_id and m["date"] == day.isoformat() for m in planner_meals((planner.data or {}).get("planner"))):
        return  # steht schon da
    await account["client"].add_to_planner(recipe_id, day.isoformat())
    await planner.async_refresh()


async def plan_meal(hass: HomeAssistant, account: dict[str, Any], calendar: str, recipes: Any,
                    day: date, recipe_id: int | None, title: str) -> dict[str, Any]:
    if day < dt_util.now().date():
        raise HomeAssistantError("Dieser Tag ist schon vorbei.")
    if not recipe_id and not title.strip():
        raise HomeAssistantError("Bitte ein Rezept oder einen Namen angeben.")
    if not recipe_id and (hit := find_recipe(title, await recipes(), loose=False)):
        recipe_id = hit["id"]
    if recipe_id:
        await plan_recipe(account, recipe_id, day)
    else:
        if not _own_calendar(hass, calendar):
            raise HomeAssistantError("Dazu gibt es kein Rezept. Für andere Mahlzeiten bitte in den Einstellungen einen Kalender wählen.")
        await hass.services.async_call("calendar", "create_event", {
            "entity_id": calendar, "summary": title.strip(), "start_date": day.isoformat(),
            "end_date": (day + timedelta(days=1)).isoformat()}, blocking=True)
    return {"date": day.isoformat(), "synced": bool(recipe_id),
            **await get_plan(hass, account, calendar, PLANNER_WINDOW_DAYS)}


async def unplan_meal(hass: HomeAssistant, account: dict[str, Any], calendar: str, meal_id: str) -> dict[str, Any]:
    source, _, uid = meal_id.partition(":")
    if source == "wp" and uid.isdigit():
        await account["client"].remove_from_planner([int(uid)])
        await account[DATA_ACCOUNT].async_refresh()
    elif source == "cal" and uid and (own := _own_calendar(hass, calendar)):
        await own.async_delete_event(uid)
    else:
        raise HomeAssistantError("Diese Mahlzeit lässt sich hier nicht entfernen.")
    return await get_plan(hass, account, calendar, PLANNER_WINDOW_DAYS)
