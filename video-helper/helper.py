"""Video-Dienst: Link zu einem Kurzvideo → Text mit dem Rezept.

POST /extract {"url": "…"} → {"text", "image", "title", "recipe", "spoken"}
POST /extract {"url": "…", "frames": true} → zusätzlich {"frames": […], "stills": […]} (JPEG als base64)

Ohne ``audio`` wird nur die Beschreibung gelesen; ``recipe`` sagt, ob darin
Mengenangaben stehen. POST /video {"url": "…"} liefert das Video selbst (MP4 mit
Ton, höchstens MAX_VIDEO_MB), damit man es zum Rezept aufheben kann. Mit ``"audio": true`` kommt der Ton dazu: Entweder
schreibt ihn der Dienst selbst ab (STT_URL, OpenAI-kompatibel), oder der
Aufrufer bekommt ihn als ``pcm`` (16 kHz, mono, 16 Bit, base64) und nutzt die
Spracherkennung von Home Assistant. ``frames`` sind Bildbögen (je 2×2 Bilder)
für Videos, in denen das Rezept nur eingeblendet wird. ``image`` ist eine data:-Adresse (JPEG).
``stills`` sind dieselben Bilder einzeln und größer, für Rezept- und Schrittbilder.
Es wird nichts dauerhaft gespeichert. Zum Ausprobieren auch als Befehl:

    python helper.py https://www.instagram.com/reel/…
"""
from __future__ import annotations

import base64
import importlib
import json
import os
import re
import shutil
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
MAX_VIDEO_MB = int(os.environ.get("MAX_VIDEO_MB", "150"))
# H.264 und AAC spielt jeder Browser ab, auch der im Kühlschrank
WATCHABLE = ("bv*[vcodec^=avc][height<=1280][width<=1280]+ba[ext=m4a]/b[vcodec^=avc][height<=1280][width<=1280]/"
             "b[vcodec^=h264]/b[ext=mp4]/b")
MAX_FRAMES = 40  # ergibt höchstens 10 Bögen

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


def _package(name: str):
    """Beim ersten Start lädt start.sh die Pakete noch im Hintergrund."""
    importlib.invalidate_caches()
    try:
        return importlib.import_module(name)
    except ImportError as err:
        raise HelperError("Der Video-Dienst lädt noch seine Teile, bitte in ein paar Minuten noch einmal versuchen") from err


def ffmpeg() -> str:
    """ffmpeg des Systems, sonst das aus dem Python-Paket."""
    if found := shutil.which("ffmpeg"):
        return found
    return _package("imageio_ffmpeg").get_ffmpeg_exe()


def to_jpeg(data: bytes) -> str:
    """Vorschaubild (oft WebP) als JPEG in eine data:-Adresse packen."""
    done = subprocess.run([ffmpeg(), "-v", "error", "-i", "-", "-frames:v", "1", "-vf", "scale='min(1280,iw)':-2",
                           "-f", "mjpeg", "-q:v", "3", "-"], input=data, capture_output=True, timeout=30, check=False)
    return f"data:image/jpeg;base64,{base64.b64encode(done.stdout).decode()}" if done.stdout else ""


def _thumbnail(ydl, info: dict) -> str:
    """Bild gleich hier laden: Die Adressen laufen ab und gehen oft nur mit passender Kennung."""
    try:
        return to_jpeg(ydl.urlopen(info["thumbnail"]).read(10_000_000)) if info.get("thumbnail") else ""
    except Exception as err:  # noqa: BLE001 – ohne Bild geht es auch
        print(f"Vorschaubild: {err}", file=sys.stderr)
        return ""


def _download(url: str, folder: str, audio: bool, video: bool = False, watch: bool = False) -> dict:
    yt_dlp = _package("yt_dlp")

    options = {"quiet": True, "no_warnings": True, "noplaylist": True, "noprogress": True, "socket_timeout": 20,
               "outtmpl": f"{folder}/%(id)s.%(ext)s", "format": "bv*/b" if video else "bestaudio/worst",
               "skip_download": not (audio or video), "ignore_no_formats_error": not (audio or video)}
    if Path(COOKIES).is_file():
        # Kopie: yt-dlp schreibt die Datei sonst um
        copy = Path(folder) / "cookies.txt"
        copy.write_bytes(Path(COOKIES).read_bytes())
        options["cookiefile"] = str(copy)
    elif cookies := session_cookies():
        copy = Path(folder) / "cookies.txt"
        copy.write_text(cookies, encoding="utf-8")
        options["cookiefile"] = str(copy)
    if audio or video:
        options["match_filter"] = yt_dlp.utils.match_filter_func(f"duration <=? {MAX_SECONDS}")
    if watch:
        options.update(format=WATCHABLE, merge_output_format="mp4", max_filesize=MAX_VIDEO_MB * 1_000_000)
    elif video:
        options["format_sort"] = ["res:720"]  # reicht für Schrift im Bild
    elif audio:
        # manche Plattformen bieten nur Bild und Ton zusammen an
        options["format"] = "bestaudio/worst*[acodec!=none]/worst"
    if audio or video:
        options["ffmpeg_location"] = ffmpeg()
    try:
        with yt_dlp.YoutubeDL(options) as ydl:
            if "/share/" in urlparse(url).path:  # Kurzlink aus „Teilen“ auflösen
                url = check_url(ydl.urlopen(url).url)
            info = ydl.extract_info(url, download=audio or video) or {}
            info = next(iter(info.get("entries") or [info]))
            if not (audio or video):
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


def to_mp3(path: Path) -> Path:
    """Tonspur herauslösen; stumme Videos ergeben keine Datei."""
    out = path.parent / "ton.mp3"
    subprocess.run([ffmpeg(), "-v", "error", "-i", str(path), "-vn", "-t", str(MAX_SECONDS), "-ac", "1", "-b:a", "48k", str(out)],
                   capture_output=True, timeout=240, check=False)
    if not out.is_file() or out.stat().st_size < 500:
        raise HelperError("Das Video hat keinen Ton")
    return out


def to_pcm(path: Path) -> str:
    done = subprocess.run([ffmpeg(), "-v", "error", "-i", str(path), "-t", str(MAX_PCM_SECONDS), "-ac", "1", "-ar", "16000",
                           "-f", "s16le", "-"], capture_output=True, timeout=120, check=False)
    if done.returncode or not done.stdout:
        raise HelperError("Der Ton des Videos ist nicht lesbar")
    return base64.b64encode(done.stdout).decode()


def to_frames(path: Path, duration: float) -> list[str]:
    """Gleichmäßig verteilte Bilder, je vier auf einem Bogen: weniger Bilder, Schrift bleibt lesbar."""
    step = max(0.4, (duration or MAX_FRAMES) / MAX_FRAMES)
    subprocess.run([ffmpeg(), "-v", "error", "-i", str(path), "-an", "-vf",
                    f"fps=1/{step:.3f},scale='if(gt(iw,ih),800,540)':-2,tile=2x2:padding=6", "-frames:v", str(MAX_FRAMES // 4),
                    "-q:v", "5", str(path.parent / "bogen%02d.jpg")], capture_output=True, timeout=240, check=False)
    sheets = [base64.b64encode(p.read_bytes()).decode() for p in sorted(path.parent.glob("bogen*.jpg"))]
    if not sheets:
        raise HelperError("Die Bilder des Videos sind nicht lesbar")
    return sheets


def to_stills(path: Path, duration: float) -> list[str]:
    """Dieselben Zeitpunkte wie to_frames, aber einzeln und in voller Größe (höchstens 1080 breit)."""
    step = max(0.4, (duration or MAX_FRAMES) / MAX_FRAMES)
    subprocess.run([ffmpeg(), "-v", "error", "-i", str(path), "-an", "-vf", f"fps=1/{step:.3f},scale='min(1080,iw)':-2",
                    "-frames:v", str(MAX_FRAMES), "-q:v", "3", str(path.parent / "einzel%02d.jpg")],
                   capture_output=True, timeout=240, check=False)
    return [base64.b64encode(p.read_bytes()).decode() for p in sorted(path.parent.glob("einzel*.jpg"))]


def extract(url: str, audio: bool = False, frames: bool = False) -> dict:
    url = check_url(url)
    with _lock, tempfile.TemporaryDirectory() as folder:
        info = _download(url, folder, audio and not frames, frames)
        caption = str(info.get("description") or "").strip()
        title = str(info.get("title") or "")
        if title and title not in caption:
            caption = f"{title}\n\n{caption}".strip()
        result = {"title": title, "text": caption, "image": info.get("image") or "",
                  "recipe": has_recipe(caption), "spoken": False}
        if not (audio or frames):
            return result
        if (info.get("duration") or 0) > MAX_SECONDS:
            raise HelperError(f"Das Video ist länger als {MAX_SECONDS // 60} Minuten")
        media = next((p for p in sorted(Path(folder).iterdir()) if p.suffix not in (".txt", ".part", ".ytdl")), None)
        if media is None:
            raise HelperError("Das Video ließ sich nicht laden")
        if frames:
            seconds = float(info.get("duration") or 0)
            return {**result, "frames": to_frames(media, seconds), "stills": to_stills(media, seconds)}
        sound = to_mp3(media)
        if not STT_URL:
            return {**result, "pcm": to_pcm(sound)}
        return {**result, "text": f"{caption}\n\nGesprochener Text:\n{transcribe(sound)}".strip(), "spoken": True}


def fetch_video(url: str, folder: str) -> Path:
    """Video zum Ansehen laden → Pfad der MP4-Datei."""
    info = _download(check_url(url), folder, False, True, watch=True)
    if (info.get("duration") or 0) > MAX_SECONDS:
        raise HelperError(f"Das Video ist länger als {MAX_SECONDS // 60} Minuten")
    found = next((p for p in sorted(Path(folder).iterdir()) if p.suffix == ".mp4"), None)
    if found is None:
        raise HelperError(f"Das Video ist zu groß (über {MAX_VIDEO_MB} MB) oder in keinem abspielbaren Format")
    if found.stat().st_size > MAX_VIDEO_MB * 1_000_000:
        raise HelperError(f"Das Video ist größer als {MAX_VIDEO_MB} MB")
    return found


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

    def _send_video(self, url: str) -> None:
        with _lock, tempfile.TemporaryDirectory() as folder:
            path = fetch_video(url, folder)
            self.send_response(200)
            self.send_header("Content-Type", "video/mp4")
            self.send_header("Content-Length", str(path.stat().st_size))
            self.end_headers()
            with path.open("rb") as file:
                try:
                    shutil.copyfileobj(file, self.wfile)
                except OSError as err:  # Antwort läuft schon, eine Fehlermeldung ginge ins Video
                    print(f"Übertragung abgebrochen: {err}", file=sys.stderr)
                    self.close_connection = True

    def do_POST(self) -> None:
        # application/json erzwingt bei Browsern eine Vorabfrage: fremde Webseiten kommen so nicht durch
        if self.path not in ("/extract", "/video") or "application/json" not in (self.headers.get("Content-Type") or ""):
            return self._reply(404, {"error": "Unbekannte Anfrage"})
        try:
            size = int(self.headers.get("Content-Length") or 0)
            data = json.loads(self.rfile.read(min(size, 10000)))
            if self.path == "/video":
                return self._send_video(data.get("url", ""))
            self._reply(200, extract(data.get("url", ""), data.get("audio") is True, data.get("frames") is True))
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
