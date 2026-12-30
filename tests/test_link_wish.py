"""Wünsche neben einem Rezeptlink."""
import pytest

from mcbridge.models import Ingredient, IngredientGroup, Recipe, Step
from mcbridge.wish import excluded, find_wish, is_swap, left_over, related, split_link

URL = "https://www.chefkoch.de/rezepte/1/Chili.html"


def wish(text, title=""):
    before, url, after = split_link(text)
    assert url == URL
    return find_wish(before, after, title)


@pytest.mark.parametrize("text, expected", [
    (f"{URL} aber ohne Paprika", "aber ohne Paprika"),
    (f"{URL}, mit Tofu statt Hackfleisch", "mit Tofu statt Hackfleisch"),
    (f"{URL}\nPaprika weg", "Paprika weg"),
    (f"ohne Paprika {URL}", "ohne Paprika"),
    (f"{URL} für 6 Personen", "für 6 Personen"),
    (URL, ""),
    (f"Schau mal {URL}", ""),
    (f"Chili con Carne {URL}", ""),
    (f"{URL} #lecker #ohnezucker", ""),
    (f"{URL} via Chefkoch", ""),
])
def test_find_wish(text, expected):
    assert wish(text) == expected


def test_title_is_no_wish():
    assert wish(f"Kuchen ohne Mehl {URL}", "Kuchen ohne Mehl") == ""


@pytest.mark.parametrize("text, expected", [
    ("aber ohne Paprika", ["Paprika"]),
    ("ohne Paprika und Zwiebeln, bitte scharf", ["Paprika", "Zwiebeln", "bitte scharf"][:2]),
    ("mit Tofu statt Hackfleisch", ["Hackfleisch"]),
    ("statt Sahne Kokosmilch", ["Sahne"]),
    ("ersetze die Butter durch Öl", ["Butter"]),
    ("vegane Butter statt Butter", []),
    ("without peppers", ["peppers"]),
    ("für 6 Personen", []),
    ("nicht zu scharf", []),
])
def test_excluded(text, expected):
    assert excluded(text) == expected


def test_left_over_and_related():
    r = Recipe(title="Chili", groups=[IngredientGroup("Zutaten", [Ingredient("Paprikapulver", "1", "TL"), Ingredient("Zwiebel", "1")])],
               steps=[Step("Anbraten", "Zwiebel anbraten")])
    assert left_over(r, ["Paprika"]) == []
    assert related(r, ["Paprika"]) == ["Paprikapulver"]
    r.steps.append(Step("Zugeben", "Rote Paprika zugeben"))
    assert left_over(r, ["Paprika"]) == ["Paprika"]


def test_swap_with_amounts_keeps_the_link():
    assert is_swap("mit 200 g Tofu, 2 EL Öl und 1 TL Salz statt Hack")
    assert not is_swap("200 g Nudeln, 2 EL Öl, 1 TL Salz. Alles kochen.")
