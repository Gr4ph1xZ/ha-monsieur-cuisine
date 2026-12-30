"""Welches Küchengerät hilft bei welchem Schritt? Reine Texterkennung, ohne Home Assistant.

Neue Geräteart: Funktion schreiben, die aus den Schritttexten Temperatur und
Zeit liest, und in ``KINDS`` eintragen. Alles andere (Einstellungen, Karte,
Dienst) richtet sich danach.
"""
from __future__ import annotations

import re
from typing import Any

_DEGREES = re.compile(r"(\d{2,3})(?:\s*(?:-|–|bis)\s*\d{2,3})?\s*(?:°\s*C?|Grad)", re.I)
_TIME = re.compile(r"(\d+(?:[.,]\d+)?)(?:\s*(?:-|–|bis)\s*\d+(?:[.,]\d+)?)?\s*(Minuten?|Min\b|Stunden?|Std\b)", re.I)
_FRYER = re.compile(r"air.?fryer|frit(?:t)?euse", re.I)
_OVEN = re.compile(r"ofen|überback|gratinier", re.I)
_BAKING = re.compile(r"back|gar(?:en|t)\b|frittier|röst", re.I)

Found = dict[str, Any]


def _degrees(text: str) -> int | None:
    return int(m[1]) if (m := _DEGREES.search(text)) else None


def _minutes(text: str) -> int | None:
    if not (m := _TIME.search(text)):
        return None
    value = float(m[1].replace(",", ".")) * (60 if m[2].lower().startswith("st") else 1)
    return round(value) or None


def _nearest(texts: list[str], n: int, about: re.Pattern[str]) -> int | None:
    """Temperatur aus diesem Schritt, sonst aus dem letzten davor, der vom selben Gerät handelt ("vorheizen")."""
    return next((d for t in reversed(texts[:n + 1]) if (t is texts[n] or about.search(t)) and (d := _degrees(t))), None)


def _air_fryer(texts: list[str], n: int, device: Found) -> Found | None:
    """"Heißluft" allein meint den Backofen."""
    text = texts[n]
    before = any(_FRYER.search(t) for t in texts[:n])
    if not _FRYER.search(text) and not (before and _BAKING.search(text) and not re.search(r"ofen|pfanne|topf", text, re.I)):
        return None
    minutes, degrees = _minutes(text), _nearest(texts, n, _FRYER)
    return {"temperature": degrees, "minutes": minutes} if minutes and degrees else None


def _oven(texts: list[str], n: int, device: Found) -> Found | None:
    text = texts[n]
    before = any(_OVEN.search(t) for t in texts[:n])
    if _FRYER.search(text) or not (_OVEN.search(text) or (before and re.search(r"\bback(?:en|t)\b", text, re.I))):
        return None
    if re.search(r"aus dem (?:back)?ofen|ofen(?:tür)? (?:aus|öffnen)", text, re.I) and not _degrees(text):
        return None
    degrees = _nearest(texts, n, _OVEN)
    return {"temperature": degrees, "minutes": _minutes(text)} if degrees else None


def _bakes_now(text: str) -> bool:
    """Nur vorheizen, Bleche belegen und Teig gehen lassen ist noch kein Backen."""
    if not re.search(r"vorheiz", text, re.I):
        return True
    text = re.sub(r"back(?:ofen|blech|papier|form|rost|rahmen)\w*", "", text, flags=re.I)
    return any(_BAKING.search(s) and _minutes(s) for s in re.split(r"(?<!Min)(?<!ca)[.!;]\s+", text))


def _instead_of_oven(texts: list[str], n: int) -> Found | None:
    """Backofen → Heißluftfritteuse nach der 20/20-Regel: 20 °C weniger, 20 % kürzer. Umluft ist schon kühler angegeben."""
    text = texts[n]
    found = _oven(texts, n, {})
    if not found or not found["minutes"] or re.search(r"wasserbad|bräter|schwaden", text, re.I) or not _bakes_now(text):
        return None
    fan = re.search(r"umluft|heißluft", text, re.I) and not re.search(r"ober", text, re.I)
    degrees = round((found["temperature"] - (10 if fan else 20)) / 5) * 5
    return {"temperature": max(degrees, 60), "minutes": max(1, round(found["minutes"] * 0.8)),
            "oven": {"temperature": found["temperature"], "minutes": found["minutes"]}}


_BOILING = re.compile(
    r"(?:kochend|siedend|sprudelnd)\w*\s+(?:heiß\w*\s+)?(?:(?:gesalzen|leicht)\w*\s+)*(?:salz)?wasser"
    r"|wasser\b[^.]{0,45}?\b(?:aufkochen|(?:zum )?(?:kochen|sieden)(?: bringen)?|erhitzen|aufsetzen)"
    r"|in (?:reichlich |viel |gesalzenem |leicht )*(?:salz)?wasser[^.]{0,45}?\b(?:kochen|garen|blanchieren)"
    r"|(?:erhitze|koche)\w*[^.]{0,30}wasser"
    r"|heiße[rn]? (?:gemüse|hühner|rinder|fleisch|geflügel)?brühe", re.I)
_HOT = re.compile(r"heiß\w*\s+wasser|wasser\b[^.]{0,25}\bheiß", re.I)
_WARM = re.compile(r"(?:lau|hand)?warm\w*\s+wasser|wasser\b[^.]{0,20}\b(?:lau|hand)?warm", re.I)
_VOLUME = re.compile(r"(\d+(?:[.,]\d+)?)\s*(ml|l|liter)\b", re.I)


def _kettle(texts: list[str], n: int, device: Found) -> Found | None:
    """Wasser, das heiß gebraucht wird. Hefe verträgt nur lauwarmes, deshalb zählt jede Abstufung."""
    for sentence in re.split(r"(?<=[.!?;])\s+", texts[n]):
        if not re.search(r"wasser|brühe", sentence, re.I) or re.search(r"abgieß|abschütt|abtropf|wasserbad|kochwasser (?:auf|bei)|ausspül|abspül", sentence, re.I):
            continue
        degrees = _degrees(sentence)
        if degrees and not _OVEN.search(sentence):
            degrees = degrees if 30 <= degrees <= 100 else None
        elif _BOILING.search(sentence):
            degrees = 100
        elif _WARM.search(sentence):
            degrees = 40
        elif _HOT.search(sentence):
            degrees = 90
        else:
            degrees = None
        if degrees:
            volume = _VOLUME.search(sentence)
            return {"temperature": degrees, "minutes": None, "volume": f"{volume[1]} {volume[2]}" if volume else ""}
    return None


def _other(texts: list[str], n: int, device: Found) -> Found | None:
    """Jedes andere Gerät: erkannt an den Wörtern aus den Einstellungen."""
    words = [re.escape(w) for w in device.get("words") or []]
    if not words or not re.search("|".join(words), texts[n], re.I):
        return None
    found = {"temperature": _degrees(texts[n]), "minutes": _minutes(texts[n])}
    missing = (device.get("has_temperature") and not found["temperature"]) or (device.get("has_time") and not found["minutes"])
    return None if missing else found


KINDS = {"air_fryer": _air_fryer, "kettle": _kettle, "oven": _oven, "other": _other}


def suggest(steps: list[dict[str, Any]], devices: list[Found]) -> list[Found | None]:
    """Je Schritt höchstens ein Gerät mit fertigen Werten. Schritte der Küchenmaschine bleiben außen vor."""
    texts = [f"{s.get('title') or ''}. {s.get('text') or ''}" for s in steps]
    out: list[Found | None] = []
    fryer = next((d for d in devices if d["kind"] == "air_fryer"), None) if not any(d["kind"] == "oven" for d in devices) else None
    for n, step in enumerate(steps):
        hit = None
        for device in [] if step.get("setting") else devices:
            if (found := KINDS[device["kind"]](texts, n, device)) and (found["minutes"] or not (device.get("has_time") and device["kind"] == "air_fryer")):
                hit = {**{k: device[k] for k in ("id", "kind", "name", "start")}, "volume": "", **found}
                break
        if not hit and fryer and not step.get("setting") and (found := _instead_of_oven(texts, n)):
            hit = {**{k: fryer[k] for k in ("id", "kind", "name", "start")}, "volume": "", **found}
        out.append(hit)
    return out
