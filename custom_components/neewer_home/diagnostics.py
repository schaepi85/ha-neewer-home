"""Diagnose-Daten fuer Fehler- und Testberichte, ohne Bluetooth-Adresse."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from homeassistant.core import HomeAssistant

from . import NeewerConfigEntry
from .models import get_model


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: NeewerConfigEntry
) -> dict[str, Any]:
    """Modell, letzter Zustand und die letzten Rohpakete."""
    coordinator = entry.runtime_data
    device = coordinator.device
    model = get_model(device.name)
    return {
        "bluetooth_name": device.name,
        "model": model.name,
        "known_model": model.known,
        "connected": device.connected,
        "last_update_success": coordinator.last_update_success,
        "state": asdict(coordinator.data) if coordinator.data else None,
        "frames": list(device.frames),
    }
