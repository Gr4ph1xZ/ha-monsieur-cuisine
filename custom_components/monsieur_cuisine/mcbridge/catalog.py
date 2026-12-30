"""Rezepte aus dem Monsieur-Cuisine-Katalog und die Suche nach Zutaten, ohne Home Assistant."""
from __future__ import annotations

import re
from html import unescape
from typing import Any

from .models import Ingredient, IngredientGroup, MachineSetting, Recipe, Step
from .shopping import is_pantry, split_ingredient
from .translator import make_title

_NOISE = re.compile(r"\b\d+(?:[.,]\d+)?\s*(?:kg|g|ml|l|liter|stück|stk\.?|pck\.?|packung(?:en)?|dosen?|bund|becher|glas|x)?(?=\s|$)"
                    r"|\b(?:bio|frische[rsn]?|frisch|offene[rs]?|angebrochene[rs]?|rest|reste|halbe[rs]?|ganze[rs]?)\b", re.I)
# "Reisessig" ist kein Reis, "Kokosmilch" keine Milch
_OTHER_END = re.compile(r"(?:essig|öl|mehl|mark|pulver|nudeln?|papier|likör|schmalz|keks|kekse|milch|brühe|brüh|fond|gewürz|salz|zucker|saft|stärke|dressing)$")
_OTHER_START = re.compile(r"^(?:kokos|mandel|hafer|soja|erdnuss|kakao|butter|scheuer)")


def _fold(text: str) -> str:
    return text.lower().replace("ä", "a").replace("ö", "o").replace("ü", "u").replace("ß", "ss")


def _stem(word: str) -> str:
    word = _fold(word)
    return "ei" if word in ("ei", "eier") else re.sub(r"(?:en|er|n|e|s)$", "", word) if len(word) > 4 else word


def clean(name: str) -> str:
    """ "2 frische Zucchini" → "Zucchini" """
    text = split_ingredient(name)[0]
    return re.sub(r"\s+", " ", _NOISE.sub(" ", text)).strip(" ,.-") or name.strip()


def is_in(wanted: str, ingredient: str) -> bool:
    """Steckt die gesuchte Zutat in dieser Rezeptzutat? "Sahne" passt zu "Schlagsahne", "Reis" nicht zu "Reisessig"."""
    words = re.findall(r"[^\W\d_]+", clean(wanted))
    if not words:
        return False
    head = next((w for w in reversed(words) if w[0].isupper()), words[-1])
    stem = _stem(head)
    for word in re.findall(r"[^\W\d_]+", ingredient):
        other = _stem(word)
        if other == stem:
            return True
        if len(stem) < 4:
            continue
        low = word.lower()
        if other.startswith(stem) and not _OTHER_END.search(low) or other.endswith(stem) and not _OTHER_START.search(low):
            return True
    return False


def match(wanted: list[str], ingredients: list[str]) -> list[str]:
    return [w for w in wanted if any(is_in(w, i) for i in ingredients)]


def names(recipe: Recipe) -> list[str]:
    return [i.name for g in recipe.groups for i in g.ingredients if i.name]


def rate(wanted: list[str], recipe_names: list[str]) -> dict[str, Any]:
    """Was wird verbraucht, was müsste noch eingekauft werden (ohne Öl, Salz und Gewürze)?"""
    missing = [split_ingredient(n)[0] for n in recipe_names if not is_pantry({"name": n}) and not any(is_in(w, n) for w in wanted)]
    return {"uses": match(wanted, recipe_names), "missing": list(dict.fromkeys(missing))}


def candidates(lists: list[list[dict[str, Any]]], limit: int) -> list[dict[str, Any]]:
    """Trefferlisten reihum mischen. Dasselbe Rezept gibt es im Katalog oft mehrfach."""
    out, seen = [], set()
    for n in range(max(map(len, lists), default=0)):
        for hits in lists:
            if n < len(hits):
                key = _fold(unescape(hits[n].get("name") or ""))
                if key and key not in seen:
                    seen.add(key)
                    out.append(hits[n])
    return out[:limit]


def catalog_summary(data: dict[str, Any]) -> dict[str, Any]:
    thumb = data.get("thumbnail")
    return {
        "id": data.get("id"), "title": unescape(data.get("name") or ""), "status": "catalog",
        "image": (thumb.get("landscape") or thumb.get("portrait") or "") if isinstance(thumb, dict) else thumb or "",
        "ready_in_min": data.get("duration") or 0, "updated": data.get("lastUpdated") or "",
        "rating": data.get("rating") or 0, "ratings": data.get("totalRating") or 0,
        "official": data.get("source") == "official", "url": data.get("url") or "",
    }


def recipe_from_catalog(data: dict[str, Any]) -> Recipe:
    """GET api/v2/recipes/{id}. Der Aufbau unterscheidet sich von eigenen Rezepten."""
    sizes = data.get("servingSizes") or [{}]
    size = next((s for s in sizes if s.get("id") == data.get("defaultServingSizeId")), sizes[0])
    recipe = Recipe(title=unescape(data.get("name") or ""), description=unescape(data.get("description") or ""),
                    servings=size.get("amount") or 0, serving_unit=size.get("servingUnit") or "",
                    preparation_min=size.get("preparationDuration") or 0, ready_in_min=size.get("duration") or 0)
    groups: dict[Any, IngredientGroup] = {None: IngredientGroup(name="", ingredients=[])}
    for g in size.get("ingredientGroups") or []:
        groups[g.get("id")] = IngredientGroup(name=unescape(g.get("name") or ""), ingredients=[])
    for i in size.get("ingredients") or []:
        name = unescape(i.get("name") or "").strip()
        if name:
            groups.get(i.get("ingredientGroupId"), groups[None]).ingredients.append(
                Ingredient(name=name, amount=str(i.get("amount") or ""), unit=i.get("unit") or ""))
    recipe.groups = [g for g in groups.values() if g.ingredients]
    for s in size.get("steps") or []:
        text, title = unescape(s.get("description") or "").strip(), unescape(s.get("name") or "").strip()
        if text.startswith(title):  # der Name ist nur der abgeschnittene Text
            title = make_title(text) if text else title
        setting, ds = None, s.get("deviceSetting") or {}
        value = (ds.get("settings") or [{}])[0]
        if ds.get("mode") == "scale":
            setting = MachineSetting(mode="scale", weight=value.get("weight") or 0)
        elif ds.get("mode") and (value.get("time") or value.get("speed") or value.get("temperature")):
            setting = MachineSetting(mode=ds["mode"], time_s=value.get("time") or 0, speed=value.get("speed") or 0,
                                     temperature=value.get("temperature") or 0, clockwise=not ds.get("reverse"))
        recipe.steps.append(Step(title=title, description=text, setting=setting))
    return recipe
