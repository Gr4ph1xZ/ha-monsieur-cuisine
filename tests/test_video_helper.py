"""Video-Dienst: Link prüfen, Rezept in der Bildunterschrift erkennen, Ablauf."""
import importlib.util
import json
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

PATH = Path(__file__).resolve().parents[1] / "video-helper" / "helper.py"
spec = importlib.util.spec_from_file_location("video_helper", PATH)
helper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)

URL = "https://www.instagram.com/reel/abc/"
RECIPE = "Pasta! 250 g Nudeln, 1 EL Öl, 200 ml Sahne. Alles kochen."


@pytest.mark.parametrize("url", ["http://www.instagram.com/x", "https://192.168.0.1/x", "file:///etc/passwd",
                                 "https://instagram.com.evil.example/x", "https://evil.example/instagram.com", ""])
def test_other_addresses_are_refused(url):
    with pytest.raises(helper.HelperError):
        helper.check_url(url)


def test_recipe_detection():
    assert helper.has_recipe(RECIPE)
    assert not helper.has_recipe("Mein bestes Rezept! 3 Tipps in 60 Sekunden, Link in Bio")


def fake(monkeypatch, caption, **info):
    calls = []

    def download(url, folder, audio):
        calls.append(audio)
        if audio:
            (Path(folder) / "a.mp3").write_bytes(b"x")
        return {"description": caption, "title": "T", "thumbnail": "https://x/y.jpg", **info}

    monkeypatch.setattr(helper, "_download", download)
    monkeypatch.setattr(helper, "transcribe", lambda path: "Nimm 100 g Mehl")
    return calls


def test_caption_is_enough(monkeypatch):
    calls = fake(monkeypatch, RECIPE)
    assert helper.extract(URL) == {"title": "T", "text": RECIPE, "image": "https://x/y.jpg", "spoken": False}
    assert calls == [False]


def test_speech_only_when_needed(monkeypatch):
    calls = fake(monkeypatch, "Lecker!")
    with pytest.raises(helper.HelperError, match="keine Spracherkennung"):
        helper.extract(URL)
    monkeypatch.setattr(helper, "STT_URL", "https://stt")
    result = helper.extract(URL)
    assert result["spoken"] and "100 g Mehl" in result["text"] and calls[-2:] == [False, True]
    fake(monkeypatch, "Lecker!", duration=5000)
    with pytest.raises(helper.HelperError, match="länger"):
        helper.extract(URL)


def test_http(monkeypatch):
    fake(monkeypatch, RECIPE)
    server = helper.ThreadingHTTPServer(("127.0.0.1", 0), helper.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def post(data, kind="application/json"):
        request = urllib.request.Request(f"http://127.0.0.1:{server.server_port}/extract", data=data, headers={"Content-Type": kind})
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request) as r:
                return r.status, json.load(r)
        except urllib.error.HTTPError as err:
            return err.code, json.load(err)

    assert post(json.dumps({"url": URL}).encode())[0] == 200
    assert post(json.dumps({"url": "https://evil.example"}).encode())[0] == 422
    assert post(b"[]")[0] == 400
    assert post(json.dumps({"url": URL}).encode(), "text/plain")[0] == 404
    server.shutdown()
