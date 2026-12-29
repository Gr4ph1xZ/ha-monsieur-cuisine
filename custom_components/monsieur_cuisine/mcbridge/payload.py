"""Umwandlung zwischen Recipe und dem Schreib-Format der Tecpal-Schnittstelle.

Format verifiziert am 11.10.2026 über die Website
(PUT api/v3/auth/user/recipes/{id}), siehe docs/api.md.
"""
from __future__ import annotations

import re
from html import unescape
from typing import Any

from .models import (
    DEVICE_MC_SMART,
    MAX_DESCRIPTION,
    MAX_RECIPE_DESCRIPTION,
    MAX_TITLE,
    Ingredient,
    IngredientGroup,
    MachineSetting,
    Recipe,
    Step,
)

STATUS_DRAFT = "draft"
STATUS_PRIVATE = "private-publish"  # "Privat" – verlangt ein Rezeptbild

# Fallback-Kategorie, wenn die Quelle keine eigene mitliefert: "private-publish"
# verlangt mindestens eine Kategorie (per Mitschnitt am 29.12.2026 bestätigt -
# ohne categoryIds schlägt der Statuswechsel fehl). "Hauptgerichte" passt für
# die meisten automatisch übernommenen Rezepte am ehesten; falsch einsortierte
# Einzelfälle (Desserts, Getränke) lassen sich auf der Website nachkorrigieren.
DEFAULT_CATEGORY_ID = 260

_NUTRIENT_UNITS = {"calories": "kCal", "protein": "g", "carbohydrate": "g", "fat": "g"}


# Die Maschine zeigt beim Einwiegen das Zielgewicht nicht an. Deshalb steht es
# in Titel und Text; beim Lesen wird es wieder entfernt, sonst stünde nach einer
# Änderung des Gewichts die alte Zahl dort.
_TARGET = re.compile(r"^Zielgewicht: \d+ g\.\s*")
_TARGET_TITLE = re.compile(r"\s*\(\d+ g\)$")


def _show_weight(title: str, text: str, weight: int) -> tuple[str, str]:
    named = re.compile(rf"(?<!\d){weight}\s?g\b")
    if not named.search(title):
        suffix = f" ({weight} g)"
        title = title[:MAX_TITLE - len(suffix)].rstrip() + suffix
    label = f"Zielgewicht: {weight} g."
    if not named.search(text) and len(label) + 1 + len(text) <= MAX_DESCRIPTION:
        text = f"{label} {text}".strip()
    return title, text


def _whole_sentences(text: str, limit: int) -> str:
    """Kürzen, ohne mitten im Satz oder Wort abzubrechen."""
    if len(text) <= limit:
        return text
    head = text[:limit]
    end = max(head.rfind(x) for x in (". ", "! ", "? "))
    return head[:end + 1] if end > 40 else head[:limit - 1].rsplit(" ", 1)[0].rstrip(" ,;") + "…"


def _step_payload(step: Step) -> dict[str, Any]:
    out: dict[str, Any] = {"id": None, "title": step.title, "description": step.description, "ingredients": []}
    s = step.setting
    if s is None:
        return out
    if s.mode == "scale":
        settings = [{"order": 0, "weight": s.weight}]
        if s.weight:
            out["title"], out["description"] = _show_weight(step.title, step.description, s.weight)
    else:
        settings = [{"order": 0, "temperature": s.temperature, "speed": s.speed,
                     "time": s.time_s, "clockwise": s.clockwise}]
    out["mode"] = {"type": s.mode, "modeSetting": None, "deviceSettings": settings}
    return out


def _image_ref(value: dict[str, Any]) -> dict[str, Any]:
    """Bild aus einem gelesenen Rezept → Verweis, wie ihn PUT verlangt.

    Beim Lesen kommt ``{"landscapeMedia": {"id": …}}``, geschrieben wird
    ``{"landscapeMediaId": …}`` (geprüft am 29.12.2026).
    """
    if "landscapeMedia" not in value and "portraitMedia" not in value:
        return value
    out: dict[str, Any] = {}
    for side in ("portrait", "landscape"):
        media = value.get(f"{side}Media") or {}
        out[f"{side}MediaId"] = media.get("id")
        out[f"{side}IsAiGenerated"] = bool(media.get("isAiGenerated"))
    return out


def build_payload(recipe: Recipe, status: str = STATUS_DRAFT,
                  existing: dict[str, Any] | None = None,
                  details_image: dict[str, Any] | None = None,
                  thumbnail: dict[str, Any] | None = None) -> dict[str, Any]:
    """Baut den Body für POST/PUT api/v3/auth/user/recipes.

    existing: zuletzt gelesenes Rezept (GET …/recipes/{id}); dessen IDs für
    Portionsgröße und erste Zutatengruppe werden übernommen, damit der Server
    nichts doppelt anlegt.
    """
    ss_id = None
    first_group_id = None
    system_ids: dict[str, Any] = {}
    if existing:
        ss = (existing.get("servingSizes") or [{}])[0]
        ss_id = ss.get("id")
        groups = ss.get("ingredientGroups") or []
        if groups:
            first_group_id = groups[0].get("id")
        system_ids = {unescape(i.get("name") or "").strip(): i.get("systemIngredientId") for g in groups for i in g.get("ingredients") or []}

    groups_payload = []
    for gi, g in enumerate(recipe.groups or [IngredientGroup(name="Zutaten")]):
        gid = first_group_id if gi == 0 else None
        groups_payload.append({
            "id": gid,
            "name": g.name,
            "isDefault": gi == 0,
            "ingredients": [
                {"id": None, "name": i.name, "amount": str(i.amount or ""), "unit": i.unit or "",
                 "systemIngredientId": system_ids.get(i.name), "order": n, "ingredientGroupId": gid, "iconUrl": None}
                for n, i in enumerate(g.ingredients)
            ],
        })

    serving = {
        "id": ss_id,
        "isDefault": True,
        "amount": recipe.servings,
        "unit": recipe.serving_unit,
        "instruction": "",
        "preparationTime": recipe.preparation_min,
        "readyInTime": recipe.ready_in_min,
        "ingredientGroups": groups_payload,
        "steps": [_step_payload(s) for s in recipe.steps],
    }

    payload: dict[str, Any] = {
        "status": status,
        "source": "member",
        "languageLocale": "de-DE",
        "deviceTypeIds": [DEVICE_MC_SMART],
        "title": recipe.title,
        "description": _whole_sentences(recipe.description, MAX_RECIPE_DESCRIPTION),
        "complexityId": recipe.complexity_id,
        "allowSocialSharing": False,
        "categoryIds": recipe.category_ids,
        "nutrients": [
            {"name": k, "unit": _NUTRIENT_UNITS[k], "amount": v}
            for k, v in recipe.nutrients_per_serving.items() if k in _NUTRIENT_UNITS
        ],
        "servingSizes": [serving],
    }
    if details_image:
        payload["detailsImage"] = details_image
    elif existing and existing.get("detailsImage"):
        payload["detailsImage"] = _image_ref(existing["detailsImage"])
    if thumbnail:
        payload["thumbnail"] = thumbnail
    elif existing and existing.get("thumbnail"):
        payload["thumbnail"] = _image_ref(existing["thumbnail"])
    if status == STATUS_PRIVATE and not payload["categoryIds"]:
        payload["categoryIds"] = [DEFAULT_CATEGORY_ID]
    if status == STATUS_PRIVATE:
        # "Privat" verlangt beide Zeiten; viele Seiten nennen keine
        serving["preparationTime"] = max(1, serving["preparationTime"])
        serving["readyInTime"] = max(serving["preparationTime"], serving["readyInTime"])
    return payload


def recipe_from_api(data: dict[str, Any]) -> Recipe:
    """Liest ein eigenes Rezept (GET api/v3/auth/user/recipes/{id}) zurück."""
    # Die Schnittstelle liefert Sonderzeichen maskiert ("&amp;")
    ss = (data.get("servingSizes") or [{}])[0]
    r = Recipe(
        title=unescape(data.get("title") or data.get("name") or ""),
        description=unescape(data.get("description") or ""),
        servings=ss.get("amount") or 0,
        serving_unit=ss.get("unit") or "",
        preparation_min=ss.get("preparationTime") or 0,
        ready_in_min=ss.get("readyInTime") or 0,
        category_ids=[c["id"] for c in data.get("categories") or []],
        complexity_id=(data.get("complexity") or {}).get("id") or 99,
        nutrients_per_serving={n["name"]: n["amount"] for n in data.get("nutrients") or []},
    )
    for g in ss.get("ingredientGroups") or []:
        r.groups.append(IngredientGroup(
            name=unescape(g.get("name") or ""),
            ingredients=[Ingredient(name=unescape(i.get("name") or "").strip(), amount=str(i.get("amount") or ""), unit=i.get("unit") or "")
                         for i in g.get("ingredients") or []],
        ))
    for s in ss.get("steps") or []:
        setting = None
        title, text = unescape(s.get("title") or ""), unescape(s.get("description") or "")
        mode = s.get("mode")
        if mode:
            ds = (mode.get("deviceSettings") or [{}])[0]
            if mode.get("type") == "scale":
                setting = MachineSetting(mode="scale", weight=ds.get("weight") or 0)
                title, text = _TARGET_TITLE.sub("", title), _TARGET.sub("", text)
            else:
                setting = MachineSetting(mode=mode.get("type") or "customized", time_s=ds.get("time") or 0,
                                         speed=ds.get("speed") or 0, temperature=ds.get("temperature") or 0,
                                         clockwise=ds.get("clockwise", True))
        r.steps.append(Step(title=title, description=text, setting=setting))
    return r
