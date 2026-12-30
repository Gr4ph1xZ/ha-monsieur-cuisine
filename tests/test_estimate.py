"""Fehlende Mengen schätzen und als Schätzung markieren."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components" / "monsieur_cuisine"))

from mcbridge.edit import adapted, scales_only, uses  # noqa: E402
from mcbridge.estimate import apply_estimate, apply_times, build_estimate, build_times, gaps, needs_estimate, steps_without_time  # noqa: E402
from mcbridge.models import Ingredient, IngredientGroup, MachineSetting, Recipe, Step  # noqa: E402
from mcbridge.shopping import plan  # noqa: E402
from mcbridge.sources import minutes_in_steps  # noqa: E402


def bread():
    return Recipe(title="Flatbread", servings=2, groups=[IngredientGroup("Zutaten", [
        Ingredient("Mehl"), Ingredient("Tofu", "200", "g"), Ingredient("Salz"), Ingredient("Joghurt")])],
        steps=[Step("Teig", "Kartoffeln zerdrücken und mit Mehl verkneten."), Step("Belegen", "Mit Tofu und Joghurt belegen.")],
        warnings=["In der Quelle stehen keine Mengen. x", "bleibt"])


GOOD = {"amounts": [{"nr": 1, "amount": 152, "unit": "g"}, {"nr": 2, "amount": 999, "unit": "g"}, {"nr": 4, "amount": "100", "unit": "ml"}],
        "missing": [{"name": "Kartoffeln", "amount": 400, "unit": "g"}, {"name": "Lachs", "amount": 100, "unit": "g"}, {"name": "Mehl", "amount": 9, "unit": "g"}]}


def test_estimate_is_marked_and_keeps_known_amounts():
    r = bread()
    assert needs_estimate(r) and "Flatbread" in build_estimate(r)
    assert apply_estimate(GOOD, r) == 3
    assert [(i.amount, i.unit, i.name) for i in r.groups[0].ingredients] == [
        ("400", "g", "Kartoffeln (geschätzt)"), ("150", "g", "Mehl (geschätzt)"), ("200", "g", "Tofu"), ("", "", "Salz"), ("100", "g", "Joghurt (geschätzt)")]
    assert "geschätzt" in r.description and r.warnings[0] == "bleibt" and "geschätzt" in r.warnings[1] and not needs_estimate(r)


def test_weighing_steps_say_so():
    r = bread()
    apply_estimate(GOOD, r)
    steps = {s.title: s.description for s in scales_only(r).steps if s.setting}
    assert steps["Mehl einwiegen"] == "Richtwert (geschätzt): 150 g Mehl abwiegen." and steps["Tofu einwiegen"] == "200 g Tofu abwiegen."
    assert uses(r, [s.description for s in r.steps])[0] == ["400 g Kartoffeln (geschätzt)", "150 g Mehl (geschätzt)"]
    new = adapted({"steps": [{"title": "Mehl einwiegen", "text": "150 g Mehl einwiegen.", "setting": {"weight": 150}},
                             {"title": "Kneten", "text": "Kartoffeln und Mehl kneten, Tofu und Joghurt dazu.", "setting": None}]}, r)
    assert new.steps[0].description == "Richtwert (geschätzt): 150 g Mehl einwiegen."


def test_shopping_note_says_so():
    r = bread()
    apply_estimate(GOOD, r)
    todo = plan([], "Flatbread", [vars(i) for i in r.groups[0].ingredients])
    assert todo[0]["name"] == "Kartoffeln" and "geschätzt" in todo[0]["note"]


@pytest.mark.parametrize("bad", [{"amounts": [{"nr": 1, "amount": 150, "unit": "g"}]}, {"amounts": [{"nr": 1, "amount": 99999, "unit": "g"}, GOOD["amounts"][2]]}, {}])
def test_incomplete_estimate_changes_nothing(bad):
    r = bread()
    with pytest.raises(ValueError):
        apply_estimate(bad, r)
    assert r == bread()


def test_times_are_estimated_and_marked():
    r = bread()
    r.steps += [Step("Backen", "Die Kuchen im Backofen backen."), Step("Braten", "Tofu 5 Minuten anbraten."), Step("Kochen", "Soße kochen.")]
    apply_estimate(GOOD, r)
    assert steps_without_time(r) == [3, 5] and "gesucht" in build_times(r)
    assert apply_times({"times": [{"step": 3, "minutes": 25, "temperature": 200}, {"step": 4, "minutes": 9}, {"step": 5, "minutes": 10, "temperature": None, "heat": "kleine"}]}, r) == 2
    assert r.steps[2].description == "Die Kuchen im Backofen backen. Etwa 25 Minuten bei 200 °C (geschätzt)."
    assert r.steps[3].description == "Tofu 5 Minuten anbraten." and r.steps[4].description == "Soße kochen. Etwa 10 Minuten bei kleiner Hitze (geschätzt)."
    assert steps_without_time(r) == []
    with pytest.raises(ValueError):
        apply_times({"times": [{"step": 3, "minutes": 9999}]}, r)


def test_same_ingredient_in_dough_and_topping():
    r = bread()
    r.groups[0].ingredients = [Ingredient("Kräuter", "10", "g"), Ingredient("Kräuter", "5", "g"), Ingredient("Mehl", "9", "g")]
    assert uses(r, ["Mehl und Kräuter kneten.", "Backen.", "Mit Kräutern bestreuen."]) == [["10 g Kräuter", "9 g Mehl"], [], ["5 g Kräuter"]]


def test_single_missing_amount_is_estimated_but_not_salt():
    r = bread()
    r.groups[0].ingredients = [Ingredient("Mehl", "200", "g"), Ingredient("Olivenöl"), Ingredient("Salz")]
    assert not needs_estimate(r)
    r.groups[0].ingredients += [Ingredient("lauwarmes Wasser")]
    assert needs_estimate(r)
    with pytest.raises(ValueError):
        apply_estimate({"amounts": []}, r)
    assert apply_estimate({"amounts": [{"nr": 4, "amount": 120, "unit": "ml"}]}, r) == 1
    assert r.description == "Einzelne Mengen geschätzt." and "nicht alle Mengen" in r.warnings[-1]


def test_oven_step_without_temperature():
    r = bread()
    r.steps = [Step("Backen", "25 Minuten im Ofen backen."), Step("Kochen", "Reis kochen."), Step("Ruhen", "Nach 15 Minuten abgießen.")]
    answer = {"times": [{"step": 1, "minutes": 99, "temperature": 190}, {"step": 2, "minutes": None}]}
    assert apply_times(answer, r) == 1
    assert [s.description for s in r.steps[:2]] == ["25 Minuten im Ofen backen. Bei 190 °C (geschätzt).", "Reis kochen."]
    r.steps = [Step("Vorheizen", "Ofen auf 200 °C vorheizen."), Step("Backen", "25 Minuten backen.")]
    assert steps_without_time(r) == []


def test_gaps_name_unused_ingredients_and_missing_times():
    r = bread()
    r.groups[0].ingredients = [Ingredient("Mehl", "200", "g"), Ingredient("Olivenöl", "2", "EL"), Ingredient("Petersilie", "1", "EL")]
    r.steps = [Step("Teig", "Mehl und Öl verkneten."), Step("Backen", "Bei 200 °C backen.")]
    assert gaps(r) == ["Petersilie kommt in keinem Schritt vor", "in Schritt 2 fehlt die Zeit"]
    r.steps = [Step("Teig", "Mehl, Öl und Petersilie verkneten."), Step("Backen", "Bei 200 °C 20 Minuten backen.")]
    assert gaps(r) == []


def test_total_time_counts_text_and_machine_once():
    r = bread()
    r.steps = [Step("Kochen", "10 Minuten kochen.", MachineSetting(time_s=600, temperature=100, speed=1)),
               Step("Rühren", "Rühren.", MachineSetting(time_s=300, temperature=0, speed=1)), Step("Backen", "20–25 Minuten backen.")]
    assert minutes_in_steps(r) == 40


def test_basics_are_added_where_they_belong():
    r = bread()
    r.groups[0].ingredients = [Ingredient("Mehl"), Ingredient("Salz")]
    basics = [{"name": "Öl", "amount": 2, "unit": "EL", "step": 2}, {"name": "Salz", "amount": 1, "unit": "TL", "step": 1},
              {"name": "Rum", "amount": 2, "unit": "EL", "step": 1}, {"name": "Wasser", "amount": 50, "unit": "ml", "step": 9}]
    apply_estimate({"amounts": [{"nr": 1, "amount": 200, "unit": "g"}], "basics": basics}, r)
    assert [i.name for i in r.groups[0].ingredients] == ["Mehl (geschätzt)", "Salz", "Öl (geschätzt)"]
    assert r.steps[1].description == "Mit Tofu und Joghurt belegen. Dazu 2 EL Öl (geschätzt)."


POTATO = Recipe(title="Püree", groups=[IngredientGroup("Zutaten", [Ingredient("Kartoffeln", "600", "g")])], steps=[Step("Kochen", "Kartoffeln garen und zerdrücken.")])


def _machine(*steps):
    return adapted({"steps": [{"title": t, "text": x, "setting": s} for t, x, s in steps]}, POTATO)


def test_steaming_needs_water_and_potatoes_low_speed():
    weigh = ("Kartoffeln einwiegen", "600 g Kartoffeln in den Kocheinsatz wiegen.", {"weight": 600})
    water = ("Wasser einwiegen", "1000 g Wasser einwiegen.", {"weight": 1000})
    cook = ("Garen", "Im Kocheinsatz garen.", {"time_s": 1500, "temperature": 100, "speed": 1})
    pour = ("Abgießen", "Wasser abgießen, Kartoffeln in den Mixbehälter geben.", None)
    with pytest.raises(ValueError, match="Wasser"):
        _machine(weigh, cook)
    with pytest.raises(ValueError, match="kleistrig"):
        _machine(weigh, water, cook, pour, ("Zerdrücken", "Kartoffeln zerdrücken.", {"time_s": 10, "speed": 8}))
    r = _machine(weigh, water, cook, pour, ("Zerdrücken", "Kartoffeln zerdrücken.", {"time_s": 10, "speed": 3}), ("Messbecher entfernen", "Messbecher entfernen.", None))
    assert [s.title for s in r.steps][-1] == "Zerdrücken" and gaps(r, POTATO) == []
    r.steps *= 4
    assert "zu viele" in gaps(r, POTATO)[0]


def test_only_real_estimates_are_marked():
    base = Recipe(title="Brot", groups=[IngredientGroup("Zutaten", [Ingredient("Kartoffeln (geschätzt)", "600", "g"), Ingredient("Kräuter", "10", "g"), Ingredient("Kräuter", "10", "g")])],
                  steps=[Step("Kochen", "Kartoffeln kochen. Etwa 20 Minuten bei mittlerer Hitze (geschätzt)."), Step("Backen", "Backen. Etwa 15 Minuten bei 200 °C (geschätzt).")])
    r = adapted({"steps": [
        {"title": "Kräuter einwiegen", "text": "10 g Kräuter für den Belag wiegen.", "setting": {"weight": 10}},
        {"title": "Zerkleinern", "text": "Kräuter hacken.", "setting": {"time_s": 5, "speed": 5}},
        {"title": "Kartoffeln einwiegen", "text": "600 g Kartoffeln wiegen.", "setting": {"weight": 600}},
        {"title": "Wasser einwiegen", "text": "1000 g Wasser wiegen, Kocheinsatz mit Kartoffeln einsetzen.", "setting": {"weight": 1000}},
        {"title": "Garen", "text": "Garen.", "setting": {"time_s": 1500, "temperature": 100, "speed": 1}},
        {"title": "Backen", "text": "15 Minuten bei 200 °C backen.", "setting": None}]}, base)
    text = {s.title: s.description for s in r.steps}
    assert text["Zerkleinern"] == "Kräuter hacken." and "geschätzt" not in text["Wasser einwiegen"]
    assert text["Kartoffeln einwiegen"].startswith("Richtwert (geschätzt): ") and text["Backen"].endswith("Zeit ist ein Richtwert (geschätzt).")


def test_no_invented_accessories():
    with pytest.raises(ValueError, match="Schneidscheibe"):
        _machine(("Kartoffeln einwiegen", "600 g Kartoffeln wiegen.", {"weight": 600}), ("Reiben", "Reibscheibe einsetzen, Kartoffeln reiben.", {"time_s": 10, "speed": 4}))


def test_estimated_salt_fits_the_dish():
    r = Recipe(title="Brot", groups=[IngredientGroup("Zutaten", [Ingredient("Käse", "225", "g"), Ingredient("Brot"), Ingredient("Salz"), Ingredient("Pfeffer")])], steps=[Step("Mischen", "Alles mischen.")])
    apply_estimate({"amounts": [{"nr": 2, "amount": 100, "unit": "g"}, {"nr": 3, "amount": 1, "unit": "TL"}, {"nr": 4, "amount": 0.5, "unit": "TL"}]}, r)
    assert [(i.amount, i.unit) for i in r.groups[0].ingredients[2:]] == [("0,5", "TL"), ("0,25", "TL")]
    r = Recipe(title="Suppe", groups=[IngredientGroup("Zutaten", [Ingredient("Kürbis", "1000", "g"), Ingredient("Sahne"), Ingredient("Salz")])], steps=[Step("Kochen", "Alles kochen.")])
    apply_estimate({"amounts": [{"nr": 2, "amount": 200, "unit": "ml"}, {"nr": 3, "amount": 2, "unit": "TL"}]}, r)
    assert (r.groups[0].ingredients[2].amount, r.groups[0].ingredients[2].unit) == ("2", "TL")
