"""Config Flow: Lampe per Bluetooth finden und hinzufuegen."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.components.bluetooth import (
    BluetoothServiceInfoBleak,
    async_discovered_service_info,
)
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_ADDRESS, CONF_NAME

from .const import DOMAIN, NAME_PREFIX
from .device import NeewerDevice, NeewerError, NotConnectable
from .models import get_model


def _title(name: str, address: str) -> str:
    """Gleiche Modelle heissen gleich, daher das Adressende dazu."""
    return f"NEEWER {get_model(name).name} ({address[-5:].replace(':', '')})"


class NeewerConfigFlow(ConfigFlow, domain=DOMAIN):
    """Einrichtung einer Lampe."""

    VERSION = 1

    def __init__(self) -> None:
        self._names: dict[str, str] = {}
        self._address: str | None = None

    async def async_step_bluetooth(
        self, discovery_info: BluetoothServiceInfoBleak
    ) -> ConfigFlowResult:
        """Von Home Assistant gefundene Lampe."""
        await self.async_set_unique_id(discovery_info.address)
        self._abort_if_unique_id_configured()
        self._address = discovery_info.address
        self._names[discovery_info.address] = discovery_info.name
        self.context["title_placeholders"] = {
            "name": _title(discovery_info.name, discovery_info.address)
        }
        return await self.async_step_confirm()

    async def async_step_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Hinzufuegen bestaetigen."""
        assert self._address is not None
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = await self._test(self._address)
            if not errors:
                return self._create(self._address)
        else:
            self._set_confirm_only()
        return self.async_show_form(
            step_id="confirm",
            description_placeholders={
                "name": _title(self._names[self._address], self._address)
            },
            errors=errors,
        )

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Lampe aus der Liste waehlen."""
        errors: dict[str, str] = {}
        if user_input is not None:
            address = user_input[CONF_ADDRESS]
            await self.async_set_unique_id(address, raise_on_progress=False)
            self._abort_if_unique_id_configured()
            errors = await self._test(address)
            if not errors:
                return self._create(address)

        configured = self._async_current_ids(include_ignore=False)
        # Auch nur mitgehoerte Lampen zeigen: Der Verbindungstest erklaert dann,
        # was fehlt, statt dass die Lampe kommentarlos nicht erscheint.
        for info in async_discovered_service_info(self.hass, connectable=False):
            if info.name.startswith(NAME_PREFIX) and info.address not in configured:
                self._names[info.address] = info.name
        if not self._names:
            return self.async_abort(reason="no_devices_found")
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_ADDRESS): vol.In(
                        {a: _title(n, a) for a, n in self._names.items()}
                    )
                }
            ),
            errors=errors,
        )

    async def _test(self, address: str) -> dict[str, str]:
        device = NeewerDevice(self.hass, address, self._names[address])
        try:
            await device.read_state()
        except NotConnectable:
            return {"base": "not_connectable"}
        except NeewerError:
            return {"base": "cannot_connect"}
        finally:
            await device.close()
        return {}

    def _create(self, address: str) -> ConfigFlowResult:
        name = self._names[address]
        return self.async_create_entry(
            title=_title(name, address), data={CONF_ADDRESS: address, CONF_NAME: name}
        )
