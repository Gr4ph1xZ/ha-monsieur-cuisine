"""Was kann ich kochen? Eigene Rezepte und der Katalog, passend zu Zutaten oder zum Vorrat."""
from __future__ import annotations

import logging
from datetime import date
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from .extras import Extras
from .mcbridge import recipe_from_api
from .mcbridge.catalog import candidates, catalog_summary, clean, names, rate, recipe_from_catalog
from .mcbridge.client import McApiError

_LOGGER = logging.getLogger(__name__)
SOON_DAYS = 3
MAX_WANTED = 6
_DETAILS = 12
_CACHE = 300


async def get_stock(hass: HomeAssistant, entity_id: str) -> list[dict[str, Any]]:
    """Vorratsliste, das Dringendste zuerst. ``days``: Tage bis zum Ablauf, sonst None."""
    state = hass.states.get(entity_id) if entity_id else None
    if state is None or state.state == "unavailable":
        return []
    answer = await hass.services.async_call("todo", "get_items", {"entity_id": entity_id, "status": ["needs_action"]},
                                            blocking=True, return_response=True)
    today, out = dt_util.now().date(), []
    for item in ((answer or {}).get(entity_id) or {}).get("items") or []:
        if not (item.get("summary") or "").strip():
            continue
        try:
            days = (date.fromisoformat(str(item.get("due"))[:10]) - today).days if item.get("due") else None
        except ValueError:
            days = None
        out.append({"name": item["summary"].strip(), "days": days})
    return sorted(out, key=lambda i: (i["days"] is None, i["days"] or 0))


def urgent(stock: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Bald fällig. Schon Abgelaufenes wird nie von selbst zum Kochen vorgeschlagen."""
    return [i for i in stock if i["days"] is not None and 0 <= i["days"] <= SOON_DAYS]


async def fill_index(client: Any, extras: Extras, recipes: list[dict[str, Any]]) -> None:
    """Zutaten der eigenen Rezepte merken, damit die Suche sie kennt. Lädt nur Neues und Geändertes."""
    new = {}
    for r in recipes:
        if extras.ingredients(r["id"], r["updated"]) is None:
            try:
                new[r["id"]] = r["updated"], names(recipe_from_api(await client.get_own_recipe(r["id"])))
            except McApiError as err:
                _LOGGER.debug("MC: Zutaten von %s nicht lesbar: %s", r["id"], err)
    await extras.set_ingredients(new, {r["id"] for r in recipes})


async def _catalog(client: Any, cache: dict[int, dict[str, Any]], wanted: list[str], device: str) -> list[dict[str, Any]]:
    terms = [clean(w) for w in wanted]
    queries = ([" ".join(terms[:3])] if len(terms) > 1 else []) + terms[:4]
    lists = [await client.search_catalog(q, device) for q in dict.fromkeys(queries)]
    out = []
    for hit in candidates(lists, _DETAILS):
        if (data := cache.get(hit["id"])) is None:
            try:
                data = await client.get_recipe(hit["id"])
            except McApiError as err:
                _LOGGER.debug("MC: Katalogrezept %s nicht lesbar: %s", hit["id"], err)
                continue
            while len(cache) >= _CACHE:
                cache.pop(next(iter(cache)))
            cache[hit["id"]] = data
        fit = rate(wanted, names(recipe_from_catalog(data)))
        if fit["uses"]:
            out.append({**catalog_summary(hit), **fit})
    return sorted(out, key=lambda r: (-len(r["uses"]), len(r["missing"]), -r["rating"] * min(r["ratings"], 50)))


async def suggest_recipes(hass: HomeAssistant, client: Any, extras: Extras, recipes: list[dict[str, Any]], stock: list[dict[str, Any]],
                          wanted: list[str], cache: dict[int, dict[str, Any]], device: str) -> dict[str, Any]:
    wanted = list(dict.fromkeys(w.strip() for w in wanted if w.strip()))
    if not wanted:  # was bald abläuft, sonst der ganze Vorrat
        wanted = [i["name"] for i in (urgent(stock) or [i for i in stock if i["days"] is None or i["days"] >= 0])]
    wanted = wanted[:MAX_WANTED]
    if not wanted:
        raise HomeAssistantError("Bitte mindestens eine Zutat angeben oder den Vorrat füllen.")
    await fill_index(client, extras, recipes)
    own = [{**r, **rate(wanted, extras.ingredients(r["id"], r["updated"]) or [])} for r in recipes]
    own = sorted((r for r in own if r["uses"]), key=lambda r: (-len(r["uses"]), len(r["missing"])))
    result: dict[str, Any] = {"ingredients": wanted, "own": own, "catalog": [], "problem": ""}
    try:
        result["catalog"] = await _catalog(client, cache, wanted, device)
    except (McApiError, TimeoutError) as err:
        _LOGGER.warning("MC: Katalogsuche fehlgeschlagen: %s", err)
        result["problem"] = "Der Monsieur-Cuisine-Katalog antwortet gerade nicht."
    return result
