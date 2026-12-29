"""Rezepte aus Artikeln ohne maschinenlesbare Rezeptdaten (JSON-LD).

Magazin-Beiträge (z. B. chefkoch.de/magazin/...) enthalten oft ein ganzes
Rezept, aber nur als Fließtext: Überschrift "Zutaten für 4 Portionen", eine
oder mehrere Listen, Überschrift "Zubereitung", Schritte. Dieser Aufbau wird
hier erkannt. Reine Video-Beiträge verlinken stattdessen auf ein normales
Rezept – dafür gibt es ``find_linked_recipe``.
"""
from __future__ import annotations

import re
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse

_BLOCKS = {"h1", "h2", "h3", "h4", "h5", "h6", "p", "li"}
_SKIP = {"script", "style", "svg", "nav", "header", "footer", "aside", "noscript", "template"}

_INGREDIENTS = re.compile(r"^(die\s+)?zutaten\b", re.I)
_STEPS = re.compile(r"^(die\s+)?(zubereitung|anleitung|so\s+(geht|wird|werden|macht|gelingt|gelingen)\b)", re.I)
_YIELD = re.compile(r"\bfür\s+(?:ca\.\s*|etwa\s+)?(\d+\s*[^:(]*)", re.I)
_LINK_HEADING = re.compile(r"\brezept\b", re.I)
_RECIPE_PATH = re.compile(r"^/rezepte/\d+")


class _Blocks(HTMLParser):
    """Zerlegt HTML in eine flache Folge aus Überschriften, Absätzen, Listenpunkten."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.blocks: list[tuple[str, str]] = []
        self.links: list[tuple[int, str]] = []  # (Zahl der Blöcke davor, href)
        self.meta: dict[str, str] = {}
        self._tag: str | None = None
        self._text: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta":
            key = a.get("property") or a.get("name")
            if key and a.get("content"):
                self.meta.setdefault(key, a["content"])
        elif tag in _SKIP:
            self._skip += 1
        elif self._skip:
            return
        elif tag == "a" and a.get("href"):
            self.links.append((len(self.blocks) + (self._tag is not None), a["href"]))
        elif tag == "br":
            self._text.append(" ")
        elif tag in _BLOCKS:
            # <li><p>…</p></li>: der Listenpunkt bleibt maßgeblich
            if self._tag == "li" and tag == "p":
                self._text.append(" ")
                return
            self._flush()
            self._tag = tag

    def handle_endtag(self, tag):
        if tag in _SKIP:
            self._skip = max(0, self._skip - 1)
        elif not self._skip and tag == self._tag:
            self._flush()

    def handle_data(self, data):
        if self._tag and not self._skip:
            self._text.append(data)

    def _flush(self) -> None:
        text = re.sub(r"\s+", " ", "".join(self._text)).strip()
        if self._tag and text:
            self.blocks.append((self._tag, text))
        self._tag, self._text = None, []


def _parse(html: str) -> _Blocks:
    p = _Blocks()
    p.feed(html)
    p.close()
    p._flush()
    return p


def _minutes(text: str) -> int:
    total = 0
    for num, unit in re.findall(r"(\d+)\s*(Std|Stunde|h\b|Min)", text, re.I):
        total += int(num) * (1 if unit.lower() == "min" else 60)
    return total


def _level(tag: str) -> int | None:
    return int(tag[1]) if tag[0] == "h" else None


def find_article_recipe(html: str) -> dict | None:
    """Liest ein Artikel-Rezept und gibt es im schema.org-Aufbau zurück."""
    p = _parse(html)
    b = p.blocks
    start = next((i for i, (t, x) in enumerate(b) if _level(t) and _INGREDIENTS.match(x)), None)
    if start is None:
        return None

    ingredients: list[str] = []
    count = 0
    how = None
    for i in range(start + 1, len(b)):
        tag, text = b[i]
        if _level(tag):
            if _STEPS.match(text):
                how = i
                break
            if _level(tag) < _level(b[start][0]):
                return None  # neuer Abschnitt ohne Zubereitung
            ingredients.append(text.rstrip(":") + ":")
        elif tag == "li":
            ingredients.append(text)
            count += 1
        elif text.endswith(":") and len(text) <= 60:
            ingredients.append(text)
    if how is None or count < 2:
        return None

    items: list[str] = []
    paragraphs: list[str] = []
    for tag, text in b[how + 1:]:
        if _level(tag) and _level(tag) <= _level(b[how][0]):
            break
        if tag == "li":
            items.append(text)
        elif tag == "p" and not items:
            paragraphs.append(text)
    steps = items or paragraphs
    if not steps:
        return None

    h1 = next((x for t, x in b if t == "h1"), "") or p.meta.get("og:title", "")
    before = next((x for t, x in reversed(b[:start]) if _level(t)), "")
    title = before if before and before != h1 else re.split(r":\s", h1)[0]

    data: dict = {
        "name": title or "Rezept",
        "description": p.meta.get("description") or p.meta.get("og:description") or "",
        "image": p.meta.get("og:image", ""),
        "recipeIngredient": ingredients,
        "recipeInstructions": steps,
    }
    if m := _YIELD.search(b[start][1]):
        data["recipeYield"] = m.group(1).strip()
    for tag, text in b[:how]:
        if tag not in ("li", "p") or len(text) > 60:
            continue
        for word, key in (("arbeitszeit", "prepTime"), ("vorbereitung", "prepTime"), ("gesamtzeit", "totalTime")):
            if text.lower().startswith(word) and _minutes(text):
                data.setdefault(key, f"PT{_minutes(text)}M")
    return data


def find_linked_recipe(html: str, base_url: str) -> str | None:
    """Rezept-Link eines Chefkoch-Magazinbeitrags ("Das Rezept aus dem Video").

    Folgt nur Links auf derselben Domain, die unter einer Überschrift mit
    "Rezept" stehen – allgemeine Empfehlungen am Seitenende zählen nicht.
    """
    base = urlparse(base_url)
    host = (base.hostname or "").lower()
    if host not in ("chefkoch.de", "www.chefkoch.de") or not base.path.startswith("/magazin/"):
        return None
    p = _parse(html)
    heads = [(i, x) for i, (t, x) in enumerate(p.blocks) if _level(t) and t != "h1"]
    for pos, (i, text) in enumerate(heads):
        if not _LINK_HEADING.search(text):
            continue
        # Bis zur nächsten h2 – Kartentitel darunter sind meist h3
        end = next((j for j, _ in heads[pos + 1:] if p.blocks[j][0] == "h2"), len(p.blocks))
        for at, href in p.links:
            if i <= at <= end:
                url = urljoin(base_url, href)
                u = urlparse(url)
                if u.scheme == "https" and (u.hostname or "").lower() in ("chefkoch.de", "www.chefkoch.de") \
                        and _RECIPE_PATH.match(u.path):
                    return f"https://www.chefkoch.de{u.path}"
    return None


_NO_RECIPE_HOSTS = ("instagram.com", "tiktok.com", "youtube.com", "youtu.be", "facebook.com", "pinterest.", "amazon.", "amzn.",
                    "linktr.ee", "patreon.com", "x.com", "twitter.com", "cookidoo.")


def recipe_links(text: str) -> list[str]:
    """Links aus einer Videobeschreibung, die laut ihrer Zeile zum Rezept führen (höchstens zwei).

    Die Beschreibung ist fremder Inhalt: nur https und nur öffentliche Namen,
    damit niemand Geräte im Heimnetz ansprechen lässt.
    """
    found: list[str] = []
    lines = text.splitlines()
    for number, line in enumerate(lines):
        # „Rezept:“ steht oft in der Zeile über dem Link
        context = line if not line.strip().startswith("http") or number == 0 else f"{lines[number - 1]} {line}"
        if not re.search(r"rezept|recipe", context, re.I):
            continue
        for raw in re.findall(r"https://[^\s<>\"']+", line):
            link = raw.rstrip(".,;:!)]")
            parts = urlparse(link)
            host = (parts.hostname or "").lower()
            if (len(parts.path) > 1 and re.fullmatch(r"(?:[a-z0-9-]+\.)+[a-z]{2,}", host)
                    and not host.endswith((".local", ".lan", ".home", ".internal", ".localdomain", ".box"))
                    and not any(h in host for h in _NO_RECIPE_HOSTS) and link not in found):
                found.append(link)
    return found[:2]


def same_dish(title: str, text: str) -> bool:
    """Passt der Rezepttitel zum Video? Ein längeres Wort muss darin vorkommen."""
    low = text.lower()
    return any(w in low for w in re.findall(r"[^\W\d_]{5,}", title.lower()) if w not in ("rezept", "recipe", "einfach", "bester", "beste"))
