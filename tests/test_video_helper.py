"""Video-Dienst: Link prüfen, Rezept in der Bildunterschrift erkennen, Ablauf."""
import importlib.util
import base64
import json
import shutil
import subprocess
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

    def download(url, folder, audio, video=False):
        calls.append(audio)
        if audio:
            (Path(folder) / "a.m4a").write_bytes(b"x")
        return {"description": caption, "title": "T", "thumbnail": "https://x/y.jpg", **info}

    monkeypatch.setattr(helper, "_download", download)
    monkeypatch.setattr(helper, "to_mp3", lambda path: path)
    monkeypatch.setattr(helper, "transcribe", lambda path: "Nimm 100 g Mehl")
    return calls


def test_caption_first(monkeypatch):
    calls = fake(monkeypatch, RECIPE, image="data:image/jpeg;base64,AA==")
    result = helper.extract(URL)
    assert result == {"title": "T", "text": f"T\n\n{RECIPE}", "image": "data:image/jpeg;base64,AA==", "recipe": True, "spoken": False}
    assert calls == [False]
    fake(monkeypatch, "Lecker!")
    assert helper.extract(URL)["recipe"] is False


def test_sound_on_request(monkeypatch):
    calls = fake(monkeypatch, "Lecker!")
    monkeypatch.setattr(helper, "to_pcm", lambda path: "AAAA")
    result = helper.extract(URL, audio=True)
    assert result["pcm"] == "AAAA" and result["spoken"] is False and calls == [True]
    monkeypatch.setattr(helper, "STT_URL", "https://stt")
    result = helper.extract(URL, audio=True)
    assert result["spoken"] and "100 g Mehl" in result["text"] and "pcm" not in result
    fake(monkeypatch, "Lecker!", duration=5000)
    with pytest.raises(helper.HelperError, match="länger"):
        helper.extract(URL, audio=True)


def test_frames_from_silent_video(monkeypatch, tmp_path):
    if not shutil.which("ffmpeg"):
        pytest.skip("ffmpeg fehlt")

    def download(url, folder, audio, video):
        assert video and not audio
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=360x640:rate=10:duration=9",
                        "-pix_fmt", "yuv420p", f"{folder}/a.mp4"], check=True)
        return {"description": "Lecker!", "title": "T", "duration": 9}

    monkeypatch.setattr(helper, "_download", download)
    download("", str(tmp_path), False, True)
    with pytest.raises(helper.HelperError, match="keinen Ton"):
        helper.to_mp3(tmp_path / "a.mp4")
    result = helper.extract(URL, frames=True)
    assert 5 <= len(result["frames"]) <= 7 and all(base64.b64decode(f)[:2] == b"\xff\xd8" for f in result["frames"])
    assert len(result["stills"]) > len(result["frames"]) and base64.b64decode(result["stills"][0])[:2] == b"\xff\xd8"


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

    def load(url, folder, audio, video=False, watch=False):
        assert watch
        (Path(folder) / "v.mp4").write_bytes(b"film" * 1000)
        return {}

    monkeypatch.setattr(helper, "_download", load)
    ask = urllib.request.Request(f"http://127.0.0.1:{server.server_port}/video", data=json.dumps({"url": URL}).encode(),
                                 headers={"Content-Type": "application/json"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(ask) as r:
        assert r.headers["Content-Type"] == "video/mp4" and r.read() == b"film" * 1000
    monkeypatch.setattr(helper, "MAX_VIDEO_MB", 0)
    with pytest.raises(urllib.error.HTTPError) as err:
        opener.open(ask)
    assert err.value.code == 422 and "größer" in json.load(err.value)["error"]
    server.shutdown()


def test_session_from_addon_options(monkeypatch, tmp_path):
    options = tmp_path / "options.json"
    monkeypatch.setattr(helper, "OPTIONS", options)
    assert helper.session_cookies() == ""
    options.write_text('{"instagram_sessionid": "12%3Aab-c"}')
    assert helper.session_cookies().endswith("sessionid\t12%3Aab-c\n")
    options.write_text(json.dumps({"instagram_sessionid": "x\n.evil\tTRUE"}))
    assert helper.session_cookies() == ""


def test_addon_version_matches_integration():
    root = PATH.parents[1]
    version = json.loads((root / "custom_components/monsieur_cuisine/manifest.json").read_text())["version"]
    assert f'version: "{version}"' in (root / "video-helper/config.yaml").read_text()


def test_error_names_the_right_platform():
    assert "Instagram-Sitzung" in helper.explain("login required", URL)
    assert "Instagram" not in helper.explain("Sign in to confirm you're not a bot. Use --cookies", "https://youtu.be/x")


def test_still_loading(monkeypatch):
    monkeypatch.setattr(helper.importlib, "import_module", lambda name: (_ for _ in ()).throw(ImportError(name)))
    with pytest.raises(helper.HelperError, match="lädt noch"):
        helper.extract(URL)
