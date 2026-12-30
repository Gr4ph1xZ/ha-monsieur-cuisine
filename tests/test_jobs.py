"""Rezepte in Arbeit: Namen der Aufträge und Schutz für Cookidoo."""
import ast
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1] / "custom_components" / "monsieur_cuisine"


def _label():
    from urllib.parse import unquote, urlsplit
    tree = ast.parse((ROOT / "jobs.py").read_text(encoding="utf-8"))
    parts = [n for n in tree.body if (isinstance(n, ast.FunctionDef) and n.name == "label")
             or (isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "_VIDEO")]
    scope = {"re": re, "unquote": unquote, "urlsplit": urlsplit, "Any": object}
    exec(compile(ast.Module(parts, []), "jobs", "exec"), scope)  # ohne Home Assistant prüfbar
    return scope["label"]


@pytest.mark.parametrize("data, expected", [
    ({"url": "https://www.lecker.de/hack-reis-pfanne-75786.html"}, "Hack reis pfanne (lecker.de)"),
    ({"request": "https://www.chefkoch.de/rezepte/110/Chili-con-Carne.html ohne Paprika"}, "Chili con Carne (chefkoch.de)"),
    ({"request": "https://www.instagram.com/reel/abc/"}, "Instagram-Video"),
    ({"request": "https://youtu.be/abc"}, "YouTube-Video"),
    ({"request": "https://cookidoo.de/recipes/recipe/de-DE/r420891"}, "cookidoo.de"),
    ({"request": "Suppe mit Kürbis"}, "Suppe mit Kürbis"),
    ({"recipe": {"name": "Brot"}}, "Brot"),
])
def test_label(data, expected):
    assert _label()(data) == expected


def test_cookidoo_is_decided_by_the_used_link():
    """Nicht am Feld 'url' festmachen: Der Link kann auch in 'request' stehen."""
    text = (ROOT / "__init__.py").read_text(encoding="utf-8")
    assert "_is_cookidoo(call.data.get(ATTR_URL)" not in text
    assert text.count("_two_versions(hass, call, source, private)") == 2


def test_cookidoo_is_weighed_without_ai():
    text = (ROOT / "__init__.py").read_text(encoding="utf-8")
    body = text[text.index("async def _two_versions("):text.index("async def _pictures_or_none(")]
    private = body[body.index("if private:"):body.index("entities = _ai_entities")]
    assert "weigh_without_ai(recipe)" in private and "return recipe, None" in private and "ask" not in private
