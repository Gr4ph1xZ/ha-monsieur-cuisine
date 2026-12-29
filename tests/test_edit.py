"""Eigene Rezepte bearbeiten: verlustfrei lesen, prüfen, ändern, löschen."""
import asyncio
import copy
import json
import sys
from pathlib import Path

import pytest

COMPONENT = Path(__file__).resolve().parents[1] / "custom_components" / "monsieur_cuisine"
if str(COMPONENT) not in sys.path:
    sys.path.append(str(COMPONENT))

from mcbridge import build_payload, recipe_from_api  # noqa: E402
from mcbridge.client import McClient  # noqa: E402
from mcbridge.edit import (  # noqa: E402
    adapted, build_adapt_instructions, build_change_instructions, changes, from_edit, not_editable, parse_change, summary, to_edit,
)

API = {
    "id": 5, "status": "private-publish", "title": "Suppe &amp; Brot", "description": "",
    "complexity": {"id": 142}, "categories": [{"id": 220, "name": "x"}],
    "nutrients": [{"name": "calories", "unit": "kCal", "amount": 320}],
    "thumbnail": {"landscapeMedia": {"id": 7, "url": "https://x/t.jpg", "isAiGenerated": False}, "portraitMedia": None},
    "detailsImage": {"landscapeMedia": {"id": 8, "url": "https://x/d.jpg", "isAiGenerated": False}, "portraitMedia": None},
    "servingSizes": [{
        "id": 77, "amount": 4, "unit": "Portionen", "preparationTime": 5, "readyInTime": 30,
        "ingredientGroups": [{"id": 9, "name": "Zutaten", "ingredients": [
            {"name": "Butter", "amount": "30", "unit": "g", "systemIngredientId": 12},
            {"name": "Salz", "amount": "", "unit": "", "systemIngredientId": None}]}],
        "steps": [
            {"title": "Wiegen", "description": "Butter wiegen", "ingredients": [],
             "mode": {"type": "scale", "modeSetting": None, "deviceSettings": [{"order": 0, "weight": 30}]}},
            {"title": "Kochen", "description": "Alles kochen", "ingredients": [],
             "mode": {"type": "customized", "modeSetting": None, "deviceSettings": [
                 {"order": 0, "time": 600, "speed": 2, "temperature": 100, "clockwise": False}]}},
            {"title": "Servieren", "description": "", "ingredients": [], "mode": None}]}],
}


def BASE():
    return recipe_from_api(API)


def edit(**kw):
    return {**to_edit(recipe_from_api(API)), **copy.deepcopy(kw)}


def test_unchanged_round_trip():
    new = from_edit(edit(), BASE())
    assert changes(recipe_from_api(API), new) == [] and new.warnings == []
    p = build_payload(new, status=API["status"], existing=API)
    assert p["title"] == "Suppe & Brot"
    assert (p["complexityId"], p["categoryIds"], p["nutrients"][0]["amount"]) == (142, [220], 320)
    assert p["detailsImage"]["landscapeMediaId"] == 8 and p["thumbnail"]["landscapeMediaId"] == 7
    s = p["servingSizes"][0]
    assert s["id"] == 77 and s["ingredientGroups"][0]["ingredients"][0]["systemIngredientId"] == 12
    assert s["steps"][0]["mode"]["deviceSettings"] == [{"order": 0, "weight": 30}]
    assert s["steps"][1]["mode"]["deviceSettings"][0]["clockwise"] is False
    assert "mode" not in s["steps"][2]


def test_changes_are_readable_and_drop_stale_nutrients():
    e = edit(servings=2)
    e["groups"][0]["ingredients"][0]["amount"] = "15"
    e["groups"][0]["ingredients"][1] = {"name": "Pfeffer"}
    e["steps"][1]["setting"]["time_s"] = 300
    new = from_edit(e, BASE())
    diff = changes(recipe_from_api(API), new)
    assert "Portionen: 4 Portionen → 2 Portionen" in diff
    assert "Zutat: 30 g Butter → 15 g Butter" in diff
    assert "Neue Zutat: Pfeffer" in diff and "Zutat entfernt: Salz" in diff
    assert any(d.startswith("Schritt 2:") and "5 Min." in d for d in diff)
    assert new.nutrients_per_serving == {} and "Nährwerte" in new.warnings[0]


def test_hot_and_fast_is_flagged_only_when_new():
    e = edit()
    e["steps"][1]["setting"].update(speed=8, reverse=False)
    assert "herausspritzen" in from_edit(e, BASE()).warnings[0]


@pytest.mark.parametrize("field,value,message", [
    ("title", "", "Titel fehlt"), ("title", "x" * 81, "zu lang"), ("servings", 0, "zwischen"),
    ("servings", "viele", "ganze Zahl"), ("groups", [], "mindestens eine Zutat"), ("steps", [], "mindestens einen Schritt"),
    ("steps", "kochen", "falsch aufgebaut"),
    ("steps", [{"title": "a", "setting": {"temperature": 200}}], "Temperatur"),
    ("steps", [{"title": "a", "setting": {"speed": 11}}], "Stufe"),
    ("steps", [{"title": "a", "setting": {"speed": 1.5}}], "ganze Zahl"),
    ("steps", [{"title": "a", "setting": {"reverse": "false"}}], "Linkslauf"),
    ("steps", [{"title": "a", "text": "x" * 241}], "zu lang"),
])
def test_bad_values_are_refused(field, value, message):
    with pytest.raises(ValueError, match=message):
        from_edit(edit(**{field: value}), BASE())


def test_what_cannot_be_represented_is_not_editable():
    assert not_editable(API) == ""
    for change in (
        lambda d: d["servingSizes"].append({}),
        lambda d: d["servingSizes"][0]["steps"][1]["mode"].update(type="steaming"),
        lambda d: d["servingSizes"][0]["steps"][1]["mode"]["deviceSettings"].append({}),
        lambda d: d["servingSizes"][0]["steps"][0].update(ingredients=[{"id": 1}]),
    ):
        data = copy.deepcopy(API)
        change(data)
        assert not_editable(data)


def test_ai_answer_formats():
    e = edit(servings=2)
    for answer in (e, json.dumps(e), f"<think>{{}}</think>```json\n{json.dumps(e)}\n```", {"wunsch": "", "rezept": e}):
        assert parse_change(answer)["servings"] == 2
    with pytest.raises(ValueError):
        parse_change("Das geht leider nicht.")
    with pytest.raises(ValueError):
        parse_change({"title": "nur Titel"})
    assert '"wunsch": "halbieren"' in build_change_instructions(e, "halbieren")


def test_summary():
    s = summary({**API, "readyInTime": 30, "updatedAt": "2026-01-01 00:00:00"})
    assert (s["title"], s["image"], s["ready_in_min"]) == ("Suppe & Brot", "https://x/t.jpg", 30)


def test_private_needs_times():
    r = recipe_from_api(API)
    r.preparation_min = r.ready_in_min = 0
    s = build_payload(r, status="private-publish")["servingSizes"][0]
    assert (s["preparationTime"], s["readyInTime"]) == (1, 1)


def test_client_lists_all_pages_without_trash_and_trashes():
    client, calls = McClient(None, None), []

    async def request(method, path, *, params=None, json=None):
        calls.append((method, path, json))
        return {"totalPage": 2, "recipes": [{"id": params["page"], "status": "draft"}, {"id": 9, "status": "trash"}]} if params else {}

    client._request = request
    assert [r["id"] for r in asyncio.run(client.all_own_recipes())] == [1, 2]
    asyncio.run(client.delete_recipe(5))
    assert calls[-1] == ("PATCH", "api/v3/auth/user/recipes/5", {"status": "trash"})


def plain():
    r = recipe_from_api(API)
    for s in r.steps:
        s.setting = None
    r.steps[1].description = "20 Minuten bei 100 Grad kochen"
    return r


def ai_steps(**cook):
    return {**to_edit(plain()), "servings": 99, "groups": [{"name": "x", "ingredients": [{"name": "Gift"}]}], "steps": [
        {"title": "Butter einwiegen", "text": "", "setting": {"weight": 33}},
        {"title": "Kochen", "text": "20 Minuten bei 100 Grad", "setting":
            {"time_s": 1200, "temperature": 100, "speed": 1, "reverse": True, **cook}}]}


def test_adapt_only_takes_steps():
    new = adapted(ai_steps(), plain())
    assert new.servings == 4 and new.groups == plain().groups and new.nutrients_per_serving
    assert new.steps[0].setting.weight == 35 and new.steps[1].setting.time_s == 1200
    assert "geschätzt" in new.warnings[-1]
    assert "Monsieur Cuisine" in build_adapt_instructions(to_edit(plain()))


@pytest.mark.parametrize("cook,message", [
    ({"speed": 4}, "Linkslauf"), ({"speed": 6, "reverse": False}, "heißem Inhalt"), ({"time_s": 0}, "Zeit fehlt"),
])
def test_adapt_refuses_unsafe_settings(cook, message):
    with pytest.raises(ValueError, match=message):
        adapted(ai_steps(**cook), plain())


def test_adapt_must_not_lose_details_or_do_nothing():
    lost = ai_steps(time_s=600)
    lost["steps"][1]["text"] = "kochen"
    with pytest.raises(ValueError, match="fehlen: 20"):
        adapted(lost, plain())
    nothing = to_edit(plain())
    new = adapted(nothing, plain())  # Backofen-Rezept: wenigstens die Waage
    assert [s.setting.mode for s in new.steps if s.setting] and new.steps[0].setting.mode == "scale"


def test_target_weight_is_shown_and_never_stale():
    r = recipe_from_api(API)
    step = build_payload(r)["servingSizes"][0]["steps"][0]
    assert step["title"] == "Wiegen (30 g)" and step["description"] == "Zielgewicht: 30 g. Butter wiegen"
    data = copy.deepcopy(API)
    data["servingSizes"][0]["steps"][0].update(title=step["title"], description=step["description"])
    again = recipe_from_api(data)
    assert (again.steps[0].title, again.steps[0].description) == ("Wiegen", "Butter wiegen")
    again.steps[0].setting.weight = 50
    assert build_payload(again)["servingSizes"][0]["steps"][0]["title"] == "Wiegen (50 g)"
    again.steps[0].title, again.steps[0].description = "x" * 80, "50g Butter"
    step = build_payload(again)["servingSizes"][0]["steps"][0]
    assert len(step["title"]) == 80 and step["title"].endswith("(50 g)") and step["description"] == "50g Butter"
