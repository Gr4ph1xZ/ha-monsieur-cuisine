"""Katalogrezepte und die Suche nach Zutaten."""
import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).parents[1] / "custom_components" / "monsieur_cuisine"))
from mcbridge.catalog import candidates, catalog_summary, clean, is_in, names, rate, recipe_from_catalog  # noqa: E402


@pytest.mark.parametrize("wanted, ingredient", [
    ("Zucchini", "Zucchini (400 g)"), ("2 frische Zucchini", "Zucchini"), ("Feta", "Fetakäse"), ("Sahne", "Schlagsahne (30 % Fett)"),
    ("Tomaten", "Kirschtomaten"), ("Tomate", "Tomaten, gehackt"), ("Eier", "Ei(er), Größe M"), ("Griechischer Joghurt", "Joghurt natur (3,5 % Fett)"),
    ("Äpfel", "Apfel"), ("Bio Milch 1 l", "Milch"), ("Möhren", "Möhre(n)"), ("Hähnchenbrust", "Hähnchenbrustfilets"), ("Reis", "Reis"), ("zucchini", "Zucchini")])
def test_passt(wanted, ingredient):
    assert is_in(wanted, ingredient)


@pytest.mark.parametrize("wanted, ingredient", [
    ("Reis", "Reisessig"), ("Milch", "Kokosmilch"), ("Tomaten", "Tomatenmark"), ("Eier", "Eisbergsalat"), ("Butter", "Buttermilch"),
    ("Butter", "Erdnussbutter"), ("Feta", "Gouda"), ("Ei", "Reis"), ("", "Milch"), ("Zitrone", "Zitronensaft")])
def test_passt_nicht(wanted, ingredient):
    assert not is_in(wanted, ingredient)


def test_bewertung_ohne_vorratskram():
    fit = rate(["Zucchini", "Feta"], ["Zucchini", "Fetakäse", "Olivenöl", "Salz", "Nudeln, kurz", "Nudeln"])
    assert fit == {"uses": ["Zucchini", "Feta"], "missing": ["Nudeln"]}


def test_doppelte_treffer_nur_einmal_und_reihum():
    a = [{"id": 1, "name": "Feta mit Pesto"}, {"id": 2, "name": "Feta mit Pesto"}, {"id": 3, "name": "Risotto"}]
    b = [{"id": 4, "name": "Zucchini-Brei"}, {"id": 5, "name": "Risotto"}]
    assert [r["id"] for r in candidates([a, b], 9)] == [1, 4, 5]
    assert candidates([], 5) == [] and len(candidates([a, b], 2)) == 2


CATALOG = {
    "id": 7, "name": "Puffer &amp; Dip", "defaultServingSizeId": 2, "source": "official", "rating": 4.5, "totalRating": 12, "duration": 30,
    "thumbnail": {"landscape": "https://x/y.jpg", "portrait": None}, "url": "https://www.monsieur-cuisine.com/de/recipe/puffer",
    "servingSizes": [{"id": 1, "amount": 2}, {
        "id": 2, "amount": 4, "servingUnit": "Portionen", "preparationDuration": 10, "duration": 30,
        "ingredientGroups": [{"id": 9, "name": "AUSSERDEM"}],
        "ingredients": [{"amount": "200", "unit": "g", "name": "Joghurt", "ingredientGroupId": None}, {"amount": "2", "unit": None, "name": "Zucchini", "ingredientGroupId": 9},
                        {"amount": "1", "unit": "g", "name": None, "ingredientGroupId": 9}],
        "steps": [{"name": "200 g Joghurt abwiegen und dann noch viel mehr Te", "description": "200 g Joghurt abwiegen und dann noch viel mehr Text dazu.", "deviceSetting": {"mode": "scale", "settings": [{"weight": 200}]}},
                  {"name": "Manuelles Kochen", "description": "Rühren.", "deviceSetting": {"mode": "customized", "reverse": True, "settings": [{"speed": 2, "temperature": 95, "time": 60}]}},
                  {"name": "Backen", "description": "Im Ofen.", "deviceSetting": None}]}]}


def test_katalogrezept_lesen():
    r = recipe_from_catalog(CATALOG)
    assert (r.title, r.servings, r.ready_in_min) == ("Puffer & Dip", 4, 30)
    assert names(r) == ["Joghurt", "Zucchini"] and [g.name for g in r.groups] == ["", "AUSSERDEM"]
    assert r.steps[0].setting.weight == 200 and not r.steps[0].title.endswith(" Te")
    s = r.steps[1].setting
    assert (s.time_s, s.temperature, s.speed, s.clockwise) == (60, 95, 2, False) and r.steps[2].setting is None
    assert catalog_summary(CATALOG)["official"] and catalog_summary(CATALOG)["image"] == "https://x/y.jpg"


def test_leeres_katalogrezept():
    assert recipe_from_catalog({}).steps == [] and catalog_summary({"thumbnail": None})["image"] == ""
    assert clean("500 g") == "500 g"
