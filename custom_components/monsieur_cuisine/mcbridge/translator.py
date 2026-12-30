"""Schritt-Übersetzer: macht aus Rezepttext Maschinenschritte.

Küchenmaschinen-Rezepte schreiben Einstellungen fast immer gleich:
    "30 Sek./Stufe 5", "10 Min./100 °C/Stufe 1", "5 Min./Varoma/Linkslauf/Stufe 1"
Der Übersetzer erkennt solche Ketten, zerlegt Schritte in Text- und
Maschinenschritte und baut Zutatenzeilen in das Monsieur-Cuisine-Format um.

Ergebnis ist immer ein Vorschlag: unsichere Stellen landen in recipe.warnings.
"""
from __future__ import annotations

import re

from .models import (
    MAX_DESCRIPTION,
    MAX_SPEED,
    MAX_TEMPERATURE,
    MAX_TITLE,
    Ingredient,
    MachineSetting,
    Step,
)

# --- Einstellungs-Ketten ---------------------------------------------------

_TIME = r"\d+(?:[.,]\d+)?\s*(?:Min(?:uten?)?\.?|Sek(?:unden?)?\.?|Std\.?)(?:\s*\d+\s*Sek(?:unden?)?\.?)?"
_TEMP = r"\d{2,3}\s*°\s*C?|Varoma"
_DIR = r"Linkslauf|↺|Rechtslauf"
_SPEED = r"(?:Sanft)?[Rr]ührstufe|Stufe\s*\d{1,2}(?:[.,]5)?(?:\s*[-–]\s*\d{1,2}(?:[.,]5)?)?(?:\s+schrittweise\s+ansteigend)?|Turbo|Knetstufe|Knetprogramm|Teigstufe"
_TOKEN = rf"(?:{_TIME}|{_TEMP}|{_DIR}|{_SPEED})"
# Kette: mindestens ein Stufen-Token, verbunden mit "/"
_CHAIN = re.compile(rf"{_TOKEN}(?:\s*/\s*{_TOKEN})*", re.IGNORECASE)

_SCALE = re.compile(r"(\d+)\s*g\b[^.]*?\b(einwiegen|abwiegen|einwägen|abwägen)", re.IGNORECASE)


def parse_setting(chain: str, warnings: list[str] | None = None) -> MachineSetting | None:
    """Wandelt eine Kette wie "10 Min./100 °C/Stufe 1" in eine Einstellung um."""
    warnings = warnings if warnings is not None else []
    tokens = [t.strip() for t in chain.split("/") if t.strip()]
    s = MachineSetting()
    has_speed = False
    for t in tokens:
        low = t.lower()
        if re.fullmatch(_TIME, t, re.IGNORECASE):
            s.time_s += _seconds(t)
        elif low == "varoma":
            s.temperature = 120
            warnings.append(f"„{chain}“: Varoma als 120 °C übernommen – für Dampfgaren besser das Programm „Dampfgaren“ wählen.")
        elif re.fullmatch(_TEMP, t, re.IGNORECASE):
            temp = int(re.match(r"\d+", t).group())
            if temp > MAX_TEMPERATURE:
                warnings.append(f"„{chain}“: {temp} °C über Gerätemaximum, auf {MAX_TEMPERATURE} °C begrenzt.")
                temp = MAX_TEMPERATURE
            s.temperature = temp
        elif low in ("linkslauf", "↺"):
            s.clockwise = False
        elif low == "rechtslauf":
            s.clockwise = True
        elif low == "turbo":
            s.speed = MAX_SPEED
            has_speed = True
            warnings.append(f"„{chain}“: Turbo als kurzer Stoß auf Stufe {MAX_SPEED} angenähert – Dauer und Ergebnis vor dem Kochen prüfen.")
        elif low in ("knetstufe", "knetprogramm", "teigstufe"):
            s.speed = 3
            has_speed = True
            warnings.append(f"„{chain}“: Knetprogramm gibt es in diesem Format noch nicht – als Stufe 3 angenähert. Besser das eingebaute Knetprogramm am Gerät selbst wählen, wenn verfügbar.")
        elif "rührstufe" in low:
            s.speed = 1
            has_speed = True
            warnings.append(f"„{chain}“: Rührstufe als Stufe 1 übernommen.")
        elif low.startswith("stufe"):
            raw = re.search(r"\d{1,2}(?:[.,]5)?", t).group().replace(",", ".")
            val = float(raw)
            if re.search(r"\d\s*[-–]\s*\d", t):
                warnings.append(f"„{chain}“: nur die Anfangsstufe {raw} übernommen – am Gerät von Hand schrittweise erhöhen.")
            if val != int(val):
                warnings.append(f"„{chain}“: Stufe {raw} auf {int(val) + 1} aufgerundet.")
                val = int(val) + 1
            s.speed = min(int(val), MAX_SPEED)
            has_speed = True
    if not has_speed:
        return None
    return s


def _seconds(t: str) -> int:
    total = 0
    for num, unit in re.findall(r"(\d+(?:[.,]\d+)?)\s*(Min|Sek|Std)", t, re.IGNORECASE):
        n = float(num.replace(",", "."))
        total += int(n * {"min": 60, "sek": 1, "std": 3600}[unit.lower()])
    return total


# --- Sätze und Titel -------------------------------------------------------

_ABBR = ["Sek.", "Min.", "Std.", "ca.", "z. B.", "evtl.", "ggf.", "bzw.", "Msp.", "Pck.", "Stk.", "EL.", "TL."]


def _sentences(text: str) -> list[str]:
    protected = text
    for i, a in enumerate(_ABBR):
        protected = protected.replace(a, f"§{i}§")
    parts = re.split(r"(?<=[.!?])\s+", protected.strip())
    out = []
    for p in parts:
        for i, a in enumerate(_ABBR):
            p = p.replace(f"§{i}§", a)
        if p.strip():
            out.append(p.strip())
    return out


def _clean(text: str) -> str:
    text = re.sub(r"\s{2,}", " ", text)
    text = re.sub(r"\s+([.,;:])", r"\1", text)
    text = re.sub(r"\(\s*\)", "", text)
    return text.strip(" ,;")


_TITLE_MAX_SOFT = MAX_TITLE


def _cap(t: str) -> str:
    return t[:1].upper() + t[1:]


def _shorten(t: str, limit: int = _TITLE_MAX_SOFT) -> str:
    if len(t) <= limit:
        return t
    # lieber ein ganzer Satzteil als ein abgeschnittener Satz
    parts = [m.start() for m in re.finditer(r",|;|\s(?:und|oder|bis|dann|sowie)\s", t) if 15 <= m.start() <= limit]
    if parts:
        return t[:parts[-1]].rstrip(" ,;")
    return t[: limit - 1].rsplit(" ", 1)[0].rstrip(",;") + "…"


def make_title(text: str) -> str:
    """Kurzer Titel: erster Satz, bis zum ersten Komma, höchstens 80 Zeichen."""
    first = _sentences(_clean(text))[0] if text.strip() else ""
    first = re.sub(r"^[A-ZÄÖÜa-zäöü]+:\s*", "", first).rstrip(".!")  # "Boden: …" → "…"
    head = re.split(r"[,;:–]", first, maxsplit=1)[0].strip()
    # "Mit Salz, Pfeffer …" → der Satzanfang allein sagt nichts
    stub = re.match(r"(?:mit|in|auf|aus|bei|für|nach|zum|zur|den|die|das|dann|nun|danach)\s+\S+$", head, re.I)
    return _cap(_shorten(head if len(head) >= 6 and not stub else first))[:MAX_TITLE]


def machine_title(text: str) -> str:
    """Titel für Maschinenschritte: die Tätigkeit am Satzende.

    "… Messbecher einsetzen und verkneten." → "Verkneten"
    "… geben und fein pulverisieren – so löst …" → "Fein pulverisieren"
    """
    core = re.split(r"\s[–-]\s|;", _clean(text).rstrip(".!"), maxsplit=1)[0]
    parts = [p.strip() for p in re.split(r"\bund\b|,", core)]
    # "…, mahlen und mit dem Spatel nach unten schieben" → "Mahlen"
    while len(parts) > 1 and re.search(r"\bspatel\b|\b(?:nach unten|hinunter|herunter|runter)\s?schieben|^(?:umfüllen|beiseite\w*|servieren)", parts[-1], re.I):
        parts.pop()
    tail = parts[-1]
    if re.fullmatch(r"[a-zäöüß]+", tail) and (what := re.match(r"((?:\w+ )?[A-ZÄÖÜ]\w+) in den Mix(?:topf|behälter) geben$", parts[0])):
        tail = f"{what[1]} {tail}"
    if 3 <= len(tail) <= 40:
        return _cap(tail)
    return make_title(text) if text.strip() else "Mixen"


# Sätze, die nur ergänzen und beim vorherigen Maschinenschritt bleiben sollen
_HINT = re.compile(r"^(Nicht|Achtung|Tipp|Hinweis|Dabei|Sonst|So\b|Wichtig)", re.IGNORECASE)


def _chunks(text: str, limit: int = MAX_DESCRIPTION) -> list[str]:
    """Teilt zu lange Beschreibungen an Satzgrenzen."""
    if len(text) <= limit:
        return [text]
    out, cur = [], ""
    pieces: list[str] = []
    for s in _sentences(text):
        while len(s) > limit:  # überlanger Satz: am letzten Komma oder Leerzeichen teilen
            cut = max(s.rfind(", ", 40, limit) + 1, 0) or s.rfind(" ", 1, limit)
            cut = cut if cut > 0 else limit
            pieces.append(s[:cut].strip())
            s = s[cut:].strip()
        pieces.append(s)
    for s in pieces:
        if cur and len(cur) + 1 + len(s) > limit:
            out.append(cur)
            cur = s
        else:
            cur = f"{cur} {s}".strip()
    if cur:
        out.append(cur)
    return out


# --- Schritte --------------------------------------------------------------

def _replace_symbols(text: str) -> str:
    """Ersetzt Cookidoos Symbol-Zeichen (privater Unicode-Bereich) durch Text.

    In Ketten wie "2 Min./100°C/<Symbol>/Stufe 2" steht vor einer weiteren
    Angabe das Linkslauf-Symbol. Bliebe es stehen, risse die Kette dort ab und
    Zeit und Temperatur gingen verloren. U+E002 ist die Sanftrührstufe, U+E001
    die Teigstufe ("Teig <Symbol>/2 Min. kneten"). Unbekannte fallen weg.
    """
    text = re.sub(r"/\s*[\ue000-\uf8ff]\s*(?=/)", "/Linkslauf", text)
    text = text.replace("\ue002", "Rührstufe").replace("\ue001", "Teigstufe")
    return re.sub(r"[\ue000-\uf8ff]\s*/?", "", text)


def translate_step(text: str, warnings: list[str]) -> list[Step]:
    """Zerlegt einen Rezeptschritt in Text- und Maschinenschritte."""
    text = _replace_symbols(text)
    steps: list[Step] = []
    pending: list[str] = []

    def flush() -> None:
        if not pending:
            return
        body = " ".join(pending)
        for chunk in _chunks(body):
            title = make_title(chunk)
            if steps and steps[-1].title == title:
                title += " (Forts.)"
            steps.append(Step(title=title[:MAX_TITLE], description=chunk))
        pending.clear()

    for sentence in _sentences(text):
        chains = [m for m in _CHAIN.finditer(sentence) if re.search(_SPEED, m.group(), re.IGNORECASE)]
        settings = []
        for m in chains:
            st = parse_setting(m.group(), warnings)
            if st:
                settings.append((m, st))
        if not settings:
            last = steps[-1] if steps and not pending else None
            if last and last.setting and _HINT.match(sentence) \
                    and len(last.description) + 1 + len(sentence) <= MAX_DESCRIPTION:
                # Hinweis gehört zum vorherigen Maschinenschritt
                last.description = f"{last.description} {sentence}".strip()
                continue
            scale = _SCALE.search(sentence)
            if scale:
                flush()
                desc = _clean(sentence)
                *before, desc = _chunks(desc)
                steps += [Step(title=make_title(c), description=c) for c in before]
                steps.append(Step(title=make_title(desc), description=desc,
                                  setting=MachineSetting(mode="scale", weight=int(scale.group(1)))))
            else:
                pending.append(sentence)
            continue
        flush()
        rest = sentence
        for m, _ in settings:
            rest = rest.replace(m.group(), "")
        *before, desc = _chunks(_clean(rest))
        steps += [Step(title=make_title(c), description=c) for c in before]
        for _, st in settings:
            steps.append(Step(title=machine_title(desc), description=desc, setting=st))
    flush()
    return steps


# --- Zutaten ---------------------------------------------------------------

# Einheiten, die der Website-Editor anbietet
_UNIT_MAP = {
    "g": "g", "gramm": "g",
    "el": "El", "esslöffel": "El",
    "tl": "Tl", "teelöffel": "Tl",
    "prise": "Prise", "prisen": "Prisen",
    "msp": "Msp.", "msp.": "Msp.", "messerspitze": "Msp.",
    "stück": "Stück", "stk": "Stück", "stk.": "Stück", "st.": "Stück",
}

# Zähleinheiten ohne eigenes Editor-Feld: als "Stück" übernehmen statt die
# Menge komplett in Klammern an den Namen zu hängen – die Packungsart bleibt
# im Namen erhalten, aber Menge/Einheit sind im Editor wieder echte Felder.
_COUNT_UNITS = {
    "päckchen": "Päckchen", "pck": "Päckchen", "pck.": "Päckchen",
    "dose": "Dose", "dosen": "Dosen",
    "bund": "Bund",
    "becher": "Becher",
    "glas": "Glas",
    "zehe": "Zehe", "zehen": "Zehen",
    "scheibe": "Scheibe", "scheiben": "Scheiben",
    "tasse": "Tasse", "tassen": "Tassen",
    "messlöffel": "Messlöffel",
}

_AMOUNT = r"\d+(?:[.,]\d+)?(?:\s*-\s*\d+(?:[.,]\d+)?)?|\d+/\d+|½|¼|¾"
_LINE = re.compile(rf"^\s*(?P<amount>{_AMOUNT})?\s*(?P<unit>[A-Za-zÄÖÜäöüß.]+)?\s+(?P<name>.+?)\s*$")
_FRACTIONS = {"½": 0.5, "¼": 0.25, "¾": 0.75, "⅓": 1 / 3, "⅔": 2 / 3, "⅛": 0.125}
_MIXED = re.compile(r"^(\d+)?\s*([½¼¾⅓⅔⅛])")
_MIXED_SLASH = re.compile(r"^(\d+)\s+(\d)/(\d)\b")
_HEAPED = re.compile(rf"^(?P<amount>{_AMOUNT})\s*(?P<how>geh|gestr)(?:\.|äuft\w*|ichen\w*)\s*(?P<rest>\S+\s+.+)$", re.IGNORECASE)


def _normalize_amount(line: str) -> str:
    """Vereinheitlicht "1½ TL", "1 1/2 TL", "ca. 200 g", "2–3 Zehen"."""
    line = re.sub(r"^(?:ca\.|circa|etwa|ungefähr)\s*(?=[\d½¼¾⅓⅔⅛])", "", line.strip(), flags=re.IGNORECASE)
    line = re.sub(r"^(\d+(?:[.,]\d+)?)\s*[–—]\s*(?=\d)", r"\1-", line)
    if m := _MIXED.match(line):
        value = int(m.group(1) or 0) + _FRACTIONS[m.group(2)]
        line = f"{value:.2f}".rstrip("0").rstrip(".").replace(".", ",") + line[m.end():]
    elif (m := _MIXED_SLASH.match(line)) and m.group(3) != "0":
        value = int(m.group(1)) + int(m.group(2)) / int(m.group(3))
        line = f"{value:.2f}".rstrip("0").rstrip(".").replace(".", ",") + line[m.end():]
    return line


def map_ingredient(name: str, amount: float | str | None, unit: str | None) -> Ingredient:
    """Bringt Menge/Einheit in die Form des Monsieur-Cuisine-Editors.

    Unbekannte Einheiten (ml, Päckchen, Dose …) wandern in Klammern an den Namen.
    """
    amt = _fmt_amount(amount)
    u = (unit or "").strip()
    key = u.lower().rstrip(".") if u.lower() not in _UNIT_MAP else u.lower()
    if not u:
        return Ingredient(name=name.strip(), amount=amt, unit="")
    if key == "kg" and amt:
        return Ingredient(name=name.strip(), amount=_fmt_amount(_to_float(amt) * 1000), unit="g")
    if key in ("ml", "milliliter") and amt:
        # Die Waage misst in Gramm; 1 ml ≈ 1 g für Wasser, Milch & ähnliche
        # Flüssigkeiten -- die übliche Umrechnung bei Küchenmaschinen-Rezepten.
        return Ingredient(name=name.strip(), amount=amt, unit="g")
    if key in ("l", "liter") and amt:
        return Ingredient(name=name.strip(), amount=_fmt_amount(_to_float(amt) * 1000), unit="g")
    if key in _UNIT_MAP:
        return Ingredient(name=name.strip(), amount=amt, unit=_UNIT_MAP[key])
    if key in _COUNT_UNITS:
        return Ingredient(name=f"{name.strip()} ({_COUNT_UNITS[key]})", amount=amt, unit="Stück")
    return Ingredient(name=f"{name.strip()} ({u})", amount=amt, unit="")


def parse_ingredient_line(line: str) -> Ingredient:
    """ "100 g Mandeln, gemahlen" → Ingredient(name, amount, unit)."""
    line = _normalize_amount(line)
    if m := _HEAPED.match(line):
        how = "gehäuft" if m.group("how").lower() == "geh" else "gestrichen"
        line = f"{m.group('amount')} {m.group('rest')} ({how})"
    m = _LINE.match(line)
    if not m or not m.group("amount"):
        return Ingredient(name=line)
    amount, unit, name = m.group("amount"), m.group("unit"), m.group("name")
    if unit and unit.lower().rstrip(".") not in _UNIT_MAP and unit.lower() not in _UNIT_MAP and unit.lower() not in (
        "kg", "ml", "l", "liter", "päckchen", "pck", "dose", "dosen", "bund", "becher", "glas", "zehe", "zehen", "scheibe", "scheiben", "messlöffel", "tasse", "tassen"
    ):
        # kein Einheitswort, sondern Teil des Namens ("2 Eier")
        name = f"{unit} {name}"
        unit = None
    return map_ingredient(name, amount, unit)


def _to_float(v: str) -> float:
    return float(str(v).replace(",", ".").split("-")[0].strip())


def _fmt_amount(v) -> str:
    if v is None or v == "":
        return ""
    if isinstance(v, (int, float)):
        f = float(v)
    else:
        s = str(v).strip()
        if "/" in s:
            a, b = s.split("/", 1)
            f = float(a) / float(b)
        else:
            f = _to_float(s)  # bei Spannen ("1-2") zählt der erste Wert
    # Der Editor nutzt ein Zahlenfeld → Dezimalpunkt
    return str(int(f)) if f == int(f) else f"{f:.2f}".rstrip("0").rstrip(".")
