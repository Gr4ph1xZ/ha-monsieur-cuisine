"""Was die Rezepte-Schnittstelle nicht kennt und deshalb nur in Home Assistant liegt.

Je Rezept die klassische Version (von Hand gekocht) und Schrittbilder, dazu
welche Zutaten beim Einkaufen zuletzt abgewählt wurden.
"""
from __future__ import annotations

import hashlib
import json
import re
import secrets
from pathlib import Path
from typing import Any

from aiohttp import web

from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import DATA_EXTRAS, DOMAIN, MAX_VIDEO_BYTES, PICTURE_PATH
from .mcbridge.edit import uses
from .mcbridge.models import Recipe


def basis(recipe: Recipe) -> str:
    """Kennung der Zutaten: Ändern sie sich, passt die klassische Version nicht mehr."""
    parts = [recipe.servings, *([i.name, i.amount, i.unit] for g in recipe.groups for i in g.ingredients)]
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()[:16]


def _files(entry: dict[str, Any]) -> set[str]:
    return {f"{p}.jpg" for p in entry.get("pictures", []) if p} | ({f"{entry['clip']}.mp4"} if entry.get("clip") else set())


class Extras:
    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass
        self._store: Store = Store(hass, 1, f"{DOMAIN}.recipes")
        self._data: dict[str, Any] = {}
        self.folder = Path(hass.config.path(DOMAIN, "pictures"))

    async def load(self) -> None:
        self._data = await self._store.async_load() or {}

    @property
    def skipped(self) -> dict[str, int]:
        return self._data.get("skipped", {})

    async def set_skipped(self, value: dict[str, int]) -> None:
        self._data["skipped"] = value
        await self._store.async_save(self._data)

    def ingredients(self, recipe_id: int, updated: str) -> list[str] | None:
        """Zutaten eines eigenen Rezepts, falls sie für diesen Stand schon bekannt sind."""
        entry = self._data.get("index", {}).get(str(recipe_id))
        return entry[1] if entry and entry[0] == updated else None

    def is_own(self, recipe_id: int) -> bool:
        return str(recipe_id) in self._data.get("index", {})

    async def set_ingredients(self, new: dict[int, tuple[str, list[str]]], existing: set[int]) -> None:
        index = self._data.get("index", {})
        kept = {k: v for k, v in index.items() if int(k) in existing}
        if new or len(kept) != len(index):
            self._data["index"] = kept | {str(k): list(v) for k, v in new.items()}
            await self._store.async_save(self._data)

    def get(self, recipe_id: int) -> dict[str, Any]:
        return self._data.get("recipes", {}).get(str(recipe_id), {})

    async def put(self, recipe_id: int, **values: Any) -> None:
        entry = self._data.setdefault("recipes", {}).setdefault(str(recipe_id), {})
        old = _files(entry)
        entry.update(values)
        await self._store.async_save(self._data)
        await self._remove(old - _files(entry))

    async def set_versions(self, recipe_id: int, machine: Recipe, classic: Recipe) -> None:
        """Beide Versionen verknüpfen. Bilder bleiben nur, wenn die Schritte gleich geblieben sind."""
        steps = [{"title": s.title, "text": s.description} for s in classic.steps]
        sources = {s.title: s.source for s in reversed(machine.steps) if s.source}
        if not sources:  # klassische Version entstand aus der Maschinenversion
            for number, s in reversed(list(enumerate(classic.steps, 1))):
                if 0 < s.source <= len(machine.steps):
                    sources[machine.steps[s.source - 1].title] = number
        same = self.get(recipe_id).get("classic") == steps
        await self.put(recipe_id, classic=steps, basis=basis(machine), sources=sources,
                       **({} if same else {"pictures": []}))

    async def set_pictures(self, recipe_id: int, pictures: list[bytes | None]) -> None:
        names = [secrets.token_hex(16) if p else "" for p in pictures]

        def write() -> None:
            self.folder.mkdir(parents=True, exist_ok=True)
            for name, data in zip(names, pictures, strict=True):
                if data:
                    (self.folder / f"{name}.jpg").write_bytes(data)

        await self._hass.async_add_executor_job(write)
        await self.put(recipe_id, pictures=names)

    async def save_clip(self, recipe_id: int, chunks: Any) -> None:
        """Video in Stücken speichern. Erst wenn es vollständig ist, gehört es zum Rezept."""
        name = secrets.token_hex(16)
        part = self.folder / f"{name}.part"
        run = self._hass.async_add_executor_job
        await run(lambda: self.folder.mkdir(parents=True, exist_ok=True))
        try:
            file = await run(part.open, "wb")
            try:
                size = 0
                async for chunk in chunks:
                    size += len(chunk)
                    if size > MAX_VIDEO_BYTES:
                        raise ValueError("Das Video ist zu groß")
                    await run(file.write, chunk)
            finally:
                await run(file.close)
            if not self.get(recipe_id):  # inzwischen gelöscht
                return
            await run(part.rename, self.folder / f"{name}.mp4")
            await self.put(recipe_id, clip=name)
        finally:
            await run(lambda: part.unlink(missing_ok=True))

    async def remove(self, recipe_id: int) -> None:
        entry = self._data.get("recipes", {}).pop(str(recipe_id), None)
        if entry:
            await self._store.async_save(self._data)
            await self._remove(_files(entry))

    async def _remove(self, names: set[str]) -> None:
        def unlink() -> None:
            for name in names:
                (self.folder / name).unlink(missing_ok=True)

        if names:
            await self._hass.async_add_executor_job(unlink)

    def view(self, recipe_id: int, recipe: Recipe) -> dict[str, Any]:
        """Klassische Version und Bilder für die Karte."""
        entry = self.get(recipe_id)
        pictures = [f"{PICTURE_PATH}/{p}" if p else "" for p in entry.get("pictures", [])]
        steps = entry.get("classic", [])
        needed = uses(recipe, [f"{s['title']} {s['text']}" for s in steps])
        classic = [{**s, "uses": needed[n], "picture": pictures[n] if n < len(pictures) else ""} for n, s in enumerate(steps)]
        used: set[int] = set()
        machine = []
        for s in recipe.steps:
            number = entry.get("sources", {}).get(s.title, 0)
            fits = 0 < number <= len(pictures) and number not in used
            machine.append(pictures[number - 1] if fits else "")
            used.add(number)
        return {"classic": classic, "pictures": machine, "video": entry.get("video", ""),
                "clip": f"{PICTURE_PATH}/{entry['clip']}.mp4" if entry.get("clip") else "", "private": bool(entry.get("private")),
                "outdated": bool(classic) and entry.get("basis") != basis(recipe)}


class PictureView(HomeAssistantView):
    """Schrittbilder und Videos. Bild-Elemente senden keine Anmeldung, deshalb nicht erratbare Namen."""

    url = f"{PICTURE_PATH}/{{name}}"
    name = f"api:{DOMAIN}:picture"
    requires_auth = False

    async def get(self, request: web.Request, name: str) -> web.StreamResponse:
        extras: Extras = request.app["hass"].data[DOMAIN][DATA_EXTRAS]
        if not re.fullmatch(r"[0-9a-f]{32}(\.mp4)?", name):
            raise web.HTTPNotFound
        return web.FileResponse(extras.folder / (name if name.endswith(".mp4") else f"{name}.jpg"), headers={"Cache-Control": "private, max-age=86400"})


async def ensure_extras(hass: HomeAssistant) -> None:
    data = hass.data.setdefault(DOMAIN, {})
    if DATA_EXTRAS not in data:
        data[DATA_EXTRAS] = extras = Extras(hass)
        await extras.load()
        hass.http.register_view(PictureView())
