"""Regelmaessige Zustandsabfrage."""

from __future__ import annotations

import logging
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DOMAIN
from .device import NeewerDevice, NeewerError
from .protocol import State

_LOGGER = logging.getLogger(__name__)


class NeewerCoordinator(DataUpdateCoordinator[State | None]):
    """Fragt die Lampe ab; sie meldet Aenderungen nicht von selbst."""

    def __init__(
        self, hass: HomeAssistant, entry: ConfigEntry, device: NeewerDevice
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {device.name}",
            update_interval=timedelta(seconds=30),
        )
        self.device = device

    async def _async_update_data(self) -> State | None:
        try:
            return await self.device.read_state()
        except NeewerError as err:
            raise UpdateFailed(str(err)) from err
