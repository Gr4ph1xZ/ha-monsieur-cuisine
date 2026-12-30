"""Dienste zum Verwalten eigener Rezepte (auflisten, ansehen, ändern, löschen)."""
from __future__ import annotations

import logging
import re
from typing import Any

import voluptuous as vol

from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.util.dt import utcnow

from .const import (
    ATTR_ADD_SETTINGS,
    ATTR_AI_TASK,
    ATTR_CATALOG,
    ATTR_DRY_RUN,
    ATTR_INSTRUCTION,
    ATTR_RECIPE,
    ATTR_RECIPE_ID,
    ATTR_SELECTED,
    ATTR_URL,
    CONF_MACHINE_METER,
    CONF_MACHINE_PLUG,
    CONF_MEALS,
    CONF_PANTRY,
    CONF_SHOPPING,
    CONF_STT,
    DATA_CATALOG,
    DATA_EXTRAS,
    DATA_LIVE,
    DOMAIN,
    PLANNER_WINDOW_DAYS,
    SERVICE_APPLIANCE,
    SERVICE_CREATE_VERSIONS,
    SERVICE_DELETE_RECIPE,
    SERVICE_GET_PLAN,
    SERVICE_GET_RECIPE,
    SERVICE_LIST_RECIPES,
    SERVICE_PLAN_MEAL,
    SERVICE_REFRESH_PICTURES,
    SERVICE_SHOPPING,
    SERVICE_SUGGEST_CHANGE,
    SERVICE_SUGGEST_RECIPES,
    SERVICE_UNPLAN_MEAL,
    SERVICE_UPDATE_RECIPE,
    SERVICE_WAKE,
)
from .appliances import appliances, set_appliance
from .extras import Extras, basis
from .mcbridge import build_payload, recipe_from_api
from .mcbridge.appliances import suggest
from .mcbridge.catalog import catalog_summary, recipe_from_catalog
from .mcbridge.client import McApiError
from .mcbridge.models import Recipe
from .mcbridge.estimate import apply_estimate, apply_times, build_estimate, build_times, gaps, needs_estimate, steps_without_time, without_amount
from .mcbridge.sources import minutes_in_steps
from .power import powered_off, restart, wait_for
from .meals import get_plan, plan_meal, unplan_meal
from .pantry import fill_index, get_stock, suggest_recipes, urgent
from .mcbridge.shopping import learn, plan, suggestions
from .mcbridge.wish import excluded, left_over, related
from .mcbridge.translator import make_title
from .mcbridge.edit import (
    ESTIMATED,
    MAX_WISH,
    adapted,
    add_missing_scales,
    build_adapt_instructions,
    build_change_instructions,
    changes,
    from_edit,
    has_machine_steps,
    made_classic,
    mark_estimates,
    name_amounts,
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


def _extras(hass: HomeAssistant) -> Extras:
    return hass.data[DOMAIN][DATA_EXTRAS]


async def _from_catalog(hass: HomeAssistant, client: Any, recipe_id: int, catalog: bool) -> dict[str, Any] | None:
    """Katalogrezept, falls es keines der eigenen ist. Der Wochenplaner enthält beides, ohne es zu unterscheiden."""
    if not catalog:
        if _extras(hass).is_own(recipe_id):
            return None
        try:
            await client.get_own_recipe(recipe_id)
            return None
        except McApiError:
            pass
    return hass.data[DOMAIN].get(DATA_CATALOG, {}).get(recipe_id) or await client.get_recipe(recipe_id)


async def get_recipe(hass: HomeAssistant, client: Any, recipe_id: int, catalog: bool = False) -> dict[str, Any]:
    if data := await _from_catalog(hass, client, recipe_id, catalog):
        edit = to_edit(recipe_from_catalog(data))
        return {**catalog_summary(data), "catalog": True, "recipe": edit, "classic": [], "pictures": [], "video": "", "clip": "",
                "private": True, "outdated": False, "appliances": suggest(edit["steps"], appliances(hass)),
                "not_editable": "Dieses Rezept stammt aus dem Monsieur-Cuisine-Katalog. Eingeplant steht es im Wochenplaner der Maschine."}
    data = await _load(client, recipe_id)
    recipe = recipe_from_api(data)
    edit, view, devices = to_edit(recipe), _extras(hass).view(recipe_id, recipe), appliances(hass)
    view["classic"] = [{**s, "appliance": a} for s, a in zip(view["classic"], suggest(view["classic"], devices), strict=True)]
    return {**summary(data), "not_editable": not_editable(data), "recipe": edit, **view, "appliances": suggest(edit["steps"], devices)}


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


async def ask_version(base: Recipe, entities: list[str], ask: Any, classic: bool = False) -> Recipe:
    """Maschinen- oder klassische Version schreiben lassen. Bei Fehlern darf jede KI einmal nachbessern."""
    if not entities:
        raise HomeAssistantError("Bitte zuerst in den Einstellungen der Integration eine KI auswählen.")
    error = ""
    best: tuple[list[str], Recipe] | None = None
    for entity_id in entities:
        problem = ""
        for _ in range(2):
            try:
                answer = await ask(entity_id, "Rezept umschreiben", build_adapt_instructions(to_edit(base), classic, problem))
                new = made_classic(answer, base) if classic else adapted(answer, base)
                missing = gaps(new, base)
                if best is None or len(missing) < len(best[0]):
                    best = missing, new
                if not missing:
                    return new
                problem = "; ".join(missing)[:300]
                _LOGGER.info("MC: Version von %s hat Lücken: %s", entity_id, problem)
            except ValueError as err:
                error = problem = str(err)[:200]
                _LOGGER.warning("MC: Version von %s unbrauchbar: %s", entity_id, error)
            except (HomeAssistantError, TimeoutError) as err:
                error = str(err) or "Die KI hat nicht rechtzeitig geantwortet"
                _LOGGER.warning("MC: Keine Version von %s: %s", entity_id, error)
                break
        if best:  # brauchbar, wenn auch nicht lückenlos
            best[1].warnings += [f"Bitte prüfen: {m}." for m in best[0] if "keinem Schritt" in m]
            return best[1]
    raise HomeAssistantError(f"Die KI hat keine brauchbare Version geliefert: {error}")


async def estimate_amounts(recipe: Recipe, entities: list[str], ask: Any) -> bool:
    """Fehlende Mengen in ``recipe`` schätzen und markieren. Gelingt das nicht, bleibt das Rezept, wie es ist."""
    if not needs_estimate(recipe):
        return False
    for entity_id in entities:
        for _ in range(2):
            try:
                return apply_estimate(await ask(entity_id, "Mengen schätzen", build_estimate(recipe)), recipe) > 0
            except ValueError as err:
                _LOGGER.warning("MC: Schätzung von %s unbrauchbar: %s", entity_id, err)
            except (HomeAssistantError, TimeoutError) as err:
                _LOGGER.warning("MC: Keine Schätzung von %s: %s", entity_id, err or "Zeitüberschreitung")
                break
    names = ", ".join(i.name for i in without_amount(recipe))
    recipe.warnings.append(f"Diese Mengen fehlen und konnten nicht geschätzt werden: {names}.")
    return False


async def estimate_times(recipe: Recipe, entities: list[str], ask: Any) -> None:
    """Fehlende Zeiten und Temperaturen ergänzen und als geschätzt markieren."""
    if not steps_without_time(recipe):
        return
    for entity_id in entities:
        try:
            apply_times(await ask(entity_id, "Zeiten schätzen", build_times(recipe)), recipe)
            return
        except (ValueError, HomeAssistantError, TimeoutError) as err:
            _LOGGER.warning("MC: Keine Zeiten von %s: %s", entity_id, err or "Zeitüberschreitung")


async def create_classic(machine: Recipe, entities: list[str], ask: Any) -> Recipe:
    return await ask_version(machine, entities, ask, classic=True)


async def create_versions(hass: HomeAssistant, client: Any, recipe_id: int, entities: list[str], ask: Any) -> dict[str, Any]:
    """Einem vorhandenen Rezept die fehlende Version geben; sind beide da, die Maschinenversion neu schreiben. Der bisherige Text bleibt als klassische Version erhalten."""
    data = await _load_editable(client, recipe_id)
    recipe, extras = recipe_from_api(data), _extras(hass)
    entry = extras.get(recipe_id)
    if entry.get("private"):
        raise HomeAssistantError("Cookidoo-Rezepte werden nie an eine KI geschickt, deshalb gibt es hier nur eine Version.")
    for step in recipe.steps:
        if step.title.endswith("…") and step.description:  # von früheren Versionen abgeschnitten
            step.title = make_title(step.description)
    fresh = bool(entry.get("classic")) and entry.get("basis") == basis(recipe)
    estimated = await estimate_amounts(recipe, entities, ask)
    if has_machine_steps(recipe) and not fresh:
        machine, classic = recipe, await create_classic(recipe, entities, ask)
        if estimated:
            add_missing_scales(machine)
            name_amounts(machine)
            mark_estimates(machine)
            await client.update_recipe(recipe_id, build_payload(machine, status=data["status"], existing=data))
    else:
        classic = recipe
        if fresh:  # die Maschinenversion neu schreiben
            classic = from_edit({"steps": [{**s, "setting": None} for s in entry["classic"]]}, recipe)
        await estimate_times(classic, entities, ask)
        machine = await ask_version(classic, entities, ask)
        if any(f"({ESTIMATED})" in s.description for s in classic.steps):
            machine.ready_in_min = max(machine.ready_in_min, machine.preparation_min + minutes_in_steps(machine))
        await client.update_recipe(recipe_id, build_payload(machine, status=data["status"], existing=data))
    await extras.set_versions(recipe_id, machine, classic)
    return {**await get_recipe(hass, client, recipe_id), "warnings": machine.warnings}


async def change_with_ai(old: Recipe, wish: str | None, entities: list[str], ask: Any) -> Recipe:
    """KI der Reihe nach fragen. Ohne Wunsch: Maschinenstufen ergänzen."""
    if not entities:
        raise HomeAssistantError("Bitte zuerst in den Einstellungen der Integration eine KI auswählen.")
    if not wish:
        return await ask_version(old, entities, ask)
    instructions = build_change_instructions(to_edit(old), wish)
    error = ""
    for entity_id in entities:
        try:
            answer = await ask(entity_id, "Rezept ändern", instructions)
            return from_edit(parse_change(answer), old)
        except (ValueError, HomeAssistantError, TimeoutError) as err:
            error = str(err) or "Die KI hat nicht rechtzeitig geantwortet"
            _LOGGER.warning("MC: Änderungsvorschlag von %s unbrauchbar: %s", entity_id, error)
    raise HomeAssistantError(f"Die KI hat keinen brauchbaren Vorschlag geliefert: {error}")


async def apply_wish(recipe: Recipe, wish: str, entities: list[str], ask: Any) -> Recipe:
    """Ein neu gelesenes Rezept vor dem Speichern nach Wunsch ändern und prüfen, ob Ausgeschlossenes wirklich weg ist."""
    out = excluded(wish)
    base = new = recipe
    rest: list[str] = []
    note = f" Wichtig: {', '.join(out)} darf nirgends mehr vorkommen, weder in den Zutaten noch in den Schritten oder im Titel. Ersetze es sinnvoll oder lass es weg." if out else ""
    for _ in range(2):
        try:
            new = await change_with_ai(base, wish + note, entities, ask)
        except HomeAssistantError:
            if base is recipe:
                raise
            break  # der erste Vorschlag bleibt, der Rest steht in den Hinweisen
        if not (rest := left_over(new, out)):
            break
        _LOGGER.info("MC: Nach dem Wunsch noch enthalten: %s", rest)
        base = new
    new.video_url, new.stills = recipe.video_url, recipe.stills
    diff = [c for c in changes(recipe, new) if not c.startswith(("Beschreibung", "Schritt"))]
    notes = [f"Angepasst: {wish}." + (f" {'; '.join(diff[:6])}." if diff else "")]
    if not changes(recipe, new):
        notes = [f"Der Wunsch „{wish}“ hat am Rezept nichts geändert. Bitte prüfen."]
    if rest:
        notes.append(f"Achtung, bitte prüfen: {', '.join(rest)} kommt im Rezept noch vor.")
    if near := related(new, out):
        notes.append(f"Noch enthalten: {', '.join(near)}.")
    new.warnings = notes + recipe.warnings + new.warnings
    return new


async def suggest_change(client: Any, recipe_id: int, wish: str | None, entities: list[str], ask: Any) -> dict[str, Any]:
    """Änderung per KI vorschlagen. Gespeichert wird nichts."""
    old = recipe_from_api(await _load_editable(client, recipe_id))
    new = await change_with_ai(old, wish, entities, ask)
    return {"recipe_id": recipe_id, "recipe": to_edit(new), "changes": changes(old, new), "warnings": new.warnings}


def _option(hass: HomeAssistant, key: str) -> str:
    return next((e.options[key] for e in hass.config_entries.async_entries(DOMAIN) if e.options.get(key)), "")


async def _open_items(hass: HomeAssistant) -> tuple[str, list[dict[str, Any]], bool]:
    """→ (Liste, offene Einträge, ob die Liste Beschreibungen kennt)."""
    entity_id = _option(hass, CONF_SHOPPING)
    if not entity_id:
        raise HomeAssistantError("Bitte zuerst in den Einstellungen der Integration eine Einkaufsliste auswählen.")
    state = hass.states.get(entity_id)
    if state is None or state.state == "unavailable":
        raise HomeAssistantError(f"Die Einkaufsliste {entity_id} ist nicht verfügbar")
    answer = await hass.services.async_call("todo", "get_items", {"entity_id": entity_id, "status": ["needs_action"]},
                                            blocking=True, return_response=True)
    return entity_id, ((answer or {}).get(entity_id) or {}).get("items") or [], bool(
        int(state.attributes.get("supported_features") or 0) & 64)


async def preselected(hass: HomeAssistant, ingredients: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Ohne eigene Auswahl: alles außer Vorräten wie Öl, Salz und Gewürzen."""
    return [i for i in suggestions([], ingredients, _extras(hass).skipped) if i["selected"]]


async def put_on_list(hass: HomeAssistant, title: str, ingredients: list[dict[str, Any]]) -> int:
    """Zutaten auf die gewählte Einkaufsliste setzen, Vorhandenes ergänzen → Anzahl geänderter Artikel."""
    entity_id, items, notes = await _open_items(hass)
    target = {"entity_id": entity_id}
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


async def shop_recipe(hass: HomeAssistant, client: Any, recipe_id: int, selected: list[int] | None, dry_run: bool, catalog: bool = False) -> dict[str, Any]:
    """``selected``: Nummern der gewünschten Zutaten ab 0. Ohne Angabe alles außer Vorräten."""
    found = await _from_catalog(hass, client, recipe_id, catalog)
    recipe, extras = recipe_from_catalog(found) if found else recipe_from_api(await _load(client, recipe_id)), _extras(hass)
    ingredients = [{"name": i.name, "amount": i.amount, "unit": i.unit} for g in recipe.groups for i in g.ingredients]
    result = {"recipe_id": recipe_id, "title": recipe.title}
    if dry_run:
        _, items, _ = await _open_items(hass)
        return {**result, "ingredients": suggestions(items, ingredients, extras.skipped)}
    if selected is None:
        chosen = await preselected(hass, ingredients)
    else:
        numbers = {n for n in selected if n < len(ingredients)}
        chosen = [ingredients[n] for n in sorted(numbers)]
    count = await put_on_list(hass, recipe.title, chosen)
    if selected is not None:
        await extras.set_skipped(learn(ingredients, numbers, extras.skipped))
    return {**result, "items": count}


async def delete_recipe(hass: HomeAssistant, client: Any, recipe_id: int) -> dict[str, Any]:
    data = await _load(client, recipe_id)
    await client.delete_recipe(recipe_id)
    await _extras(hass).remove(recipe_id)
    return {"recipe_id": recipe_id, "title": summary(data)["title"], "deleted": True}


def register_manage_services(hass: HomeAssistant, account: Any, ai_entities: Any, ask_ai: Any,
                             video_pictures: Any, can_see: Any, keep_video: Any, can_look: Any) -> None:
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
        own, extras, stock = await list_recipes(client), _extras(hass), []
        for r in own["recipes"]:
            r["ingredients"] = extras.ingredients(r["id"], r["updated"])
        if missing := sum(r["ingredients"] is None for r in own["recipes"]):
            index(client, own["recipes"])
        try:
            stock = urgent(await get_stock(hass, _option(hass, CONF_PANTRY)))
        except HomeAssistantError as err:
            _LOGGER.warning("MC: Vorrat nicht lesbar: %s", err)
        return {**own, "indexing": missing, "expiring": stock, "features": {
            "ai": bool(ai_entities(hass, None)), "speech": _option(hass, CONF_STT), "shopping_list": bool(_option(hass, CONF_SHOPPING)),
            "pictures": can_see(), "photos": can_look(), "appliances": [d["name"] for d in appliances(hass)],
            "meal_calendar": bool(_option(hass, CONF_MEALS)), "wake": bool(_option(hass, CONF_MACHINE_PLUG)), "pantry": bool(_option(hass, CONF_PANTRY))}}

    indexing: list[Any] = []

    def index(client: Any, own: list[dict[str, Any]]) -> None:
        """Zutaten im Hintergrund nachladen, damit die Liste sofort da ist."""
        if not indexing or indexing[-1].done():
            indexing[:] = [hass.async_create_background_task(fill_index(client, _extras(hass), own), f"{DOMAIN} index")]

    async def what_to_cook(client: Any, data: dict[str, Any]) -> dict[str, Any]:
        stock = await get_stock(hass, _option(hass, CONF_PANTRY))
        devices = (account(hass)["coordinator"].data or {}).get("devices", {}).values()
        device = next((m[0] for d in devices if (m := re.search(r"MC\d\.\d", d.get("modelName") or ""))), "")
        if data["stock_only"]:
            return {"stock": stock}
        return {"stock": stock, **await suggest_recipes(hass, client, _extras(hass), (await list_recipes(client))["recipes"], stock, data["ingredients"],
                                                        hass.data[DOMAIN].setdefault(DATA_CATALOG, {}), device)}

    register(SERVICE_SUGGEST_RECIPES, {vol.Optional("ingredients", default=[]): vol.All(cv.ensure_list, [cv.string]), vol.Optional("stock_only", default=False): cv.boolean},
             what_to_cook, SupportsResponse.ONLY)

    async def wake(call: ServiceCall) -> ServiceResponse:
        """Die Maschine schaltet sich nach einigen Minuten ganz ab. Strom weg und wieder an weckt sie."""
        live = account(hass)[DATA_LIVE]
        devices = account(hass)["coordinator"]

        meter = _option(hass, CONF_MACHINE_METER)

        def awake() -> bool:
            return not powered_off(hass, meter, live.last_event) and (live.online or any(d.get("iotConnectionStatus") == "CONNECT" for d in (devices.data or {}).get("devices", {}).values()))

        await devices.async_refresh()
        if awake():
            return {"awake": True, "restarted": False}
        if not (plug := _option(hass, CONF_MACHINE_PLUG)):
            raise HomeAssistantError("Bitte zuerst in den Einstellungen der Integration die Steckdose der Küchenmaschine wählen.")
        await restart(hass, plug, meter, "Die Küchenmaschine")
        started = utcnow()

        async def refresh(_: int) -> None:
            await devices.async_refresh()

        # Die Cloud hält die Maschine noch eine Weile für verbunden. Sicher wach ist sie erst mit einer frischen Meldung
        if not await wait_for(lambda: live.last_event is not None and live.last_event > started, refresh) and not awake():
            raise HomeAssistantError("Die Küchenmaschine meldet sich nicht. Steht der Schalter am Gerät auf Ein?")
        return {"awake": True, "restarted": True}

    hass.services.async_register(DOMAIN, SERVICE_WAKE, wake, supports_response=SupportsResponse.OPTIONAL, schema=vol.Schema({}))

    async def appliance(call: ServiceCall) -> ServiceResponse:
        d = call.data
        return await set_appliance(hass, d["appliance"], d.get("temperature"), d.get("minutes"), d["start"])

    hass.services.async_register(DOMAIN, SERVICE_APPLIANCE, appliance, supports_response=SupportsResponse.OPTIONAL, schema=vol.Schema({
        vol.Required("appliance"): cv.string,
        vol.Optional("temperature"): vol.Any(None, vol.All(vol.Coerce(int), vol.Range(min=20, max=300))),
        vol.Optional("minutes"): vol.Any(None, vol.All(vol.Coerce(int), vol.Range(min=1, max=1440))),
        vol.Optional("start", default=False): cv.boolean}))

    async def recipes() -> list[dict[str, Any]]:
        return (await list_recipes(account(hass)["client"]))["recipes"]

    calendar = lambda: _option(hass, CONF_MEALS)  # noqa: E731
    register(SERVICE_GET_PLAN, {vol.Optional("days", default=7): vol.All(vol.Coerce(int), vol.Range(min=1, max=PLANNER_WINDOW_DAYS))},
             lambda c, d: get_plan(hass, account(hass), calendar(), d["days"]), SupportsResponse.ONLY)
    register(SERVICE_PLAN_MEAL, {vol.Required("date"): cv.date, vol.Optional(ATTR_RECIPE_ID): vol.Any(None, vol.Coerce(int)), vol.Optional("title", default=""): cv.string},
             lambda c, d: plan_meal(hass, account(hass), calendar(), recipes, d["date"], d.get(ATTR_RECIPE_ID), d["title"]), SupportsResponse.OPTIONAL)
    register(SERVICE_UNPLAN_MEAL, {vol.Required("meal_id"): cv.string},
             lambda c, d: unplan_meal(hass, account(hass), calendar(), d["meal_id"]), SupportsResponse.OPTIONAL)

    async def update(client: Any, data: dict[str, Any]) -> dict[str, Any]:
        recipe_id = data[ATTR_RECIPE_ID]
        old = recipe_from_api(await _load_editable(client, recipe_id))
        result = await update_recipe(client, recipe_id, data[ATTR_RECIPE])
        entities, entry = ai_entities(hass, None), _extras(hass).get(recipe_id)
        if result["changes"] and entry.get("classic"):
            full = await get_recipe(hass, client, recipe_id)
            text = " ".join(s["text"] for s in entry["classic"])
            before = [i for g in old.groups for i in g.ingredients]
            after = [i for g in full["recipe"]["groups"] for i in g["ingredients"]]
            if full["outdated"] and [i.name for i in before] == [i["name"] for i in after] and not any(
                    a.amount != b["amount"] and re.search(rf"(?<!\d){re.escape(a.amount or '?')}(?!\d)", text) for a, b in zip(before, after, strict=True)):
                # Nur Mengen geändert, die im klassischen Text gar nicht stehen: Er passt weiter, Bilder bleiben
                await _extras(hass).put(recipe_id, basis=basis(recipe_from_api(await _load(client, recipe_id))))
            elif entities and full["outdated"] and any(s["setting"] and "weight" not in s["setting"] for s in full["recipe"]["steps"]):
                # Andere Zutaten: klassische Version nebenbei nachziehen, das Speichern soll nicht warten
                hass.async_create_background_task(renew(client, recipe_id, entities), f"{DOMAIN} classic {recipe_id}")
        return result

    async def renew(client: Any, recipe_id: int, entities: list[str]) -> None:
        try:
            await create_versions(hass, client, recipe_id, entities, ask)
        except (HomeAssistantError, McApiError) as err:
            _LOGGER.warning("MC: Klassische Version von %s nicht erneuert: %s", recipe_id, err)

    async def pictures(client: Any, data: dict[str, Any]) -> dict[str, Any]:
        recipe_id, extras = data[ATTR_RECIPE_ID], _extras(hass)
        current = await _load_editable(client, recipe_id)
        recipe = recipe_from_api(current)
        shown = extras.view(recipe_id, recipe)
        url = data.get(ATTR_URL) or shown["video"]
        if not url:
            raise HomeAssistantError("Bitte den Link zum Video angeben")
        fits = shown["classic"] and not shown["outdated"]
        steps = from_edit({"steps": [{"title": s["title"], "text": s["text"], "setting": None} for s in shown["classic"]]},
                          recipe) if fits else recipe
        images, found = await video_pictures(steps, url)
        if images:
            await client.update_recipe(recipe_id, build_payload(
                recipe, status=current["status"], existing=current,
                details_image=images["detailsImage"], thumbnail=images["thumbnail"]))
        if fits and any(found):
            await extras.set_pictures(recipe_id, found)
        saved = extras.get(recipe_id)
        fresh = bool(saved.get("clip")) and saved.get("video") == url
        await extras.put(recipe_id, video=url)
        if not fresh:
            keep_video(recipe_id, url)
        return {**await get_recipe(hass, client, recipe_id), "cover_changed": bool(images),
                "step_pictures": sum(map(bool, found)) if fits else 0}

    register(SERVICE_LIST_RECIPES, {}, lambda c, d: listing(c), SupportsResponse.ONLY)
    register(SERVICE_SHOPPING, {**_ID, vol.Optional(ATTR_SELECTED): [vol.All(vol.Coerce(int), vol.Range(min=0))],
                                vol.Optional(ATTR_DRY_RUN, default=False): cv.boolean, vol.Optional(ATTR_CATALOG, default=False): cv.boolean},
             lambda c, d: shop_recipe(hass, c, d[ATTR_RECIPE_ID], d.get(ATTR_SELECTED), d[ATTR_DRY_RUN], d[ATTR_CATALOG]), SupportsResponse.OPTIONAL)
    register(SERVICE_CREATE_VERSIONS, {**_ID, vol.Optional(ATTR_AI_TASK): cv.entities_domain("ai_task")},
             lambda c, d: create_versions(hass, c, d[ATTR_RECIPE_ID], ai_entities(hass, d.get(ATTR_AI_TASK)), ask),
             SupportsResponse.OPTIONAL, writes=True)
    register(SERVICE_REFRESH_PICTURES, {**_ID, vol.Optional(ATTR_URL): cv.url}, pictures, SupportsResponse.OPTIONAL, writes=True)
    register(SERVICE_GET_RECIPE, {**_ID, vol.Optional(ATTR_CATALOG, default=False): cv.boolean}, lambda c, d: get_recipe(hass, c, d[ATTR_RECIPE_ID], d[ATTR_CATALOG]), SupportsResponse.ONLY)
    register(SERVICE_UPDATE_RECIPE, {**_ID, vol.Required(ATTR_RECIPE): dict},
             update, SupportsResponse.OPTIONAL, writes=True)
    register(SERVICE_SUGGEST_CHANGE,
             {**_ID, vol.Exclusive(ATTR_INSTRUCTION, "wunsch"): vol.All(cv.string, vol.Length(min=1, max=MAX_WISH)),
              vol.Exclusive(ATTR_ADD_SETTINGS, "wunsch"): cv.boolean,
              vol.Optional(ATTR_AI_TASK): cv.entities_domain("ai_task")},
             lambda c, d: suggest_change(c, d[ATTR_RECIPE_ID], _wish(d),
                                         ai_entities(hass, d.get(ATTR_AI_TASK)), ask), SupportsResponse.ONLY)
    register(SERVICE_DELETE_RECIPE, _ID, lambda c, d: delete_recipe(hass, c, d[ATTR_RECIPE_ID]),
             SupportsResponse.OPTIONAL, writes=True)
