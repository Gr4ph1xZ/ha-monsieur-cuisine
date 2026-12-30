"""Hochgeladene Fotos kurz aufheben, bis sie ausgewertet sind."""
from __future__ import annotations

import logging
import re
import secrets
import time
from pathlib import Path
from typing import Any

from aiohttp import web

from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from .const import DATA_PHOTOS, DOMAIN, MAX_PHOTO_BYTES, PHOTO_PATH
from .mcbridge.photo import clean_photo

_LOGGER = logging.getLogger(__name__)
_ID = re.compile(r"[0-9a-f]{32}")
_KEEP_SECONDS = 7 * 86400  # so lange lässt sich ein fehlgeschlagenes Rezept wiederholen


class Photos:
    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass
        self._folder = Path(hass.config.path(DOMAIN, "photos"))

    async def save(self, data: bytes) -> str:
        name = secrets.token_hex(16)

        def write() -> None:
            picture = clean_photo(data)
            self._folder.mkdir(parents=True, exist_ok=True)
            for old in self._folder.glob("*.jpg"):
                if time.time() - old.stat().st_mtime > _KEEP_SECONDS:
                    old.unlink(missing_ok=True)
            (self._folder / f"{name}.jpg").write_bytes(picture)

        await self._hass.async_add_executor_job(write)
        return name

    async def load(self, names: list[str]) -> list[bytes]:
        def read() -> list[bytes]:
            return [(self._folder / f"{n}.jpg").read_bytes() for n in names if _ID.fullmatch(n)]

        try:
            found = await self._hass.async_add_executor_job(read)
        except FileNotFoundError as err:
            raise HomeAssistantError("Das Foto ist nicht mehr da. Bitte noch einmal aufnehmen.") from err
        if not found:
            raise HomeAssistantError("Bitte mindestens ein Foto angeben.")
        return found

    async def remove(self, names: list[str]) -> None:
        def delete() -> None:
            for n in names:
                if _ID.fullmatch(n):
                    (self._folder / f"{n}.jpg").unlink(missing_ok=True)

        await self._hass.async_add_executor_job(delete)


class PhotoView(HomeAssistantView):
    """Nimmt ein Foto aus der Karte entgegen. Nur für angemeldete Nutzer."""

    url = PHOTO_PATH
    name = f"api:{DOMAIN}:photo"

    async def post(self, request: web.Request) -> web.Response:
        if (request.content_length or 0) > MAX_PHOTO_BYTES:
            return self.json_message("Das Foto ist zu groß", 413)
        data = await request.read()
        if len(data) > MAX_PHOTO_BYTES:
            return self.json_message("Das Foto ist zu groß", 413)
        photos: Photos = request.app["hass"].data[DOMAIN][DATA_PHOTOS]
        try:
            return self.json({"id": await photos.save(data)})
        except (OSError, ValueError, SyntaxError) as err:
            _LOGGER.debug("MC: Foto nicht lesbar: %s", err)
            return self.json_message("Dieses Bild lässt sich nicht lesen", 400)


async def snapshot(hass: HomeAssistant, entity_id: str) -> bytes:
    """Aktuelles Bild einer Kamera oder Bild-Entität, z. B. aus dem Kühlschrank."""
    state = hass.states.get(entity_id)
    if state is None or state.state == "unavailable":
        raise HomeAssistantError(f"{entity_id} ist gerade nicht erreichbar.")
    data: Any = None
    if entity_id.startswith("camera."):
        from homeassistant.components.camera import async_get_image

        data = (await async_get_image(hass, entity_id, timeout=20)).content
    elif component := hass.data.get("image"):
        if entity := component.get_entity(entity_id):
            data = await entity.async_image()
    if not data:
        raise HomeAssistantError(f"{entity_id} liefert gerade kein Bild.")
    return data


def ensure_photos(hass: HomeAssistant) -> None:
    data = hass.data.setdefault(DOMAIN, {})
    if DATA_PHOTOS not in data:
        data[DATA_PHOTOS] = Photos(hass)
        hass.http.register_view(PhotoView())
