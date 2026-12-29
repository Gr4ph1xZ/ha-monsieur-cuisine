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


# Steht meist im Schrank
_PANTRY = re.compile(
    r"(?:salz|pfeffer|pfefferkörner|öl|essig|gewürze?|gewürzmischung|(?:getrocknete|italienische) kräuter|kräuter der provence|"
    r"paprikapulver|chiliflocken|chilipulver|cayenne|curry|currypulver|kreuzkümmel|kümmel|zimt|muskat|muskatnuss|oregano|majoran|"
    r"lorbeerblatt|lorbeerblätter|kurkuma|knoblauchpulver|zwiebelpulver|backpulver|natron|vanillezucker|speisestärke|brühpulver|"
    r"sojasauce|sojasoße|senf|süßstoff|zum bestäuben|zum (?:an)?braten)\b|\b(?:fett|mehl|öl) für", re.I)
_SMALL = {"el", "tl", "prise", "prisen", "msp."}


def is_pantry(ing: dict) -> bool:
    """Gewürze, Öl und Löffelmengen: vorhanden oder nicht extra zu kaufen."""
    name, _ = split_ingredient(str(ing.get("name") or ""))
    return (name.lower() in _SKIP or bool(_PANTRY.search(name)) or bool(_PANTRY.search(str(ing.get("name") or "")))
            or str(ing.get("unit") or "").lower() in _SMALL)


def suggestions(items: list[dict], ingredients: list[dict], skipped: dict[str, int]) -> list[dict]:
    """Zutaten mit Vorauswahl. ``skipped``: wie oft eine Zutat zuletzt hintereinander abgewählt wurde."""
    listed = {_key(i.get("summary") or "") for i in items}
    out = []
    for number, ing in enumerate(ingredients):
        name, _ = split_ingredient(str(ing.get("name") or ""))
        if name:
            out.append({**ing, "index": number, "on_list": _key(name) in listed,
                        "selected": not is_pantry(ing) and skipped.get(_key(name), 0) < 2})
    return out


def learn(ingredients: list[dict], chosen: set[int], skipped: dict[str, int]) -> dict[str, int]:
    """Zweimal nacheinander abgewählt: künftig nicht mehr vorauswählen. Einmal gewählt: wieder wie vorher."""
    new = dict(skipped)
    for number, ing in enumerate(ingredients):
        if is_pantry(ing):
            continue
        key = _key(split_ingredient(str(ing.get("name") or ""))[0])
        if number in chosen:
            new.pop(key, None)
        elif key:
            new[key] = min(new.get(key, 0) + 1, 9)
    return new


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
