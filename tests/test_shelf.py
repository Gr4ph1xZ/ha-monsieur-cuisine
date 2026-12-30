"""Haltbarkeit: Richtwerte, Eingabe mit Datum, gelernte Werte."""
import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "custom_components" / "monsieur_cuisine"))

from mcbridge.shelf import FROZEN, LONG, foods, key, parse, parse_guess, read_date, shelf_life

TODAY = date(2026, 12, 30)  # Mittwoch


@pytest.mark.parametrize("name, days", [
    ("Tomate", 7), ("3 Tomaten", 7), ("Rispentomaten", 7), ("500 g Hackfleisch", 1), ("Rinderhackfleisch", 1), ("Bio-Rinderhack", 1),
    ("Hähnchenbrustfilet", 2), ("Putenschnitzel", 2), ("Hähnchensalami", 14), ("Lachsfilet", 1), ("Räucherlachs", 5), ("Schweineschnitzel", 3),
    ("Milch", 7), ("Buttermilch", 14), ("Hafermilch", LONG), ("H-Milch", LONG), ("Kokosmilch", LONG), ("Milchreis", 14),
    ("Butter", 40), ("Butterkäse", 21), ("Frischkäse mit Kräutern", 21), ("Joghurt Erdbeere", 21), ("Schlagsahne", 14),
    ("Kartoffeln", 28), ("Kartoffelsalat", 3), ("Süßkartoffeln", 14), ("Kartoffelsuppe", 3), ("Tomatenmark", LONG), ("Tomatenketchup", 60),
    ("Knoblauch", 40), ("Lauch", 10), ("Frühlingszwiebeln", 6), ("Zwiebeln", 30), ("Schnittlauch", 5), ("10 Eier", 21), ("Ei", 21), ("Eis", LONG),
    ("Eisbergsalat", 4), ("Reis", LONG), ("Rote Bete", 14), ("Crème fraîche", 14), ("Äpfel", 28), ("Apfelsaft", 7), ("Wein", LONG), ("Weintrauben", 6),
    ("TK Erbsen", FROZEN), ("Hackfleisch eingefroren", FROZEN), ("Fischstäbchen", FROZEN), ("Gekochter Reis", 3), ("Reste von gestern", 3),
    ("Nudeln mit Tomatensauce", None), ("Milch offen", 4), ("Angebrochener Quark", 4), ("Thunfisch", LONG), ("Gekochter Schinken", 5),
    ("Bananen", 5), ("Kirschen", 3), ("Brötchen", 2), ("Grünkohl", 5), ("Klopapier", None), ("Kimchi", None), ("Gouda jung", 21),
    ("chicken breast", 2), ("tomatoes", 7), ("carrots", 21),
])
def test_guide_values(name, days):
    assert shelf_life(name) == days


@pytest.mark.parametrize("text, name, due", [
    ("Milch bis 5.1.", "Milch", "2027-01-05"), ("Milch 05.01.2027", "Milch", "2027-01-05"), ("Quark MHD 12.01.27", "Quark", "2027-01-12"),
    ("Joghurt haltbar bis 3. Januar", "Joghurt", "2027-01-03"), ("Hack bis morgen", "Hack", "2026-12-31"), ("Hack bis Freitag", "Hack", "2027-01-01"),
    ("Suppe noch 2 Tage", "Suppe", "2027-01-01"), ("Käse 2 Wochen", "Käse", "2027-01-13"), ("Wurst (bis 28.12.)", "Wurst", "2026-12-28"),
    ("Skyr 2027-01-09", "Skyr", "2027-01-09"),
])
def test_own_date_wins(text, name, due):
    [item] = parse(text, TODAY)
    assert (item["name"], item["due"], item["estimated"]) == (name, due, False)


def test_several_at_once():
    items = parse("3 tomaten, 1,5 l Milch und Reis\nKimchi", TODAY)
    assert [(i["name"], i["due"], i["estimated"], i["known"]) for i in items] == [
        ("3 tomaten", "2027-01-06", True, True), ("1,5 l Milch", "2027-01-06", True, True), ("Reis", None, False, True), ("Kimchi", None, False, False)]
    assert parse(" , 3, ", TODAY) == []


def test_learned_values_win():
    learned = {key("Tomaten"): 10, key("Kimchi"): 30}
    assert shelf_life("2 kg Tomate", learned) == 10
    assert shelf_life("Kimchi", learned) == 30
    assert shelf_life("Rispentomaten", learned) == 7


def test_ai_answer_is_checked():
    names = ["Kimchi", "Seife", "X"]
    assert parse_guess('```json\n{"items":[{"name":"Kimchi","days":30},{"name":"Seife","days":null},{"name":"Fremd","days":3},{"name":"X","days":9999}]}```', names) == {"Kimchi": 30}
    assert parse_guess("keine Ahnung", names) == {} and parse_guess({"items": "x"}, names) == {} and parse_guess(None, names) == {}


def test_own_defaults_beat_everything():
    fixed = {key("Milch"): 10, key("Hackfleisch"): 3, key("Reis"): 365}
    learned = {key("Tomaten"): 9, key("Biomilch"): 4}
    assert [shelf_life(n, learned, fixed) for n in ("Milch", "Biomilch", "Buttermilch", "Rinderhackfleisch", "Basmatireis", "Tomaten", "Hähnchen")] == [10, 10, 14, 3, 365, 9, 2]
    assert shelf_life("Milch eingefroren", learned, fixed) == FROZEN
    assert shelf_life("TK Erbsen", special={"frozen": 200}) == 200 and shelf_life("Quark offen", special={"opened": 2}) == 2


def test_list_of_foods():
    german, english = foods("de-DE"), foods("en")
    assert len(german) > 300 and len({f["key"] for f in german}) == len(german)
    assert next(f for f in german if f["name"] == "Tomate") == {"key": key("Tomate"), "name": "Tomate", "days": 7, "quick": False}
    assert "Milk" in {f["name"] for f in english} and "Milk" not in {f["name"] for f in german}
    assert all(shelf_life(f["name"]) is not None for f in german + english)


@pytest.mark.parametrize("text, expected", [
    ("MHD 05.01.27", date(2027, 1, 5)), ("mindestens haltbar bis: 05.01.2027 L4711", date(2027, 1, 5)), ("05 01 27", date(2027, 1, 5)), ("01/2027", date(2027, 1, 31)),
    ("12.2027", date(2027, 12, 31)), ("2027-02-03", date(2027, 2, 3)), ("5.1.", date(2027, 1, 5)), ("28.12.26", date(2026, 12, 28)),
    ("31.02.2027", None), ("L 99 88 77", None), ("", None), (None, None), ("05.01.2099", None),
])
def test_printed_dates(text, expected):
    assert read_date(text, TODAY) == expected
