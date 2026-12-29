"""Video-Dienst: Link zu einem Kurzvideo → Text mit dem Rezept.

POST /extract {"url": "…"} → {"text", "image", "title", "recipe", "spoken"}

Ohne ``audio`` wird nur die Beschreibung gelesen; ``recipe`` sagt, ob darin
Mengenangaben stehen. Mit ``"audio": true`` kommt der Ton dazu: Entweder
schreibt ihn der Dienst selbst ab (STT_URL, OpenAI-kompatibel), oder der
Aufrufer bekommt ihn als ``pcm`` (16 kHz, mono, 16 Bit, base64) und nutzt die
Spracherkennung von Home Assistant. ``image`` ist eine data:-Adresse (JPEG).
Es wird nichts dauerhaft gespeichert. Zum Ausprobieren auch als Befehl:

    python helper.py https://www.instagram.com/reel/…
"""
from __future__ import annotations

import base64
import json
import os
import re
import subprocess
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
OPTIONS = Path(os.environ.get("OPTIONS_FILE", "/data/options.json"))  # Einstellungen des Add-ons
MAX_PCM_SECONDS = 600

_AMOUNT = re.compile(
    r"(?<![\w.])(?:\d+(?:[.,/]\d+)?|[½¼¾⅓⅔])\s*(?:g|gr|gramm|kg|ml|l|liter|el|tl|esslöffel|teelöffel|prisen?|stück|"
    r"dosen?|bund|becher|pck|päckchen|zehen?|cups?|tbsp|tsp|oz)\b", re.I)
_lock = threading.Lock()  # ein Video nach dem anderen


def session_cookies() -> str:
    """cookies.txt-Inhalt aus der Add-on-Einstellung, leer ohne Angabe."""
    try:
        session = str(json.loads(OPTIONS.read_text(encoding="utf-8")).get("instagram_sessionid") or "").strip()
    except (OSError, ValueError, AttributeError):
        return ""
    if not re.fullmatch(r"[\w%:.\-]+", session):
        return ""
    return f"# Netscape HTTP Cookie File\n.instagram.com\tTRUE\t/\tTRUE\t2147483647\tsessionid\t{session}\n"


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


def explain(message: str, url: str = "") -> str:
    low = message.lower()
    if any(x in low for x in ("login", "log in", "sign in", "cookies", "rate-limit", "empty media response")):
        if "instagram.com" in url:
            return "Instagram verlangt eine Anmeldung (Instagram-Sitzung in den Einstellungen des Add-ons eintragen oder erneuern)"
        return "Die Plattform verlangt gerade eine Anmeldung, bitte später noch einmal versuchen"
    if "private" in low:
        return "Das Video ist privat"
    return "Die Plattform hat das Video nicht herausgegeben"


def to_jpeg(data: bytes) -> str:
    """Vorschaubild (oft WebP) als JPEG in eine data:-Adresse packen."""
    done = subprocess.run(["ffmpeg", "-v", "error", "-i", "-", "-frames:v", "1", "-vf", "scale='min(1280,iw)':-2",
                           "-f", "mjpeg", "-q:v", "3", "-"], input=data, capture_output=True, timeout=30, check=False)
    return f"data:image/jpeg;base64,{base64.b64encode(done.stdout).decode()}" if done.stdout else ""


def _thumbnail(ydl, info: dict) -> str:
    """Bild gleich hier laden: Die Adressen laufen ab und gehen oft nur mit passender Kennung."""
    try:
        return to_jpeg(ydl.urlopen(info["thumbnail"]).read(10_000_000)) if info.get("thumbnail") else ""
    except Exception as err:  # noqa: BLE001 – ohne Bild geht es auch
        print(f"Vorschaubild: {err}", file=sys.stderr)
        return ""


def _download(url: str, folder: str, audio: bool) -> dict:
    import yt_dlp

    options = {"quiet": True, "no_warnings": True, "noplaylist": True, "noprogress": True, "socket_timeout": 20,
               "outtmpl": f"{folder}/%(id)s.%(ext)s", "format": "bestaudio/worst", "skip_download": not audio,
               "ignore_no_formats_error": not audio}
    if Path(COOKIES).is_file():
        # Kopie: yt-dlp schreibt die Datei sonst um
        copy = Path(folder) / "cookies.txt"
        copy.write_bytes(Path(COOKIES).read_bytes())
        options["cookiefile"] = str(copy)
    elif cookies := session_cookies():
        copy = Path(folder) / "cookies.txt"
        copy.write_text(cookies, encoding="utf-8")
        options["cookiefile"] = str(copy)
    if audio:
        options["match_filter"] = yt_dlp.utils.match_filter_func(f"duration <=? {MAX_SECONDS}")
        options["postprocessors"] = [{"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "48"}]
    try:
        with yt_dlp.YoutubeDL(options) as ydl:
            if "/share/" in urlparse(url).path:  # Kurzlink aus „Teilen“ auflösen
                url = check_url(ydl.urlopen(url).url)
            info = ydl.extract_info(url, download=audio) or {}
            info = next(iter(info.get("entries") or [info]))
            if not audio:
                info["image"] = _thumbnail(ydl, info)
            return info
    except yt_dlp.utils.DownloadError as err:
        print(f"yt-dlp: {err}", file=sys.stderr)
        raise HelperError(explain(str(err), url)) from err
    except yt_dlp.networking.exceptions.RequestError as err:
        print(f"Kurzlink: {err}", file=sys.stderr)
        raise HelperError("Der geteilte Link ließ sich nicht öffnen") from err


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


def to_pcm(path: Path) -> str:
    done = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-t", str(MAX_PCM_SECONDS), "-ac", "1", "-ar", "16000",
                           "-f", "s16le", "-"], capture_output=True, timeout=120, check=False)
    if done.returncode or not done.stdout:
        raise HelperError("Der Ton des Videos ist nicht lesbar")
    return base64.b64encode(done.stdout).decode()


def extract(url: str, audio: bool = False) -> dict:
    url = check_url(url)
    with _lock, tempfile.TemporaryDirectory() as folder:
        info = _download(url, folder, audio)
        caption = str(info.get("description") or "").strip()
        title = str(info.get("title") or "")
        if title and title not in caption:
            caption = f"{title}\n\n{caption}".strip()
        result = {"title": title, "text": caption, "image": info.get("image") or "",
                  "recipe": has_recipe(caption), "spoken": False}
        if not audio:
            return result
        if (info.get("duration") or 0) > MAX_SECONDS:
            raise HelperError(f"Das Video ist länger als {MAX_SECONDS // 60} Minuten")
        sound = next(iter(sorted(Path(folder).glob("*.mp3"))), None)
        if sound is None:
            raise HelperError("Das Video hat keinen Ton")
        if not STT_URL:
            return {**result, "pcm": to_pcm(sound)}
        return {**result, "text": f"{caption}\n\nGesprochener Text:\n{transcribe(sound)}".strip(), "spoken": True}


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
            self._reply(200, extract(data.get("url", ""), data.get("audio") is True))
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
