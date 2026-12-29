"""Zutaten auf die Einkaufsliste: Zusammenfassen statt doppelt eintragen."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components" / "monsieur_cuisine"))

from mcbridge.shopping import plan, split_ingredient  # noqa: E402


def ing(name, amount="", unit=""):
    return {"name": name, "amount": amount, "unit": unit}


def test_name_is_clean():
    assert split_ingredient("Ei(er), Größe M (Bio)") == ("Ei", "Größe M, Bio")
    assert split_ingredient("butter") == ("Butter", "")


def test_new_and_existing():
    items = [{"uid": "1", "summary": "Zwiebeln", "description": "2 für Suppe"}, {"uid": "2", "summary": "Milch"}]
    todo = plan(items, "Curry", [ing("Zwiebel(n)", "1"), ing("Milch", "0.5", "l"), ing("Butter", "30", "g"), ing("Wasser", "1", "l"), ing("Salz")])
    assert [(t.get("uid"), t["name"], t["note"]) for t in todo] == [
        ("1", "Zwiebel", "2 für Suppe; +1 für Curry"), ("2", "Milch", "0,5 l für Curry"),
        (None, "Butter", "30 g für Curry"), (None, "Salz", "für Curry")]


def test_same_entry_only_once():
    items = [{"uid": "1", "summary": "Butter", "description": "110 g für A; +30 g für B"}]
    assert plan(items, "B", [ing("Butter", "30", "g")]) == []
    # "10 g" steckt zwar in "110 g", ist aber eine andere Angabe
    assert plan(items, "A", [ing("Butter", "10", "g")])[0]["note"].endswith("; +10 g für A")


def test_same_ingredient_twice_in_recipe():
    todo = plan([], "Kuchen", [ing("Zucker", "100", "g"), ing("Zucker", "20", "g")])
    assert len(todo) == 1 and todo[0]["note"] == "100 g für Kuchen; +20 g für Kuchen"
