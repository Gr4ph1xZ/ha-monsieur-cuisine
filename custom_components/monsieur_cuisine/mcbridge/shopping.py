"""Zutaten für eine Einkaufsliste: reiner Name als Artikel, Menge und Rezept als Notiz."""
from __future__ import annotations

import re

_SKIP = {"wasser", "leitungswasser", "eiswasser"}


def split_ingredient(name: str) -> tuple[str, str]:
    """ "Ei(er), Größe M (Bio)" → ("Ei", "Größe M, Bio")."""
    raw = re.sub(r"\((?:s|n|en|e|r|er)\)", "", name or "").strip()
    extra = re.findall(r"\((.*?)\)", raw)
    parts = [p.strip() for p in re.sub(r"\s*\(.*?\)", "", raw).split(",")]
    base = parts[0] or raw
    return base[:1].upper() + base[1:], ", ".join(x for x in parts[1:] + extra if x)


def _key(name: str) -> str:
    """Einzahl und Mehrzahl zusammenbringen (Zwiebel/Zwiebeln, Ei/Eier)."""
    low = name.lower().strip()
    return "ei" if low == "eier" else re.sub(r"(en|n|e|s)$", "", low)


def note(amount: str, unit: str, extra: str, title: str) -> str:
    amount = re.sub(r"^(\d+)\.(\d+)$", r"\1,\2", str(amount or ""))
    text = f"{amount} {unit or ''}".strip()
    if extra:
        text = f"{text} ({extra})".strip()
    return f"{text} für {title}".strip()


def plan(items: list[dict], title: str, ingredients: list[dict]) -> list[dict]:
    """Was ist zu tun? → [{"name", "note"}] für neue, zusätzlich "uid" für vorhandene Artikel.

    ``items`` sind die offenen Einträge der Liste (summary, uid, description).
    Dieselbe Angabe kommt nie doppelt auf die Liste.
    """
    todo: list[dict] = []
    known = {_key(i.get("summary") or ""): {"uid": i.get("uid"), "note": (i.get("description") or "").strip()}
             for i in reversed(items)}
    for ing in ingredients:
        name, extra = split_ingredient(str(ing.get("name") or ""))
        if not name or name.lower() in _SKIP:
            continue
        text = note(ing.get("amount"), ing.get("unit"), extra, title)
        entry = known.get(_key(name))
        if entry is None:
            entry = known[_key(name)] = {"name": name, "note": text}
            todo.append(entry)
            continue
        if text in [p.strip().lstrip("+") for p in entry["note"].split(";")]:
            continue
        entry["note"] = f"{entry['note']}; {'+' if ing.get('amount') else ''}{text}" if entry["note"] else text
        if entry not in todo:
            entry["name"] = name
            todo.append(entry)
    return todo
