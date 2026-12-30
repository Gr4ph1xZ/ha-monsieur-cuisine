"""Rezeptquellen → Recipe.

schema.org/Recipe ist das Format, das fast alle Rezeptseiten und auch
Mealie (Export/JSON-LD) liefern. Weitere Quellen bauen auf from_simple() auf.
"""
from __future__ import annotations

import re
from html import unescape
from typing import Any, Iterable

from .article import find_article_recipe
from .models import MAX_RECIPE_DESCRIPTION, Ingredient, IngredientGroup, Recipe
from .translator import map_ingredient, parse_ingredient_line, translate_step


def _iso_minutes(v: str | None) -> int:
    """ISO-8601-Dauer (PT1H30M) → Minuten."""
    if not v:
        return 0
    m = re.match(r"P(?:\d+D)?T?(?:(\d+)H)?(?:(\d+)M)?", v)
    if not m:
        return 0
    return int(m.group(1) or 0) * 60 + int(m.group(2) or 0)


def _servings(v: Any) -> tuple[int, str]:
    if isinstance(v, list):
        v = v[0] if v else ""
    m = re.match(r"\s*(\d+)\s*(.*)", str(v or ""))
    if not m:
        return 4, "Portionen"
    unit = m.group(2).strip() or "Portionen"
    return int(m.group(1)), unit


_TAG = re.compile(r"<[^>]+>")


def _strip_tags(text: str) -> str:
    """Entfernt eingebettetes HTML aus JSON-LD-Textfeldern.

    Cookidoo z. B. liefert Stufen-Ketten als "<nobr>4-6 Min./120 °C/Stufe
    </nobr>" direkt im "text"-Feld von recipeInstructions – ohne das
    Entfernen blieben die Tags als Fließtext im Schritt stehen.
    """
    return re.sub(r"\s{2,}", " ", _TAG.sub("", text)).strip()


def _instruction_texts(v: Any) -> Iterable[str]:
    if isinstance(v, str):
        for line in re.split(r"\n+", v):
            line = _strip_tags(line)
            if line:
                yield line
    elif isinstance(v, list):
        for item in v:
            yield from _instruction_texts(item)
    elif isinstance(v, dict):
        if v.get("@type") == "HowToSection":
            yield from _instruction_texts(v.get("itemListElement"))
        else:
            t = v.get("text") or v.get("name")
            if t:
                yield _strip_tags(str(t))


def _image_url(v: Any) -> str:
    """Normalisiert das schema.org 'image'-Feld zu einer einzelnen URL.

    Kommt als String, Liste (erstes Element gewinnt) oder ImageObject
    ({"url": ...} / {"contentUrl": ...}) vor.
    """
    if isinstance(v, list):
        v = v[0] if v else None
    if isinstance(v, dict):
        return str(v.get("url") or v.get("contentUrl") or "")
    return str(v or "")


def from_schema_org(data: dict[str, Any]) -> Recipe:
    """Baut ein Recipe aus einem schema.org/Recipe-Objekt (JSON-LD)."""
    servings, unit = _servings(data.get("recipeYield"))
    r = Recipe(
        title=re.sub(r"(?<=\brezept) rezept$", "", unescape(str(data.get("name") or "Rezept")).strip(), flags=re.I)[:80],
        description=str(data.get("description") or "")[:MAX_RECIPE_DESCRIPTION],
        servings=servings,
        serving_unit=unit,
        preparation_min=_iso_minutes(data.get("prepTime")),
        ready_in_min=_iso_minutes(data.get("totalTime")) or _iso_minutes(data.get("cookTime")),
        image_url=_image_url(data.get("image")),
    )
    r.groups.extend(_ingredient_groups(data.get("recipeIngredient") or []))
    for text in _instruction_texts(data.get("recipeInstructions")):
        r.steps.extend(translate_step(text, r.warnings))
    _nutrition(r, data.get("nutrition") or {})
    return r


# Viele Rezeptseiten (z. B. Chefkoch) packen Zwischenüberschriften wie
# "Für den Teig:" direkt mit als Eintrag in recipeIngredient statt in eine
# eigene Struktur. Ohne Menge und mit Doppelpunkt am Ende ist das praktisch
# nie eine echte Zutat ("Salz" oder "Pfeffer nach Geschmack" haben zwar auch
# keine Menge, aber keinen Doppelpunkt) – daraus wird eine neue Zutatengruppe
# statt einer Zutat mit leerer Menge.
_HEADING = re.compile(r"^(?P<name>(?!\d)[^\d:]{1,60}):\s*$")


def _ingredient_groups(lines: list[Any]) -> list[IngredientGroup]:
    """Flache recipeIngredient-Liste → Zutatengruppen, Überschriften erkannt."""
    groups: list[IngredientGroup] = [IngredientGroup(name="Zutaten")]
    renamed_first = False
    for raw in lines:
        line = unescape(_strip_tags(str(raw))).strip()
        if not line:
            continue
        m = _HEADING.match(line)
        if m:
            heading = m.group("name").strip()
            if not renamed_first and not groups[0].ingredients:
                # Steht die Überschrift ganz am Anfang, ersetzt sie nur den
                # generischen Namen der ersten Gruppe statt eine leere
                # Gruppe zu erzeugen.
                groups[0].name = heading
            else:
                groups.append(IngredientGroup(name=heading))
            renamed_first = True
            continue
        groups[-1].ingredients.append(parse_ingredient_line(line))
    return [g for g in groups if g.ingredients]


def find_schema_recipe(html: str) -> dict[str, Any] | None:
    """Sucht das schema.org/Recipe-Objekt (JSON-LD) in einer Rezeptseite.

    Löst dabei auch ein per "@id" referenziertes Bild auf (z. B. Chefkochs
    Muster, bei dem "image" nur `{"@id": "...#primaryimage"}` enthält und
    das eigentliche ImageObject an anderer Stelle im selben JSON-LD-Graphen
    steht) – ohne diese Auflösung bliebe image_url dann leer.
    """
    import json

    by_id: dict[str, Any] = {}
    recipe_node: dict[str, Any] | None = None
    for block in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', html, re.S | re.I):
        try:
            data = json.loads(block.strip())
        except ValueError:
            continue
        stack = [data]
        while stack:
            item = stack.pop()
            if isinstance(item, list):
                stack.extend(item)
            elif isinstance(item, dict):
                if isinstance(item.get("@id"), str):
                    by_id[item["@id"]] = item
                t = item.get("@type")
                if recipe_node is None and (t == "Recipe" or (isinstance(t, list) and "Recipe" in t)):
                    recipe_node = item
                stack.extend(v for k, v in item.items() if k == "@graph")
    if recipe_node is None:
        return None
    img = recipe_node.get("image")
    if isinstance(img, dict) and set(img) == {"@id"} and img["@id"] in by_id:
        recipe_node = {**recipe_node, "image": by_id[img["@id"]]}
    return recipe_node


def from_html(html: str) -> Recipe:
    data = find_schema_recipe(html)
    if data is not None:
        return from_schema_org(data)
    data = find_article_recipe(html)
    if data is None:
        raise ValueError("Kein Rezept auf der Seite gefunden")
    r = from_schema_org(data)
    r.warnings.append("Rezept aus einem Artikeltext erkannt – Zutaten und Schritte bitte kurz prüfen.")
    return r


def _nutrition(r: Recipe, n: dict[str, Any]) -> None:
    keys = {"calories": "calories", "proteinContent": "protein",
            "carbohydrateContent": "carbohydrate", "fatContent": "fat"}
    for src, dst in keys.items():
        m = re.search(r"\d+(?:[.,]\d+)?", str(n.get(src) or ""))
        if m:
            r.nutrients_per_serving[dst] = round(float(m.group().replace(",", ".")))


def from_simple(title: str, steps: list[str], ingredients: list[dict[str, Any]],
                **kw: Any) -> Recipe:
    """Generischer Einstieg für eigene Quellen.

    ingredients: [{"group": "Boden"} | {"name": .., "amount": .., "unit": ..} | {"line": "100 g Mehl"}]
    Ein Eintrag nur mit "group" beginnt eine neue Zutatengruppe.
    """
    r = Recipe(title=title[:80], **kw)
    group = None
    for z in ingredients:
        if "group" in z:
            group = IngredientGroup(name=z["group"])
            r.groups.append(group)
            continue
        if group is None:
            group = IngredientGroup(name="Zutaten")
            r.groups.append(group)
        if "line" in z:
            group.ingredients.append(parse_ingredient_line(z["line"]))
        else:
            group.ingredients.append(map_ingredient(z["name"], z.get("amount"), z.get("unit")))
    for text in steps:
        r.steps.extend(translate_step(text, r.warnings))
    return r


_DURATION = re.compile(r"(\d+)(?:\s*(?:-|–|bis)\s*(\d+))?\s*(min|std|stunde)", re.I)


def minutes_in_steps(r: Recipe) -> int:
    total = 0.0
    for s in r.steps:
        named = sum(int(m[2] or m[1]) * (1 if m[3].lower() == "min" else 60) for m in _DURATION.finditer(s.description or s.title))
        total += max(named, s.setting.time_s / 60 if s.setting else 0)  # Zeit im Text und in der Einstellung ist dieselbe
    return round(total)


def fill_times(r: Recipe) -> None:
    """Fehlende Zeiten aus den Schritten schätzen (das Gerät verlangt welche)."""
    if not r.ready_in_min:
        r.preparation_min = r.preparation_min or 10
        r.ready_in_min = r.preparation_min + minutes_in_steps(r)
        r.warnings.append("Zeiten nicht angegeben – aus den Schritten geschätzt.")
    elif not r.preparation_min:
        r.preparation_min = min(10, r.ready_in_min)


def looks_merged(r: Recipe) -> bool:
    """Artikel mit mehreren Rezepten: viele Zutaten, etliche davon doppelt."""
    names = [i.name.lower() for g in r.groups for i in g.ingredients]
    return len(r.groups) == 1 and len(names) >= 15 and len(names) - len(set(names)) >= 3


__all__ = ["fill_times", "minutes_in_steps", "looks_merged", "from_schema_org", "from_simple", "from_html", "find_schema_recipe", "Ingredient"]
