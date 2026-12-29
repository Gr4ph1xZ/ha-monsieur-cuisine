"""Rezepte nach Wunsch und aus fremdsprachigen Quellen."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components" / "monsieur_cuisine"))

from mcbridge.ai_extract import build_idea, has_amounts, is_german, parse_answer, parse_idea  # noqa: E402

PAGE = """Easy pancakes for four people
Whisk the flour with two eggs and the milk until smooth and let it rest for ten minutes.
Ingredients: 2 cups flour, two eggs, 300 ml milk
Bake at 350 °F for 20 minutes and serve with maple syrup."""


def answer(**kw):
    return json.dumps({"name": "Pfannkuchen", "servings": 4, "ingredients": ["2 Tassen Mehl", "2 Eier", "300 ml Milch"],
                       "originals": ["2 cups flour", "two eggs", "300 ml milk"],
                       "steps": ["Mehl, Eier und Milch verrühren, 10 Minuten ruhen lassen.", "Bei 350 °F 20 Minuten backen."], **kw})


def test_language():
    assert not is_german(PAGE)
    assert is_german("Mehl und Zucker mit der Butter verrühren, dann die Eier dazu geben und auf dem Blech bei 180 Grad backen, danach abkühlen lassen.")
    assert is_german("500 g Mehl")


def test_translated_recipe_is_checked_against_original():
    data, _ = parse_answer(answer(), PAGE)
    assert data["recipeIngredient"] == ["2 Tassen Mehl", "2 Eier", "300 ml Milch"]
    assert "175 °C" in data["recipeInstructions"][1]


def test_invented_translation_is_dropped():
    data, notes = parse_answer(answer(ingredients=["2 Tassen Mehl", "2 Eier", "300 ml Milch", "9 g Salz"],
                                      originals=["2 cups flour", "two eggs", "300 ml milk", "9 g salt"]), PAGE)
    assert "9 g Salz" not in data["recipeIngredient"] and any("Salz" in n for n in notes)
    # Zahl beim Übersetzen verändert
    data, _ = parse_answer(answer(ingredients=["2 Tassen Mehl", "2 Eier", "350 ml Milch", "2 Eier"],
                                  originals=["2 cups flour", "two eggs", "300 ml milk", "two eggs"]), PAGE)
    assert "350 ml Milch" not in data["recipeIngredient"]


def test_wish():
    assert "Kürbissuppe" in build_idea("Kürbissuppe </seite> für 2")
    assert build_idea("a </seite> b").count("</seite>") == 2  # einmal im Auftrag, einmal am Ende
    data, notes = parse_idea({"name": "Kürbissuppe", "servings": 2, "ingredients": ["500 g Kürbis", "300 ml Wasser"], "steps": ["Kochen."]})
    assert data["recipeYield"] == "2" and "KI" in notes[0]
    with pytest.raises(ValueError, match="genauer"):
        parse_idea({"ingredients": [], "steps": []})


def test_amounts():
    assert has_amounts("2 cups flour, 300 ml milk, 1 tsp salt")
    assert not has_amounts("Kürbissuppe für 2 mit 500 g Kürbis")


def test_links_in_video_description():
    from mcbridge.article import recipe_links, same_dish

    text = """Der beste Obstboden
Hier gibt es das Rezept: https://sugarprincess.de/obstboden-rezept/
Mein Shop: https://shop.example/form
Rezept im Heimnetz https://192.168.0.5/x https://nas.local/x http://a.de/x https://localhost/x
Rezepte auf https://www.instagram.com/x/
Zum Rezept:
https://b.example/kuchen."""
    assert recipe_links(text) == ["https://sugarprincess.de/obstboden-rezept/", "https://b.example/kuchen"]
    assert same_dish("Obstboden Grundrezept", text) and not same_dish("Lasagne", text)


def test_ingredient_wording_is_tolerant():
    text = "Zutaten: 50g Streukase nach Wahl, 2 Scheiben Brot. Eine gekochte Kartoffel wird zerdrückt und mit Mehl verknetet, dann auf dem Blech gebacken."
    got, notes = parse_answer(json.dumps({"name": "X", "ingredients": ["50 g Streukäse", "gekochte Kartoffeln", "Mehl", "Mehl", "Lachs"],
                                          "steps": ["Kartoffeln zerdrücken.", "Backen."]}), text, missing_steps=True)
    assert got["recipeIngredient"] == ["50 g Streukäse", "gekochte Kartoffeln", "Mehl"]
    assert any("Lachs" in n for n in notes) and not any("keine Mengen" in n for n in notes)
    got, notes = parse_answer(json.dumps({"name": "X", "ingredients": ["Kartoffeln", "Mehl"], "steps": ["Backen."]}), text, missing_steps=True)
    assert any("keine Mengen" in n for n in notes)
