"""Dienste zum Verwalten eigener Rezepte (auflisten, ansehen, ändern, löschen)."""
from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv

from .const import (
    ATTR_ADD_SETTINGS,
    ATTR_AI_TASK,
    ATTR_INSTRUCTION,
    ATTR_RECIPE,
    ATTR_RECIPE_ID,
    CONF_SHOPPING,
    CONF_STT,
    DOMAIN,
    SERVICE_DELETE_RECIPE,
    SERVICE_GET_RECIPE,
    SERVICE_LIST_RECIPES,
    SERVICE_SHOPPING,
    SERVICE_SUGGEST_CHANGE,
    SERVICE_UPDATE_RECIPE,
)
from .mcbridge import build_payload, recipe_from_api
from .mcbridge.client import McApiError
from .mcbridge.models import Recipe
from .mcbridge.shopping import plan
from .mcbridge.edit import (
    MAX_WISH,
    adapted,
    build_adapt_instructions,
    build_change_instructions,
    changes,
    from_edit,
    not_editable,
    parse_change,
    summary,
    to_edit,
)

_LOGGER = logging.getLogger(__name__)
_ID = {vol.Required(ATTR_RECIPE_ID): vol.Coerce(int)}


def _wish(data: dict[str, Any]) -> str | None:
    if not data.get(ATTR_INSTRUCTION) and not data.get(ATTR_ADD_SETTINGS):
        raise HomeAssistantError("Bitte 'instruction' oder 'add_settings' angeben")
    return data.get(ATTR_INSTRUCTION)


async def _load(client: Any, recipe_id: int) -> dict[str, Any]:
    data = await client.get_own_recipe(recipe_id)
    if data.get("status") == "trash":
        raise HomeAssistantError("Dieses Rezept wurde gelöscht")
    return data


async def _load_editable(client: Any, recipe_id: int) -> dict[str, Any]:
    data = await _load(client, recipe_id)
    if reason := not_editable(data):
        raise HomeAssistantError(f"{reason} Bitte auf monsieur-cuisine.com bearbeiten.")
    return data


async def list_recipes(client: Any) -> dict[str, Any]:
    recipes = [summary(r) for r in await client.all_own_recipes()]
    return {"recipes": sorted(recipes, key=lambda r: r["updated"], reverse=True)}


async def get_recipe(client: Any, recipe_id: int) -> dict[str, Any]:
    data = await _load(client, recipe_id)
    return {**summary(data), "not_editable": not_editable(data), "recipe": to_edit(recipe_from_api(data))}


async def update_recipe(client: Any, recipe_id: int, edit: dict[str, Any]) -> dict[str, Any]:
    data = await _load_editable(client, recipe_id)
    old = recipe_from_api(data)
    try:
        new = from_edit(edit, old)
    except ValueError as err:
        raise HomeAssistantError(str(err)) from err
    diff = changes(old, new)
    if diff:
        # Status und Bild bleiben, sonst verschwände das Rezept vom Gerät
        await client.update_recipe(recipe_id, build_payload(new, status=data["status"], existing=data))
    return {"recipe_id": recipe_id, "title": new.title, "changes": diff, "warnings": new.warnings}


async def change_with_ai(old: Recipe, wish: str | None, entities: list[str], ask: Any) -> Recipe:
    """KI der Reihe nach fragen. Ohne Wunsch: Maschinenstufen ergänzen."""
    if not entities:
        raise HomeAssistantError("Bitte zuerst in den Einstellungen der Integration eine KI auswählen.")
    edit = to_edit(old)
    instructions = build_change_instructions(edit, wish) if wish else build_adapt_instructions(edit)
    error = ""
    for entity_id in entities:
        try:
            answer = await ask(entity_id, "Rezept ändern", instructions)
            return from_edit(parse_change(answer), old) if wish else adapted(answer, old)
        except (ValueError, HomeAssistantError, TimeoutError) as err:
            error = str(err) or "Die KI hat nicht rechtzeitig geantwortet"
            _LOGGER.warning("MC: Änderungsvorschlag von %s unbrauchbar: %s", entity_id, error)
    raise HomeAssistantError(f"Die KI hat keinen brauchbaren Vorschlag geliefert: {error}")


async def suggest_change(client: Any, recipe_id: int, wish: str | None, entities: list[str], ask: Any) -> dict[str, Any]:
    """Änderung per KI vorschlagen. Gespeichert wird nichts."""
    old = recipe_from_api(await _load_editable(client, recipe_id))
    new = await change_with_ai(old, wish, entities, ask)
    return {"recipe_id": recipe_id, "recipe": to_edit(new), "changes": changes(old, new), "warnings": new.warnings}


def _option(hass: HomeAssistant, key: str) -> str:
    return next((e.options[key] for e in hass.config_entries.async_entries(DOMAIN) if e.options.get(key)), "")


async def put_on_list(hass: HomeAssistant, title: str, ingredients: list[dict[str, Any]]) -> int:
    """Zutaten auf die gewählte Einkaufsliste setzen, Vorhandenes ergänzen → Anzahl geänderter Artikel."""
    entity_id = _option(hass, CONF_SHOPPING)
    if not entity_id:
        raise HomeAssistantError("Bitte zuerst in den Einstellungen der Integration eine Einkaufsliste auswählen.")
    state = hass.states.get(entity_id)
    if state is None or state.state == "unavailable":
        raise HomeAssistantError(f"Die Einkaufsliste {entity_id} ist nicht verfügbar")
    target = {"entity_id": entity_id}
    answer = await hass.services.async_call("todo", "get_items", {**target, "status": ["needs_action"]},
                                            blocking=True, return_response=True)
    items = ((answer or {}).get(entity_id) or {}).get("items") or []
    notes = int(state.attributes.get("supported_features") or 0) & 64  # Liste kennt Beschreibungen
    todo = plan(items, title, ingredients)
    if not notes:
        # Schon vorhandene Artikel lassen sich ohne Notiz nicht ergänzen
        todo = [t for t in todo if not t.get("uid")]
    for entry in todo:
        if uid := entry.get("uid"):
            await hass.services.async_call("todo", "update_item", {**target, "item": uid, "description": entry["note"]}, blocking=True)
        else:
            data = {"item": entry["name"], "description": entry["note"]} if notes else {"item": f"{entry['name']} ({entry['note']})"}
            await hass.services.async_call("todo", "add_item", {**target, **data}, blocking=True)
    return len(todo)


async def shop_recipe(hass: HomeAssistant, client: Any, recipe_id: int) -> dict[str, Any]:
    recipe = recipe_from_api(await _load(client, recipe_id))
    count = await put_on_list(hass, recipe.title, [
        {"name": i.name, "amount": i.amount, "unit": i.unit} for g in recipe.groups for i in g.ingredients])
    return {"recipe_id": recipe_id, "title": recipe.title, "items": count}


async def delete_recipe(client: Any, recipe_id: int) -> dict[str, Any]:
    data = await _load(client, recipe_id)
    await client.delete_recipe(recipe_id)
    return {"recipe_id": recipe_id, "title": summary(data)["title"], "deleted": True}


def register_manage_services(hass: HomeAssistant, account: Any, ai_entities: Any, ask_ai: Any) -> None:
    def register(name: str, schema: dict, action: Any, response: SupportsResponse, writes: bool = False) -> None:
        async def handler(call: ServiceCall) -> ServiceResponse:
            data = account(hass)
            try:
                result = await action(data["client"], call.data)
            except McApiError as err:
                raise HomeAssistantError(f"Monsieur Cuisine: {err}") from err
            if writes:
                await data["coordinator"].async_request_refresh()
            return result

        hass.services.async_register(DOMAIN, name, handler, schema=vol.Schema(schema), supports_response=response)

    def ask(entity_id: str, task: str, instructions: str) -> Any:
        return ask_ai(hass, entity_id, task, instructions)

    async def listing(client: Any) -> dict[str, Any]:
        # Damit die Karte nur zeigt, was eingerichtet ist
        return {**await list_recipes(client), "features": {
            "ai": bool(ai_entities(hass, None)), "speech": _option(hass, CONF_STT), "shopping_list": bool(_option(hass, CONF_SHOPPING))}}

    register(SERVICE_LIST_RECIPES, {}, lambda c, d: listing(c), SupportsResponse.ONLY)
    register(SERVICE_SHOPPING, _ID, lambda c, d: shop_recipe(hass, c, d[ATTR_RECIPE_ID]), SupportsResponse.OPTIONAL)
    register(SERVICE_GET_RECIPE, _ID, lambda c, d: get_recipe(c, d[ATTR_RECIPE_ID]), SupportsResponse.ONLY)
    register(SERVICE_UPDATE_RECIPE, {**_ID, vol.Required(ATTR_RECIPE): dict},
             lambda c, d: update_recipe(c, d[ATTR_RECIPE_ID], d[ATTR_RECIPE]), SupportsResponse.OPTIONAL, writes=True)
    register(SERVICE_SUGGEST_CHANGE,
             {**_ID, vol.Exclusive(ATTR_INSTRUCTION, "wunsch"): vol.All(cv.string, vol.Length(min=1, max=MAX_WISH)),
              vol.Exclusive(ATTR_ADD_SETTINGS, "wunsch"): cv.boolean,
              vol.Optional(ATTR_AI_TASK): cv.entities_domain("ai_task")},
             lambda c, d: suggest_change(c, d[ATTR_RECIPE_ID], _wish(d),
                                         ai_entities(hass, d.get(ATTR_AI_TASK)), ask), SupportsResponse.ONLY)
    register(SERVICE_DELETE_RECIPE, _ID, lambda c, d: delete_recipe(c, d[ATTR_RECIPE_ID]),
             SupportsResponse.OPTIONAL, writes=True)
