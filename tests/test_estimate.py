"""Fehlende Mengen schätzen und als Schätzung markieren."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components" / "monsieur_cuisine"))

from mcbridge.edit import adapted, scales_only, uses  # noqa: E402
from mcbridge.estimate import apply_estimate, build_estimate, needs_estimate  # noqa: E402
from mcbridge.models import Ingredient, IngredientGroup, Recipe, Step  # noqa: E402
from mcbridge.shopping import plan  # noqa: E402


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
    assert steps["Mehl einwiegen"] == "150 g Mehl abwiegen. Menge geschätzt." and steps["Tofu einwiegen"] == "200 g Tofu abwiegen."
    assert uses(r, [s.description for s in r.steps])[0] == ["400 g Kartoffeln (geschätzt)", "150 g Mehl (geschätzt)"]
    new = adapted({"steps": [{"title": "Mehl einwiegen", "text": "150 g Mehl einwiegen.", "setting": {"weight": 150}},
                             {"title": "Kneten", "text": "Kartoffeln und Mehl kneten, Tofu und Joghurt dazu.", "setting": None}]}, r)
    assert new.steps[0].description.endswith("Menge geschätzt.")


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


def test_only_when_much_is_missing():
    r = bread()
    r.groups[0].ingredients = [Ingredient("Mehl", "200", "g"), Ingredient("Butter", "50", "g"), Ingredient("Petersilie"), Ingredient("Salz")]
    assert not needs_estimate(r)
