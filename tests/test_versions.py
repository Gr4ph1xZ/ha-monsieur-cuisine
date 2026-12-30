"""Zwei Versionen je Rezept, Bilder aus Videos, nichts abschneiden."""
import io
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components" / "monsieur_cuisine"))

from mcbridge.edit import adapted, add_missing_scales, has_machine_steps, made_classic, name_amounts, scales_only, uses  # noqa: E402
from mcbridge.models import MAX_DESCRIPTION, MAX_TITLE, Ingredient, IngredientGroup, MachineSetting, Recipe, Step  # noqa: E402
from mcbridge.payload import build_payload  # noqa: E402
from mcbridge.pictures import build_best, build_check, build_pick, crops, landscape, parse_best, parse_check, parse_pick, sheets, small  # noqa: E402
from mcbridge.shopping import is_pantry, learn, suggestions  # noqa: E402
from mcbridge.translator import make_title, translate_step  # noqa: E402

PIL = pytest.importorskip("PIL.Image")


def lasagne():
    return Recipe(title="Linsen-Lasagne", servings=4, groups=[IngredientGroup("Zutaten", [
        Ingredient("rote Linsen", "250", "g"), Ingredient("passierte Tomaten", "500", "g"), Ingredient("Zwiebel(n)", "1", ""),
        Ingredient("Olivenöl", "1", "EL"), Ingredient("Streukäse", "52", "g")])], steps=[
        Step("Zwiebel würfeln", "Zwiebel würfeln und im Olivenöl anbraten."),
        Step("Linsen kochen", "Linsen und Tomaten zugeben und 15 Minuten köcheln."),
        Step("Backen", "Mit Streukäse bestreuen und bei 180 °C 25 Minuten backen.")])


GOOD = {"steps": [
    {"title": "Zwiebel zerkleinern", "text": "Zwiebel zerkleinern.", "setting": {"time_s": 5, "temperature": 0, "speed": 5, "reverse": False}, "von": 1},
    {"title": "Linsen einwiegen", "text": "Linsen einwiegen.", "setting": {"weight": 250}, "von": 2},
    {"title": "Soße kochen", "text": "Tomaten zugeben und kochen.", "setting": {"time_s": 900, "temperature": 100, "speed": 1, "reverse": True}, "von": 2},
    {"title": "Backen", "text": "Mit Streukäse bei 180 °C 25 Minuten backen.", "setting": None, "von": 3}]}


def test_every_gram_ingredient_is_weighed():
    new = adapted(GOOD, lasagne())
    scales = [(s.title, s.setting.weight, s.source) for s in new.steps if s.setting and s.setting.mode == "scale"]
    assert scales == [("Linsen einwiegen", 250, 2), ("passierte Tomaten einwiegen", 500, 2), ("Streukäse einwiegen", 50, 3)]
    titles = [s.title for s in new.steps]
    assert titles.index("passierte Tomaten einwiegen") < titles.index("Soße kochen")
    assert add_missing_scales(new) == 0 and has_machine_steps(new)


def test_whisk_never_chops():
    bad = {"steps": [{**GOOD["steps"][0], "text": "Die Zwiebel mit dem Rühraufsatz zerkleinern."}, *GOOD["steps"][1:]]}
    with pytest.raises(ValueError, match="Rühraufsatz"):
        adapted(bad, lasagne())


def test_hot_content_is_never_mixed_fast():
    grate = {"title": "Käse reiben", "text": "Streukäse reiben. Bei 180 °C 25 Minuten backen.", "setting": {"time_s": 15, "temperature": 0, "speed": 8, "reverse": False}}
    with pytest.raises(ValueError, match="noch heiß"):
        adapted({"steps": [*GOOD["steps"], grate]}, lasagne())
    adapted({"steps": [*GOOD["steps"], {"title": "Umfüllen", "text": "Alles in eine Form umfüllen.", "setting": None}, grate]}, lasagne())
    adapted({"steps": [*GOOD["steps"], {**grate, "title": "Soße pürieren"}]}, lasagne())


def test_machine_steps_name_amounts():
    new = adapted(GOOD, lasagne())
    assert new.steps[0].description == "Zwiebel zerkleinern. Zutaten: 1 Zwiebel."
    assert not any("Zutaten:" in s.description for s in new.steps if s.setting and s.setting.mode == "scale")
    r = Recipe(title="Dip", groups=[IngredientGroup("Zutaten", [Ingredient("Salz", "1", "TL"), Ingredient("Öl", "10", "EL")])], steps=[
        Step("Rühren", "Alles verrühren, 1 Minute.")])
    name_amounts(r)
    assert r.steps[0].description.endswith("Zutaten: 1 TL Salz, 10 EL Öl.")
    r.groups[0].ingredients = [Ingredient(f"Gewürzmischung Nummer {n} aus dem Laden", "1", "TL") for n in range(12)]
    r.steps = [Step("Rühren", "Alles verrühren.")]
    name_amounts(r)
    assert all(len(s.description) <= MAX_DESCRIPTION for s in r.steps) and " ".join(s.description for s in r.steps).count("Gewürzmischung") == 12
    assert r.steps[-1].description == "Alles verrühren."


def test_decimal_comma_is_not_a_missing_amount():
    r = Recipe(title="Dip", groups=[IngredientGroup("Zutaten", [Ingredient("Sambal Oelek", "0.5", "TL")])], steps=[Step("Rühren", "0,5 TL Sambal Oelek zugeben.")])
    name_amounts(r)
    assert r.steps[0].description == "0,5 TL Sambal Oelek zugeben."


def test_weighing_without_a_name_is_refused():
    with pytest.raises(ValueError, match="Name der Zutat"):
        adapted({"steps": [*GOOD["steps"], {"title": "Alles einwiegen", "text": "Alles einwiegen.", "setting": {"weight": 800}}]}, lasagne())


def test_weigh_everything_lists_everything():
    r = lasagne()
    assert len(uses(r, ["Zwiebel schneiden.", "Alle Zutaten abwiegen."])[1]) == 5


def test_step_pictures_are_checked():
    assert "Backen" in build_check(["Backen"]) and parse_check({"fits": [1, 7]}, 3) == {1}
    with pytest.raises(ValueError):
        parse_check({}, 3)
    assert parse_pick({"covers": [], "steps": [{"image": 2, "shows": "x"}, {"image": 0}]}, 5, 2)[1] == [2, 0]


def test_ingredients_per_step():
    r = lasagne()
    assert uses(r, ["Alles vermengen."]) == [[f"{i.amount} {i.unit} {i.name}".replace("  ", " ").replace("(n)", "") for i in r.groups[0].ingredients]]
    r = lasagne()
    assert uses(r, [s.description for s in r.steps]) == [["1 Zwiebel", "1 EL Olivenöl"], ["250 g rote Linsen", "500 g passierte Tomaten"], ["52 g Streukäse"]]


def test_scale_only_without_ai():
    new = scales_only(lasagne())
    assert [s.setting.weight for s in new.steps if s.setting] == [250, 500, 50] and not has_machine_steps(new)
    assert [s.source for s in new.steps] == [1, 2, 2, 2, 3, 3]


def test_unnamed_ingredients_are_not_forgotten():
    base = Recipe(title="Brot", groups=[IngredientGroup("Zutaten", [Ingredient("Skyr", "150", "g"), Ingredient("Mehl", "200", "g")])],
                  steps=[Step("Vermengen", "Alles vermengen.")])
    assert [s.setting.weight for s in scales_only(base).steps if s.setting] == [150, 200]
    base.steps[0].description = "Teig rühren."
    assert add_missing_scales(base) == 0 and "Mehl kommt in keinem" in base.warnings[-1]


def test_missing_umlauts_do_not_double_a_step():
    base = Recipe(title="Brot", groups=[IngredientGroup("Zutaten", [Ingredient("Streukase nach Wahl", "50", "g")])], steps=[
        Step("Streukäse einwiegen", "50 g Streukäse einwiegen.", MachineSetting(mode="scale", weight=50))])
    assert add_missing_scales(base) == 0


def test_airfryer_recipe_uses_the_scale():
    base = Recipe(title="Airfryer Brot", groups=[IngredientGroup("Zutaten", [Ingredient("Skyr", "150", "g")])],
                  steps=[Step("Mischen", "Skyr verrühren und 8 Minuten backen.")])
    new = adapted({"steps": [{"title": "Backen", "text": "Skyr verrühren und 8 Minuten backen.", "setting": None}]}, base)
    assert new.steps[0].setting.weight == 150


def test_long_ai_texts_are_split_not_cut():
    words = "Die Nudelplatten abwechselnd mit der Soße in die Form schichten. " * 6 + "Bei 180 °C 25 Minuten backen. 15 Minuten köcheln."
    new = adapted({"steps": [GOOD["steps"][0], {"title": "Schichten", "text": words, "setting": None, "von": 3}]}, lasagne())
    assert all(len(s.description) <= MAX_DESCRIPTION for s in new.steps)
    assert " ".join(s.description for s in new.steps).count("schichten.") == 6


def test_classic_has_no_machine_words():
    base = lasagne()
    base.steps[1].setting = MachineSetting(mode="cooking", time_s=900, temperature=100, speed=1)
    new = made_classic({"steps": [{"title": "Kochen", "text": "Linsen 15 Minuten bei kleiner Hitze kochen.", "von": 2}]}, base)
    assert new.steps[0].setting is None and new.steps[0].source == 2
    with pytest.raises(ValueError, match="Küchenmaschine"):
        made_classic({"steps": [{"title": "Kochen", "text": "15 Minuten auf Stufe 1 kochen."}]}, base)


@pytest.mark.parametrize("text", [
    "Die gewürfelte Zwiebel zusammen mit dem fein gehackten Knoblauch und den Karotten in etwas Olivenöl glasig andünsten",
    "Alles miteinander vermischen und auf die Brote geben.",
])
def test_titles_are_never_broken_off(text):
    title = make_title(text)
    assert "…" not in title and len(title) <= MAX_TITLE and text.startswith(title)


def test_long_sentences_are_kept_completely():
    text = "Zuerst " + ", ".join(f"Zutat Nummer {n} klein schneiden" for n in range(20)) + "."
    steps = translate_step(text, [])
    assert all(len(s.description) <= MAX_DESCRIPTION for s in steps)
    assert " ".join(s.description for s in steps).count("schneiden") == 20


def test_description_ends_with_a_sentence():
    r = lasagne()
    r.description = "Ein schneller Klassiker mit viel Eiweiß für die ganze Familie. " * 6
    text = build_payload(r)["description"]
    assert len(text) <= 240 and text.endswith("Familie.")


def picture(size, color="red"):
    out = io.BytesIO()
    PIL.new("RGB", size, color).save(out, "JPEG")
    return out.getvalue()


def size(data):
    return PIL.open(io.BytesIO(data)).size


def test_pictures():
    assert size(landscape(picture((720, 1280)), 50, 90)) == (720, 540)
    assert size(landscape(picture((1280, 720)))) == (1280, 720)
    assert size(landscape(picture((3000, 600)), 100, 0))[0] <= 1600
    assert size(small(picture((720, 1280)))) == (540, 960)
    pages = sheets([picture((720, 1280))] * 6)
    assert [size(p) for p in pages] == [(1086, 1926), (1086, 966)]


def test_pick_is_checked():
    assert "Lasagne" in build_pick("Lasagne", ["a"])
    assert parse_pick('{"covers": [3, 3, 5, 99], "steps": [1, 1, 99]}', 10, 3) == ([3, 5], [1, 0, 0])
    assert parse_pick({"covers": [], "steps": [1]}, 10, 3) == ([], [0, 0, 0])
    assert parse_pick({"covers": "x"}, 10, 1) == ([], [0])
    assert "Lasagne" in build_best("Lasagne") and parse_best({"best": 2}, 3) == 2
    with pytest.raises(ValueError):
        parse_best({"best": 4}, 3)
    split = PIL.new("RGB", (720, 1280), "red")
    split.paste("blue", (0, 640, 720, 1280))
    out = io.BytesIO()
    split.save(out, "JPEG")
    assert [size(c) for c in crops(out.getvalue())] == [(720, 540)] * 3 and len(crops(picture((1280, 720)))) == 1


@pytest.mark.parametrize("name,unit,pantry", [
    ("Olivenöl", "EL", True), ("Salz", "", True), ("Salz und Pfeffer", "", True), ("Wasser", "ml", True), ("Paprikapulver", "TL", True),
    ("Tomatenmark", "EL", True), ("Paprika", "", False), ("Butter", "g", False), ("Streukäse", "g", False), ("Zwiebel(n)", "", False),
    ("Salzstangen", "g", False), ("Curry", "", True), ("Frischkäse", "g", False), ("Köln-Brötchen", "", False), ("Kräuterquark", "g", False), ("Gewürzgurken", "", False), ("frischer Schnittlauch", "", False),
])
def test_pantry(name, unit, pantry):
    assert is_pantry({"name": name, "amount": "1", "unit": unit}) is pantry


def test_selection_learns():
    ings = [{"name": "Butter", "amount": "30", "unit": "g"}, {"name": "Olivenöl", "amount": "1", "unit": "EL"}, {"name": "Mehl", "amount": "1", "unit": "kg"}]
    first = suggestions([{"summary": "Mehl"}], ings, {})
    assert [(i["index"], i["selected"], i["on_list"]) for i in first] == [(0, True, False), (1, False, False), (2, True, True)]
    once = learn(ings, {0}, {})
    assert suggestions([], ings, once)[2]["selected"]
    twice = learn(ings, {0}, once)
    assert not suggestions([], ings, twice)[2]["selected"]
    assert suggestions([], ings, learn(ings, {0, 2}, twice))[2]["selected"]
