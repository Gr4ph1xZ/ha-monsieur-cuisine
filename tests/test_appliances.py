"""Welches Küchengerät passt zu welchem Schritt?"""
import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "custom_components" / "monsieur_cuisine"))

from mcbridge.account import planner_meals  # noqa: E402
from mcbridge.appliances import KINDS, suggest  # noqa: E402

FRYER = {"id": "f", "kind": "air_fryer", "name": "Fritteuse", "start": True, "has_temperature": True, "has_time": True, "words": []}
KETTLE = {"id": "k", "kind": "kettle", "name": "Wasserkocher", "start": True, "has_temperature": True, "has_time": False, "words": []}
OVEN = {"id": "o", "kind": "oven", "name": "Backofen", "start": False, "has_temperature": True, "has_time": True, "words": []}
RICE = {"id": "r", "kind": "other", "name": "Reiskocher", "start": True, "has_temperature": False, "has_time": False, "words": ["Reiskocher", "Reis kochen"]}
ALL = [FRYER, KETTLE, OVEN, RICE]


def one(text, devices=ALL, setting=None):
    return suggest([{"title": "", "text": text, "setting": setting}], devices)[0]


@pytest.mark.parametrize(("text", "degrees"), [
    ("500 ml kochendes Wasser über den Couscous gießen.", 100), ("Wasser in einem Topf zum Kochen bringen.", 100),
    ("Das Wasser aufkochen und die Nudeln hineingeben.", 100), ("Nudeln in reichlich Salzwasser 10 Minuten kochen.", 100),
    ("Mit heißem Wasser übergießen.", 90), ("Hefe in 200 ml lauwarmem Wasser auflösen.", 40), ("Den Tee mit 80 °C heißem Wasser aufgießen.", 80),
    ("300 ml heiße Gemüsebrühe angießen.", 100), ("Wasser auf 70 Grad erhitzen.", 70)])
def test_kettle_temperature(text, degrees):
    hit = one(text)
    assert hit["kind"] == "kettle" and hit["temperature"] == degrees and hit["minutes"] is None


@pytest.mark.parametrize("text", ["Nudelwasser abgießen.", "Mit kaltem Wasser abspülen.", "100 ml Wasser zugeben und verrühren.", "Über dem Wasserbad schmelzen.",
                                  "Im Mixbehälter ausspülen.", "Tomaten waschen.", "Bei 180 °C backen."])
def test_no_kettle(text):
    assert suggest([{"title": "", "text": text}], [KETTLE]) == [None]


def test_volume_and_machine_steps():
    assert one("500 ml kochendes Wasser zugeben.")["volume"] == "500 ml"
    assert one("Wasser aufkochen.", setting={"weight": 500}) is None


def test_air_fryer_and_oven():
    steps = [{"title": "Vorheizen", "text": "Airfryer auf 180 °C vorheizen."}, {"title": "Teig", "text": "Teig kneten."},
             {"title": "Backen", "text": "Brötchen 12–15 Minuten backen."}, {"title": "Pommes", "text": "In der Heißluftfritteuse bei 200° etwa 18min garen."}]
    assert [h and (h["temperature"], h["minutes"]) for h in suggest(steps, ALL)] == [None, None, (180, 12), (200, 18)]
    steps = [{"title": "", "text": "Den Backofen auf 200 °C Umluft vorheizen."}, {"title": "", "text": "Auflauf 1 Stunde backen."}, {"title": "", "text": "Aus dem Ofen nehmen."}]
    assert [h and (h["kind"], h["temperature"], h["minutes"]) for h in suggest(steps, ALL)] == [("oven", 200, None), ("oven", 200, 60), None]


def test_future_appliance_needs_only_words():
    assert one("Den Reis im Reiskocher garen.")["id"] == "r" and one("Den Reis waschen.") is None
    assert suggest([{"title": "", "text": "Im Sous-vide-Stick bei 56 °C 2 Stunden garen."}], [{**RICE, "words": ["sous-vide"], "has_temperature": True, "has_time": True}])[0]["minutes"] == 120
    assert set(KINDS) == {"air_fryer", "kettle", "oven", "other"}


def test_planner_meals():
    raw = [{"id": 3, "plannedTime": "2027-01-20 00:00:00", "recipe": {"id": 9, "name": "Suppe &amp; Brot", "duration": 20, "thumbnail": {"landscape": "https://x/y.jpg"}}}, {"id": 4}]
    assert planner_meals(raw) == [{"id": "wp:3", "date": "2027-01-20", "title": "Suppe & Brot", "recipe_id": 9, "minutes": 20, "image": "https://x/y.jpg"}]


def _convert(text, devices=None, before=()):
    steps = [{"title": "", "text": t} for t in (*before, text)]
    return suggest(steps, devices or [{"id": "f", "kind": "air_fryer", "name": "Fritteuse", "start": True, "has_temperature": True, "has_time": True}])[-1]


def test_backofen_auf_fritteuse():
    hit = _convert("Die Kuchen im Backofen backen. Etwa 15 Minuten bei 200 °C (geschätzt).")
    assert (hit["temperature"], hit["minutes"], hit["oven"]) == (180, 12, {"temperature": 200, "minutes": 15})
    assert _convert("Im Ofen bei 180 °C Umluft 20 Minuten backen.")["temperature"] == 170
    assert _convert("Bei 200 °C Ober-/Unterhitze (Umluft 180 °C) 30 Min. im Ofen backen.")["temperature"] == 180
    assert _convert("Dann 25 Minuten backen.", before=["Backofen auf 220 °C vorheizen."])["temperature"] == 200


def test_nicht_umrechnen():
    assert _convert("Backofen 10 Minuten auf 200 °C vorheizen.") is None
    assert _convert("Backofen auf 200 °C vorheizen.") is None
    assert _convert("Im Wasserbad im Ofen bei 150 °C 40 Minuten garen.") is None
    oven = {"id": "o", "kind": "oven", "name": "Backofen", "start": False, "has_temperature": True, "has_time": True}
    fryer = {"id": "f", "kind": "air_fryer", "name": "Fritteuse", "start": True, "has_temperature": True, "has_time": True}
    assert _convert("Im Backofen 15 Minuten bei 200 °C backen.", [fryer, oven])["id"] == "o"
    assert "oven" not in _convert("In der Heißluftfritteuse 12 Minuten bei 180 °C backen.")
