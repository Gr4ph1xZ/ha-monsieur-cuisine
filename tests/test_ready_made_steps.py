"""Rezepte, die schon Maschinenstufen mitbringen: Wiegen, Zugeben, Titel, Teigstufe, Vorheizen."""
from mcbridge import from_schema_org
from mcbridge.appliances import suggest
from mcbridge.edit import add_missing_scales, name_amounts

STEPS = [
    "Weizen in den Mixtopf geben, 40 Sek./Stufe 10 mahlen und mit dem Spatel nach unten schieben.",
    "Mehl, Wasser, Hefe, Öl, Salz und Zucker zugeben und Teig \ue001/2 Min. kneten.",
    "Teig in 8 Stücke teilen und ca. 30 Minuten gehen lassen. Am Ende dieser Zeit Backofen auf 220°C vorheizen und 2 Backbleche mit Backpapier belegen.",
    "Emmentaler, Frühlingszwiebeln, Zwiebeln, Schinkenwürfel und Pfeffer in den Mixtopf geben und 5 Sek./Stufe 5 zerkleinern.",
    "Fladen 18-20 Minuten (220°C) backen.",
]
ITEMS = ["100 g Weizenkörner", "300 g Mehl", "200 g Wasser", "&frac12; Würfel Hefe", "25 g Olivenöl", "1 TL Salz", "1 Prise Zucker",
         "100 g Emmentaler", "2 Frühlingszwiebeln", "100 g rote Zwiebeln", "125 g Katenschinkenwürfel", "&frac14; TL Pfeffer"]


def recipe():
    r = from_schema_org({"name": "Fladen", "recipeIngredient": ITEMS, "recipeInstructions": [{"@type": "HowToStep", "text": t} for t in STEPS]})
    add_missing_scales(r)
    name_amounts(r)
    return r


def test_order_and_titles():
    assert [s.title for s in recipe().steps][:6] == [
        "Weizenkörner einwiegen", "Weizen mahlen", "Mehl einwiegen", "Wasser einwiegen", "Olivenöl einwiegen", "Teig kneten"]


def test_weighed_is_not_added_twice():
    steps = {s.title: s for s in recipe().steps}
    assert steps["Weizen mahlen"].description == "Weizen mahlen und mit dem Spatel nach unten schieben."
    assert steps["Teig kneten"].description == "Hefe, Salz und Zucker zugeben und Teig kneten. Zutaten: ½ Würfel Hefe, 1 Tl Salz, 1 Prise Zucker."
    assert steps["Zerkleinern"].description == "Frühlingszwiebeln und Pfeffer in den Mixtopf geben und zerkleinern. Zutaten: 2 Frühlingszwiebeln, ¼ Tl Pfeffer."


def test_dough_symbol():
    knead = next(s for s in recipe().steps if s.title == "Teig kneten")
    assert knead.setting.time_s == 120 and knead.setting.speed == 3


def test_preheating_is_not_baking():
    steps = recipe().steps
    hits = suggest([{"title": s.title, "text": s.description} for s in steps], [{"id": "f", "kind": "air_fryer", "name": "F", "start": False}])
    assert [bool(h) for h in hits] == [False] * (len(steps) - 1) + [True]


def test_other_ingredient_is_not_taken_for_an_abbreviation():
    r = from_schema_org({"name": "Soße", "recipeIngredient": ["400 g Tomaten", "50 g Tomatenmark"],
                         "recipeInstructions": ["Tomaten in den Mixtopf geben und 5 Sek./Stufe 5 zerkleinern."]})
    add_missing_scales(r)
    assert [s.title for s in r.steps] == ["Tomaten einwiegen", "Tomaten zerkleinern"]
    assert any("Tomatenmark" in w for w in r.warnings)
