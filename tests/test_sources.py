"""Tests für mcbridge.sources: schema.org-Parsing, insb. Zutatengruppen."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components" / "monsieur_cuisine"))

from mcbridge.sources import from_schema_org  # noqa: E402


def test_plain_ingredients_stay_in_one_group():
    data = {
        "name": "Einfach",
        "recipeIngredient": ["200 g Mehl", "Salz", "Pfeffer nach Geschmack"],
    }
    r = from_schema_org(data)
    assert len(r.groups) == 1
    assert r.groups[0].name == "Zutaten"
    names = [i.name for i in r.groups[0].ingredients]
    assert names == ["Mehl", "Salz", "Pfeffer nach Geschmack"]


def test_heading_lines_become_ingredient_groups():
    data = {
        "name": "Testkuchen",
        "recipeIngredient": [
            "Für den Teig:",
            "200 g Mehl",
            "2 Eier",
            "Für die Füllung:",
            "100 g Zucker",
            "Salz",
        ],
    }
    r = from_schema_org(data)
    assert [g.name for g in r.groups] == ["Für den Teig", "Für die Füllung"]
    assert [i.name for i in r.groups[0].ingredients] == ["Mehl", "Eier"]
    assert [i.name for i in r.groups[1].ingredients] == ["Zucker", "Salz"]


def test_heading_as_first_line_renames_default_group_without_empty_one():
    data = {
        "name": "Testkuchen",
        "recipeIngredient": ["Zutaten für den Belag:", "100 g Käse"],
    }
    r = from_schema_org(data)
    # Keine leere "Zutaten"-Gruppe vor der umbenannten Gruppe
    assert len(r.groups) == 1
    assert r.groups[0].name == "Zutaten für den Belag"
    assert [i.name for i in r.groups[0].ingredients] == ["Käse"]


def test_ingredient_without_amount_and_colonless_is_not_a_heading():
    data = {"name": "Test", "recipeIngredient": ["Zitronenschale, abgerieben"]}
    r = from_schema_org(data)
    assert len(r.groups) == 1
    assert r.groups[0].name == "Zutaten"
    assert [i.name for i in r.groups[0].ingredients] == ["Zitronenschale, abgerieben"]


def test_empty_ingredient_list_yields_no_groups():
    r = from_schema_org({"name": "Leer", "recipeIngredient": []})
    assert r.groups == []


def test_cookidoo_style_nobr_tag_is_stripped_from_instruction():
    # Cookidoo liefert Stufen-Ketten im "text"-Feld eingebettet in <nobr>,
    # z. B. "... und <nobr>6 Sek./Stufe 4.5</nobr> zerkleinern ...".
    data = {
        "name": "Test",
        "recipeInstructions": [
            {"@type": "HowToStep",
             "text": "Paprika und Schinken in den Mixtopf geben, <nobr>6 Sek./Stufe 4.5</nobr> zerkleinern."}
        ],
    }
    r = from_schema_org(data)
    assert r.steps
    full_text = " ".join(s.description for s in r.steps)
    assert "<nobr>" not in full_text and "</nobr>" not in full_text
    assert any(s.setting and s.setting.time_s == 6 and s.setting.speed == 5 for s in r.steps)
