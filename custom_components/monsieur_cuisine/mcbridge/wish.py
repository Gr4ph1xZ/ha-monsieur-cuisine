"""Änderungswunsch neben einem Rezeptlink: "https://… ohne Paprika", "mit Tofu statt Hackfleisch"."""
from __future__ import annotations

import re

from .catalog import is_in
from .models import Recipe

MAX_LENGTH = 400
_CLEAR = re.compile(
    r"\b(?:ohne|kein\w*|statt|anstatt|anstelle|ersetz\w*|austausch\w*|weglassen|weniger|mehr|vegan\w*|vegetarisch\w*|\w+frei\w*|personen|portionen|leute|"
    r"halb\w*|doppelt\w*|scharf|schärfer|mild\w*|nur|extra|zusätzlich|low.?carb|kalorien\w*|without|instead|replace|less|more|people|servings|double|half|spicy)\b", re.I)
_SHARED = re.compile(r"^(?:via\b|geteilt\b|gesendet\b|shared\b|sent\b|schau|guck|check\b|look\b|mehr rezepte|more recipes|@)", re.I)
_SOFT = re.compile(r"^(?:aber|bitte|und|mit|für|with|for|please|but|and)\b", re.I)
_END = r"(?=$|[.;:!?\n]|\b(?:aber|sondern|dafür|stattdessen|statt|anstatt|mit|für|bitte|but|with|for|instead)\b)"
_OUT = (re.compile(rf"\b(?:ohne|keine?[nrs]?|without|no)\s+(.+?){_END}", re.I),
        re.compile(rf"\b(?:anstatt|statt|anstelle(?:\s+von)?|instead of)\s+(.+?){_END}", re.I),
        re.compile(r"\b(?:ersetze?|tausche?)\s+(.+?)\s+(?:durch|gegen|mit)\b", re.I),
        re.compile(r"([^\W\d_][\w-]+)\s+durch\s+[\w-]+", re.I),
        re.compile(rf"\breplace\s+(.+?)\s+(?:with|by)\b", re.I))


def split_link(text: str) -> tuple[str, str, str]:
    """Text vor dem ersten Link, der Link selbst und der Text danach."""
    m = re.search(r"https?://\S+", text)
    return (text[:m.start()], m[0].rstrip(".,;:)]\"'"), text[m.end():]) if m else (text, "", "")


def find_wish(before: str, after: str = "", title: str = "") -> str:
    """Wunsch neben dem Link. Apps stellen beim Teilen Titel und Begleittext vor den Link, deshalb
    zählt Text davor nur mit deutlichen Wörtern wie "ohne" oder "statt", Text dahinter fast immer."""
    return " ".join(x for x in (_wish_in(before, title, False), _wish_in(after, title, True)) if x)


def _wish_in(text: str, title: str, typed: bool) -> str:
    text = re.sub(r"#\w+|https?://\S+", " ", text)
    if title:
        text = re.sub(re.escape(title), " ", text, flags=re.I)
    text = re.sub(r"\s+", " ", text).strip(" ,;:-–|\"„“")
    if len(text) < 4 or len(text) > MAX_LENGTH:
        return ""
    if _SHARED.search(text):
        return ""
    return text if typed or _CLEAR.search(text) or _SOFT.search(text) else ""


def is_swap(text: str) -> bool:
    """"200 g Tofu, 2 EL Öl und 1 TL Salz statt Hack": ein Wunsch mit Mengen, kein ganzes Rezept."""
    return len(text) <= 200 and bool(re.search(r"\b(?:statt|anstatt|anstelle|ohne|ersetz\w*|instead|without|replace)\b", text, re.I))


def excluded(wish: str) -> list[str]:
    """Zutaten, die nach dem Wunsch nicht mehr vorkommen dürfen."""
    out: list[str] = []
    for pattern in _OUT:
        for m in pattern.finditer(wish):
            found = m[1]
            # "statt Sahne Kokosmilch": Nur das erste Wort fällt weg, das zweite ist der Ersatz
            if re.match(r"(?:an)?statt\b|instead of\b", m[0], re.I) and not re.search(r"\w", re.sub(r"\b(?:aber|bitte)\b", "", wish[:m.start()])):
                found = (re.match(r"(?:[a-zäöüß]+\s+)*?[A-ZÄÖÜ][\w-]*", found) or re.match(r"[\w-]+", found) or m)[0]
            for part in re.split(r",|\bund\b|\boder\b|\band\b|\bor\b|/", found):
                part = re.sub(r"\b(?:den|die|das|der|dem|the|jegliche\w*|irgendwelche\w*)\b", " ", part, flags=re.I).strip(" .")
                if part and not re.search(r"\b(?:viel|zu|so|weiteres)\b", part, re.I) and part.lower() not in map(str.lower, out):
                    out.append(part)
    # "vegane Butter statt Butter": Butter bleibt dann im Text stehen
    rest = wish
    for part in out:
        rest = re.sub(re.escape(part), " ", rest, count=1)
    return [p for p in out if not is_in(p, rest)]


def left_over(recipe: Recipe, words: list[str]) -> list[str]:
    """Welche ausgeschlossenen Zutaten stehen trotzdem noch im Rezept?"""
    texts = [i.name for g in recipe.groups for i in g.ingredients] + [f"{s.title} {s.description}" for s in recipe.steps]
    return [w for w in words if any(is_in(w, t) and not re.search(rf"\bohne\s+{re.escape(w)}", t, re.I) for t in texts)]


def related(recipe: Recipe, words: list[str]) -> list[str]:
    """Verwandtes wie "Paprikapulver" bei "ohne Paprika": lieber einmal zu viel darauf hinweisen."""
    found = [i.name for g in recipe.groups for i in g.ingredients for w in words if len(w) > 3 and w.lower() in i.name.lower() and not is_in(w, i.name)]
    return list(dict.fromkeys(found))
