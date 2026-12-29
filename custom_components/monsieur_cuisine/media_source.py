"""Videobilder für die KI bereitstellen (nur intern und nur, solange sie gebraucht werden)."""
from __future__ import annotations

from homeassistant.components.media_source import MediaSource, MediaSourceItem, PlayMedia, Unresolvable
from homeassistant.core import HomeAssistant

from .const import DATA_FRAMES, DOMAIN


async def async_get_media_source(hass: HomeAssistant) -> FrameSource:
    return FrameSource(hass)


class FrameSource(MediaSource):
    """Löst ``media-source://monsieur_cuisine/<Kennung>`` zu einer Bilddatei auf."""

    name = "Monsieur Cuisine"

    def __init__(self, hass: HomeAssistant) -> None:
        super().__init__(DOMAIN)
        self.hass = hass

    async def async_resolve_media(self, item: MediaSourceItem) -> PlayMedia:
        path = self.hass.data.get(DOMAIN, {}).get(DATA_FRAMES, {}).get(item.identifier)
        if path is None:
            raise Unresolvable("Bild nicht mehr vorhanden")
        return PlayMedia("", "image/jpeg", path=path)
