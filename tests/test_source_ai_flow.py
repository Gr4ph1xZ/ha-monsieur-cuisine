"""Reihenfolge beim Lesen einer Adresse: Rezeptdaten zuerst, KI nur im Notfall.

``__init__.py`` braucht Home Assistant; geprüft werden hier nur die beiden
Lesefunktionen, herausgelöst aus dem echten Quelltext.
"""
import ast
import asyncio
import json
import logging
import sys
from pathlib import Path
from urllib.parse import urlparse

import pytest

COMPONENT = Path(__file__).resolve().parents[1] / "custom_components" / "monsieur_cuisine"
sys.path.insert(0, str(COMPONENT))

from mcbridge import from_html, from_schema_org  # noqa: E402
from mcbridge.ai_extract import build_instructions, is_german, page_text, parse_answer  # noqa: E402
from mcbridge.article import find_linked_recipe  # noqa: E402
from mcbridge.models import Recipe  # noqa: E402
from mcbridge.sources import fill_times, looks_merged  # noqa: E402
from mcbridge.payload import STATUS_PRIVATE, build_payload  # noqa: E402


class HomeAssistantError(Exception):
    pass


class McApiError(Exception):
    pass


NS = dict(is_german=is_german, ClientError=OSError, looks_merged=looks_merged, Any=object, asyncio=asyncio, urlparse=urlparse, from_html=from_html, from_schema_org=from_schema_org,
          build_instructions=build_instructions, page_text=page_text, parse_answer=parse_answer,
          find_linked_recipe=find_linked_recipe, Recipe=Recipe, HomeAssistantError=HomeAssistantError,
          HomeAssistant=object, ServiceCall=object, McClient=object, McApiError=McApiError,
          build_payload=build_payload, STATUS_PRIVATE=STATUS_PRIVATE, AI_TIMEOUT=5, _LOGGER=logging.getLogger("t"),
          COOKIDOO_HOSTS=("cookidoo.de", "cookidoo.com", "cookidoo.international"))
_tree = ast.parse((COMPONENT / "__init__.py").read_text(encoding="utf-8"))
_tree.body = [n for n in _tree.body if getattr(n, "name", "") in ("_recipe_from_url", "_recipe_from_ai", "_ask_ai", "_is_cookidoo", "_host_in", "_load_page", "_publish_private")]
exec(compile(_tree, "init", "exec"), NS)

PLAIN = "<h1>Suppe</h1><p>500 g Kartoffeln und Salz 20 Minuten kochen.</p>"
SCHEMA = '<script type="application/ld+json">' + json.dumps(
    {"@type": "Recipe", "name": "Echt", "recipeIngredient": ["1 Ei"], "recipeInstructions": "Kochen."}) + "</script>"
ANSWER = json.dumps({"name": "Suppe", "servings": None, "ingredients": ["500 g Kartoffeln", "Salz"],
                     "steps": ["20 Minuten kochen."]})


class Hass:
    def __init__(self, *answers):
        self.answers, self.asked, self.services = list(answers), [], self

    async def async_call(self, domain, service, data, blocking, return_response):
        assert (domain, service, blocking, return_response) == ("ai_task", "generate_data", True, True)
        self.asked.append(data["entity_id"])
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return {"data": answer}


class Session:
    def __init__(self, html, status=200):
        self.html, self.status = html, status

    def get(self, url, headers):
        return self

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def text(self, errors="strict"):
        return self.html


def run(hass, session, url="https://blog.example/suppe", ai=("ai_task.a", "ai_task.b")):
    return asyncio.run(NS["_recipe_from_url"](hass, session, url, {}, list(ai)))


def test_structured_recipe_never_asks_ai():
    hass = Hass()
    assert run(hass, Session(SCHEMA)).title == "Echt"
    assert hass.asked == []


def test_first_model_answers():
    hass = Hass(ANSWER)
    assert run(hass, Session(PLAIN)).title == "Suppe"
    assert hass.asked == ["ai_task.a"]


@pytest.mark.parametrize("bad", ["Unsinn", HomeAssistantError("aus"), TimeoutError()])
def test_second_model_takes_over(bad):
    hass = Hass(bad, ANSWER)
    assert run(hass, Session(PLAIN)).title == "Suppe"
    assert hass.asked == ["ai_task.a", "ai_task.b"]


@pytest.mark.parametrize("session,url,ai", [
    (Session(PLAIN), "https://blog.example/x", ()),
    (Session(PLAIN, 404), "https://blog.example/x", ("ai_task.a",)),
    (Session(PLAIN), "https://cookidoo.de/recipes/recipe/de-DE/r1", ("ai_task.a",)),
])
def test_ai_is_not_asked(session, url, ai):
    hass = Hass()
    with pytest.raises(HomeAssistantError):
        run(hass, session, url, ai)
    assert hass.asked == []


IMAGES = {"detailsImage": {"landscapeMediaId": 1}, "thumbnail": {"landscapeMediaId": 2}}


class Client:
    def __init__(self, fail=False):
        self.fail = fail

    async def get_own_recipe(self, rid):
        return {"id": rid, "status": "draft", "servingSizes": [{"id": 77}]}

    async def update_recipe(self, rid, payload):
        if self.fail:
            raise McApiError("nein")
        self.payload = payload
        return {"id": rid, "status": payload["status"]}


def test_new_recipe_is_published_in_second_step():
    client, recipe = Client(), Recipe(title="S")
    result = asyncio.run(NS["_publish_private"](client, recipe, {"id": 5, "status": "draft"}, IMAGES))
    assert result == {"id": 5, "status": STATUS_PRIVATE}
    assert client.payload["servingSizes"][0]["id"] == 77
    assert client.payload["detailsImage"] == IMAGES["detailsImage"]
    assert recipe.warnings == []


def test_failed_publish_keeps_draft():
    recipe = Recipe(title="S")
    result = asyncio.run(NS["_publish_private"](Client(True), recipe, {"id": 5, "status": "draft"}, IMAGES))
    assert result["status"] == "draft" and "bleibt aber Entwurf" in recipe.warnings[0]


def test_refused_page_says_why():
    with pytest.raises(HomeAssistantError, match="HTTP 403"):
        run(Hass(), Session("<h1>Forbidden</h1>", 403))


def _merged():
    names = ["Zwiebel", "Öl", "Salz", "Pfeffer"] * 4
    return '<script type="application/ld+json">' + json.dumps({"@type": "Recipe", "name": "Drei Suppen",
        "recipeIngredient": names, "recipeInstructions": "Kochen."}) + "</script>" + PLAIN


def test_article_with_several_recipes_goes_to_ai():
    assert run(Hass(ANSWER), Session(_merged())).title == "Suppe"
    assert run(Hass("Unsinn", "Unsinn"), Session(_merged())).title == "Drei Suppen"  # sonst wie bisher
    assert run(Hass(), Session(_merged()), ai=()).title == "Drei Suppen"


def test_missing_times_are_estimated():
    r = from_schema_org({"name": "Das Rezept Rezept", "recipeIngredient": ["1 Ei"],
                         "recipeInstructions": ["10 bis 15 Minuten kochen.", "1 Stunde ruhen lassen."]})
    fill_times(r)
    assert (r.title, r.preparation_min, r.ready_in_min) == ("Das Rezept", 10, 85) and "geschätzt" in r.warnings[-1]
    r = from_schema_org({"name": "X", "totalTime": "PT5M", "recipeIngredient": ["1 Ei"], "recipeInstructions": ["Kochen."]})
    fill_times(r)
    assert (r.preparation_min, r.ready_in_min, r.warnings) == (5, 5, [])


def test_missing_preparation_is_written_by_ai():
    text = "Pasta: 250 g Nudeln, 200 ml Sahne"
    answer = {"name": "Pasta", "servings": None, "ingredients": ["250 g Nudeln", "200 ml Sahne"], "steps": ["9 Minuten kochen."]}
    with pytest.raises(ValueError):
        parse_answer(answer, text)
    data, warnings = parse_answer(answer, text, missing_steps=True)
    assert data["recipeInstructions"] and "Zubereitung hat eine KI" in warnings[0]
    prompt = build_instructions(text, True)
    assert "fehlt die Zubereitung" in prompt and prompt.count("<seite>\n") == 1 and "kein vollständiges Rezept" not in prompt


def test_titles():
    from mcbridge.translator import make_title
    assert make_title("Mit Salz, Pfeffer und Majoran würzen.") == "Mit Salz, Pfeffer und Majoran würzen"
    assert make_title("Kartoffeln schälen, waschen und würfeln.") == "Kartoffeln schälen"
