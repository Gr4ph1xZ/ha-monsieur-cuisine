"""Rezepte in Arbeit: was wartet, gerade gelesen wird oder fehlgeschlagen ist.

Jedes Senden ist ein Auftrag, egal woher es kommt. Fertige verschwinden,
fehlgeschlagene bleiben mit ihren Angaben, bis man sie wiederholt oder
entfernt. Die Liste überlebt einen Neustart von Home Assistant.
"""
from __future__ import annotations

import asyncio
import logging
import re
import secrets
from collections.abc import Awaitable, Callable
from contextvars import ContextVar
from typing import Any
from urllib.parse import unquote, urlsplit

from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DATA_JOBS, DOMAIN, EVENT_RECIPE_FAILED

_LOGGER = logging.getLogger(__name__)
WAITING, RUNNING, FAILED = "waiting", "running", "failed"
SAVING = "saving"
_AT_ONCE = 2
_KEEP_FAILED = 20
_KEEP_DONE = 10
_current: ContextVar[tuple[Jobs, dict[str, Any]] | None] = ContextVar("mc_job", default=None)
_VIDEO = {"instagram": "Instagram-Video", "tiktok": "TikTok-Video", "youtube": "YouTube-Video", "youtu": "YouTube-Video"}


def label(data: dict[str, Any]) -> str:
    """Vorläufiger Name, bis das Rezept gelesen ist."""
    if data.get("photos"):
        return "Rezept vom Foto"
    text = str(data.get("url") or data.get("request") or data.get("text") or (data.get("recipe") or {}).get("name") or "Rezept")
    if not (m := re.search(r"https?://\S+", text)):
        text = " ".join(text.split())
        return text if len(text) <= 80 else text[:77].rsplit(" ", 1)[0] + " …"
    parts = urlsplit(m[0])
    host = (parts.hostname or "").removeprefix("www.")
    for key, name in _VIDEO.items():
        if key in host.split("."):
            return name
    words = re.sub(r"\.\w{2,5}$", "", unquote(parts.path.rstrip("/").rsplit("/", 1)[-1]))
    words = " ".join(w for w in re.split(r"[-_+\s]+", words) if w and not re.fullmatch(r"\d+|r\d+", w))
    return f"{words[:1].upper()}{words[1:70]} ({host})" if len(words) > 3 else host


def set_stage(stage: str | None = None, title: str | None = None) -> None:
    """Fortschritt des laufenden Auftrags melden. Außerhalb eines Auftrags ohne Wirkung."""
    if current := _current.get():
        jobs, job = current
        jobs.change(job, **({"stage": stage} if stage else {}), **({"title": title} if title else {}))


class Jobs:
    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass
        self._store: Store = Store(hass, 1, f"{DOMAIN}.jobs")
        self._jobs: list[dict[str, Any]] = []
        self._tasks: dict[str, asyncio.Task] = {}
        self._listeners: list[Callable[[], None]] = []
        self._slots = asyncio.Semaphore(_AT_ONCE)
        self.done: list[dict[str, Any]] = []
        self.work: Callable[[dict[str, Any]], Awaitable[dict[str, Any]]] | None = None

    async def load(self) -> None:
        self._jobs = (await self._store.async_load() or {}).get("jobs", [])
        for job in self._jobs:
            if job["state"] == RUNNING:  # könnte schon gespeichert sein, deshalb nicht von selbst wiederholen
                job.update(state=FAILED, stage="", error="Home Assistant wurde währenddessen neu gestartet.")

    def resume(self) -> None:
        """Nach einem Neustart weitermachen mit allem, was noch gewartet hat."""
        for job in self._jobs:
            if job["state"] == WAITING and job["id"] not in self._tasks:
                self._start(job)

    @callback
    def listen(self, update: Callable[[], None]) -> Callable[[], None]:
        self._listeners.append(update)
        return lambda: self._listeners.remove(update)

    @callback
    def change(self, job: dict[str, Any], **values: Any) -> None:
        if all(job.get(k) == v for k, v in values.items()):
            return
        job.update(values)
        self._changed()

    def _changed(self) -> None:
        self._store.async_delay_save(lambda: {"jobs": self._jobs}, 1)
        for update in list(self._listeners):
            update()

    def view(self) -> list[dict[str, Any]]:
        """Für die Anzeige, ohne die eigentlichen Daten."""
        return [{k: job.get(k) for k in ("id", "title", "state", "stage", "since", "error")} for job in self._jobs]

    @property
    def active(self) -> int:
        return sum(job["state"] != FAILED for job in self._jobs)

    def _find(self, job_id: str) -> dict[str, Any]:
        if job := next((j for j in self._jobs if j["id"] == job_id), None):
            return job
        raise HomeAssistantError("Dieser Auftrag ist nicht mehr in der Liste")

    @callback
    def add(self, data: dict[str, Any]) -> tuple[dict[str, Any], asyncio.Task]:
        job = {"id": secrets.token_hex(6), "title": label(data), "state": WAITING, "stage": "", "error": "",
               "since": dt_util.utcnow().isoformat(), "data": data}
        failed = [j for j in self._jobs if j["state"] == FAILED]
        for old in failed[:max(0, len(failed) - _KEEP_FAILED + 1)]:
            self._jobs.remove(old)
        self._jobs.append(job)
        return job, self._start(job)

    def _start(self, job: dict[str, Any]) -> asyncio.Task:
        task = self._hass.async_create_background_task(self._run(job), f"{DOMAIN} {job['id']}", eager_start=False)
        self._tasks[job["id"]] = task
        # Ein Fehler steht im Auftrag; ohne Abnehmer soll asyncio ihn nicht noch einmal melden
        task.add_done_callback(lambda t: t.cancelled() or t.exception())
        self._changed()
        return task

    async def _run(self, job: dict[str, Any]) -> dict[str, Any]:
        _current.set((self, job))
        try:
            async with self._slots:
                self.change(job, state=RUNNING, stage="reading", error="", since=dt_util.utcnow().isoformat())
                if self.work is None:
                    raise HomeAssistantError("Monsieur Cuisine ist nicht eingerichtet")
                result = await self.work(job["data"])
        except HomeAssistantError as err:
            self._fail(job, str(err))
            raise
        except Exception as err:
            _LOGGER.exception("MC: Auftrag %s unerwartet abgebrochen", job["title"])
            text = f"Unerwarteter Fehler: {err or type(err).__name__}"[:300]
            self._fail(job, text)
            raise HomeAssistantError(text) from err
        finally:
            self._tasks.pop(job["id"], None)
        self._jobs.remove(job)
        self.done = [*self.done, {"id": job["id"], "title": result.get("title"), "recipe_id": result.get("recipe_id"),
                                  "warnings": result.get("warnings", [])}][-_KEEP_DONE:]
        self._changed()
        return result

    def _fail(self, job: dict[str, Any], error: str) -> None:
        self.change(job, state=FAILED, stage="", error=error)
        self._hass.bus.async_fire(EVENT_RECIPE_FAILED, {"job_id": job["id"], "title": job["title"], "error": error})

    @callback
    def retry(self, job_id: str) -> None:
        job = self._find(job_id)
        if job["state"] != FAILED:
            raise HomeAssistantError("Dieses Rezept wird schon verarbeitet")
        job.update(state=WAITING, error="", since=dt_util.utcnow().isoformat())
        self._start(job)

    @callback
    def remove(self, job_id: str) -> None:
        """Aus der Liste nehmen und, falls es noch läuft, abbrechen."""
        job = self._find(job_id)
        if job["state"] == RUNNING and job["stage"] == SAVING:
            raise HomeAssistantError("Das Rezept wird gerade gespeichert und lässt sich nicht mehr abbrechen")
        self._jobs.remove(job)
        if task := self._tasks.pop(job_id, None):
            task.cancel()
        self._changed()


async def ensure_jobs(hass: HomeAssistant) -> None:
    data = hass.data.setdefault(DOMAIN, {})
    if DATA_JOBS not in data:
        data[DATA_JOBS] = jobs = Jobs(hass)
        await jobs.load()
