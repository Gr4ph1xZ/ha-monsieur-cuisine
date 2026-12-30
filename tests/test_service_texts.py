"""Jeder Dienst und jedes Feld ist in allen Sprachen beschrieben."""
import json
import re
from pathlib import Path

import pytest

COMPONENT = Path(__file__).resolve().parents[1] / "custom_components" / "monsieur_cuisine"


@pytest.mark.parametrize("name", ["strings.json", "translations/de.json", "translations/en.json"])
def test_services_are_described(name):
    fields, service = {}, None
    for line in (COMPONENT / "services.yaml").read_text(encoding="utf-8").splitlines():
        if m := re.match(r"(\w+):$", line):
            service = fields.setdefault(m[1], set())
        elif m := re.match(r"    (\w+):$", line):
            service.add(m[1])
    texts = json.loads((COMPONENT / name).read_text(encoding="utf-8"))["services"]
    assert {k: set(v.get("fields", {})) for k, v in texts.items()} == fields


def test_card_is_shipped():
    text = (COMPONENT / "const.py").read_text(encoding="utf-8")
    assert (COMPONENT / "www" / re.search(r'CARD_FILE = "(.+)"', text)[1]).is_file()


@pytest.mark.parametrize("lang", ["de", "en"])
def test_card_texts_are_unique(lang):
    """Ein doppelter Schlüssel überschreibt den ersten still."""
    text = (COMPONENT / "www" / "monsieur-cuisine-recipes-card.js").read_text(encoding="utf-8")
    block = text.split(f"\n    {lang}: {{\n")[1].split("\n    },")[0]
    block = re.sub(r'`[^`]*`|"(?:[^"\\]|\\.)*"', "S", block)
    depth, keys = 0, []
    for m in re.finditer(r"([{(\[])|([})\]])|(\w+):", block):
        if m[3] and not depth:
            keys.append(m[3])
        depth += bool(m[1]) - bool(m[2])
    assert len(keys) > 100
    assert sorted(keys) == sorted(set(keys))
