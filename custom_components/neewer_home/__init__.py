"""NEEWER-Home-Lampen lokal per Bluetooth, ohne App und ohne Cloud."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS, CONF_NAME, Platform
from homeassistant.core import HomeAssistant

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
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: NeewerConfigEntry) -> bool:
    """Lampe entladen und die Verbindung freigeben."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        await entry.runtime_data.device.close()
    return unloaded
