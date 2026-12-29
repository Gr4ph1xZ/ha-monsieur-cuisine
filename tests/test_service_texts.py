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
