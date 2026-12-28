"""NEEWER-Home-Lampen lokal per Bluetooth, ohne App und ohne Cloud."""

from __future__ import annotations

import asyncio

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS, CONF_NAME, Platform
from homeassistant.core import HomeAssistant, SupportsResponse

from . import protocol
from .coordinator import NeewerCoordinator
from .device import NeewerDevice

PLATFORMS = [Platform.LIGHT]

type NeewerConfigEntry = ConfigEntry[NeewerCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: NeewerConfigEntry) -> bool:
    """Lampe einrichten."""
    device = NeewerDevice(hass, entry.data[CONF_ADDRESS], entry.data[CONF_NAME])
    coordinator = NeewerCoordinator(hass, entry, device)
    try:
        await coordinator.async_config_entry_first_refresh()
    except BaseException:
        await device.close()
        raise
    entry.runtime_data = coordinator

    async def _versuch(call):  # nur auf dem Versuchszweig
        kind = int(call.data["kind"])
        frame = protocol.build(kind, bytes.fromhex(call.data["data"]))
        await device.send(frame)
        await asyncio.sleep(0.7)
        await device.close()
        await device.read_state()
        return {"frame": frame.hex(), "frames": list(device.frames)[-6:]}

    hass.services.async_register(
        "neewer_home", "versuch", _versuch, supports_response=SupportsResponse.ONLY
    )
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: NeewerConfigEntry) -> bool:
    """Lampe entladen und die Verbindung freigeben."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        await entry.runtime_data.device.close()
    return unloaded
