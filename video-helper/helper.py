"""Video-Dienst: Link zu einem Kurzvideo → Text mit dem Rezept.

POST /extract {"url": "…"} → {"text", "image", "title", "spoken"}

Reihenfolge: Bildunterschrift, und nur wenn darin kein Rezept steckt, der
gesprochene Ton (über eine OpenAI-kompatible Schnittstelle, z. B. LiteLLM).
Es wird nichts dauerhaft gespeichert. Zum Ausprobieren auch als Befehl:

    python helper.py https://www.instagram.com/reel/…
"""
from __future__ import annotations

import json
import os
import re
import sys
import tempfile
import threading
import urllib.request
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

HOSTS = ("instagram.com", "tiktok.com", "youtube.com", "youtu.be")
MAX_SECONDS = int(os.environ.get("MAX_SECONDS", "900"))
STT_URL = os.environ.get("STT_URL", "").rstrip("/")      # z. B. https://litellm.example/v1
STT_KEY = os.environ.get("STT_KEY", "")
STT_MODEL = os.environ.get("STT_MODEL", "whisper-1")
STT_LANGUAGE = os.environ.get("STT_LANGUAGE", "")
COOKIES = os.environ.get("COOKIES_FILE", "/data/cookies.txt")

_AMOUNT = re.compile(
    r"(?<![\w.])(?:\d+(?:[.,/]\d+)?|[½¼¾⅓⅔])\s*(?:g|gr|gramm|kg|ml|l|liter|el|tl|esslöffel|teelöffel|prisen?|stück|"
    r"dosen?|bund|becher|pck|päckchen|zehen?|cups?|tbsp|tsp|oz)\b", re.I)
_lock = threading.Lock()  # ein Video nach dem anderen


class HelperError(Exception):
    """Fehler mit einer Meldung, die der Nutzer sehen darf."""


def check_url(url: str) -> str:
    parts = urlparse(str(url))
    host = (parts.hostname or "").lower()
    if parts.scheme != "https" or not any(host == h or host.endswith(f".{h}") for h in HOSTS):
        raise HelperError("Nur Links zu Instagram, TikTok oder YouTube")
    return str(url)


def has_recipe(text: str) -> bool:
    """Mindestens drei Mengenangaben: dann steht das Rezept wohl im Text."""
    return len(_AMOUNT.findall(text)) >= 3


def explain(message: str) -> str:
    low = message.lower()
    if any(x in low for x in ("login", "log in", "cookies", "rate-limit", "empty media response")):
        return "Die Plattform verlangt eine Anmeldung (cookies.txt fehlt oder ist abgelaufen)"
    if "private" in low:
        return "Das Video ist privat"
    return "Die Plattform hat das Video nicht herausgegeben"


def _download(url: str, folder: str, audio: bool) -> dict:
    import yt_dlp

    options = {"quiet": True, "no_warnings": True, "noplaylist": True, "socket_timeout": 20,
               "outtmpl": f"{folder}/%(id)s.%(ext)s", "format": "bestaudio/worst", "skip_download": not audio,
               "ignore_no_formats_error": not audio}
    if Path(COOKIES).is_file():
        # Kopie: yt-dlp schreibt die Datei sonst um
        copy = Path(folder) / "cookies.txt"
        copy.write_bytes(Path(COOKIES).read_bytes())
        options["cookiefile"] = str(copy)
    if audio:
        options["postprocessors"] = [{"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "48"}]
    try:
        with yt_dlp.YoutubeDL(options) as ydl:
            info = ydl.extract_info(url, download=audio) or {}
    except yt_dlp.utils.DownloadError as err:
        print(f"yt-dlp: {err}", file=sys.stderr)
        raise HelperError(explain(str(err))) from err
    return (info.get("entries") or [info])[0]


def transcribe(path: Path) -> str:
    boundary = uuid.uuid4().hex
    fields = {"model": STT_MODEL, "response_format": "json", **({"language": STT_LANGUAGE} if STT_LANGUAGE else {})}
    body = b"".join(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
                    for k, v in fields.items())
    body += (f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="audio.mp3"\r\n'
             "Content-Type: audio/mpeg\r\n\r\n").encode() + path.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    request = urllib.request.Request(f"{STT_URL}/audio/transcriptions", data=body, headers={
        "Content-Type": f"multipart/form-data; boundary={boundary}", "Authorization": f"Bearer {STT_KEY}"})
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            return str(json.load(response).get("text") or "").strip()
    except (OSError, ValueError) as err:
        print(f"Spracherkennung: {err}", file=sys.stderr)
        raise HelperError("Die Spracherkennung hat nicht geantwortet") from err


def extract(url: str) -> dict:
    url = check_url(url)
    with _lock, tempfile.TemporaryDirectory() as folder:
        info = _download(url, folder, audio=False)
        caption = str(info.get("description") or "").strip()
        result = {"title": str(info.get("title") or ""), "text": caption,
                  "image": str(info.get("thumbnail") or ""), "spoken": False}
        if has_recipe(caption):
            return result
        if not STT_URL:
            raise HelperError("In der Bildunterschrift steht kein Rezept, und es ist keine Spracherkennung eingerichtet")
        if (info.get("duration") or 0) > MAX_SECONDS:
            raise HelperError(f"Das Video ist länger als {MAX_SECONDS // 60} Minuten")
        _download(url, folder, audio=True)
        audio = next(iter(sorted(Path(folder).glob("*.mp3"))), None)
        if audio is None:
            raise HelperError("Das Video hat keinen Ton")
        spoken = transcribe(audio)
        result.update(text=f"{caption}\n\nGesprochener Text:\n{spoken}".strip(), spoken=True)
        return result


class Handler(BaseHTTPRequestHandler):
    def _reply(self, status: int, data: dict) -> None:
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        self._reply(200 if self.path == "/health" else 404, {"ok": self.path == "/health"})

    def do_POST(self) -> None:
        # application/json erzwingt bei Browsern eine Vorabfrage: fremde Webseiten kommen so nicht durch
        if self.path != "/extract" or "application/json" not in (self.headers.get("Content-Type") or ""):
            return self._reply(404, {"error": "Unbekannte Anfrage"})
        try:
            size = int(self.headers.get("Content-Length") or 0)
            data = json.loads(self.rfile.read(min(size, 10000)))
            self._reply(200, extract(data.get("url", "")))
        except HelperError as err:
            self._reply(422, {"error": str(err)})
        except (ValueError, AttributeError):
            self._reply(400, {"error": "Anfrage nicht lesbar"})
        except Exception as err:  # noqa: BLE001 – der Dienst soll weiterlaufen
            print(f"Unerwartet: {err!r}", file=sys.stderr)
            self._reply(500, {"error": "Interner Fehler, siehe Protokoll des Video-Dienstes"})


if __name__ == "__main__":
    if len(sys.argv) > 1:
        for link in sys.argv[1:]:
            try:
                print(json.dumps(extract(link), ensure_ascii=False, indent=2))
            except HelperError as error:
                print(f"{link}\n  FEHLER: {error}")
    else:
        ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8787"))), Handler).serve_forever()
