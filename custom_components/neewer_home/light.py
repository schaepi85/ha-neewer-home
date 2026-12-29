"""Licht-Entitaet."""

from __future__ import annotations

from typing import Any

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_COLOR_TEMP_KELVIN,
    ATTR_EFFECT,
    ATTR_HS_COLOR,
    EFFECT_OFF,
    ColorMode,
    LightEntity,
    LightEntityFeature,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import NeewerConfigEntry, protocol
from .const import DOMAIN, MANUFACTURER
from .coordinator import NeewerCoordinator
from .device import NeewerError
from .models import get_model, product_id


async def async_setup_entry(
    hass: HomeAssistant,
    entry: NeewerConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Lampe anlegen."""
    async_add_entities([NeewerLight(entry.runtime_data)])


class NeewerLight(CoordinatorEntity[NeewerCoordinator], LightEntity):
    """Eine NEEWER-Home-Lampe."""

    _attr_has_entity_name = True
    _attr_name = None
    _attr_translation_key = "light"
    _attr_color_mode = ColorMode.HS
    _attr_supported_color_modes = {ColorMode.HS}

    def __init__(self, coordinator: NeewerCoordinator) -> None:
        super().__init__(coordinator)
        device = coordinator.device
        self._model = get_model(device.name)
        self._attr_unique_id = device.address
        self._attr_device_info = DeviceInfo(
            connections={(CONNECTION_BLUETOOTH, device.address)},
            identifiers={(DOMAIN, device.address)},
            manufacturer=MANUFACTURER,
            model=self._model.name,
            model_id=product_id(device.name),
        )
        self._attr_brightness = 255
        self._attr_hs_color = (0.0, 0.0)
        self._effects = {n: num for n, (num, _) in self._model.effects.items()}
        self._effects |= {n: num for n, (num, _) in self._model.scenes.items()}
        if self._effects:
            self._attr_supported_features = LightEntityFeature.EFFECT
            self._attr_effect_list = [EFFECT_OFF, *self._effects]
            self._attr_effect = EFFECT_OFF
        # Lampen, die keinen Zustand melden, werden nach dem letzten Befehl gefuehrt.
        self._attr_assumed_state = coordinator.data is None
        if self._model.kelvin:
            self._attr_supported_color_modes = {ColorMode.HS, ColorMode.COLOR_TEMP}
            self._attr_min_color_temp_kelvin, self._attr_max_color_temp_kelvin = (
                self._model.kelvin
            )
            if self._model.warm:
                self._attr_min_color_temp_kelvin = self._model.warm[0]
        # Verlangte Farbtemperatur unterhalb des Weisskanals und was die Lampe
        # dafuer meldet: (Kelvin, Farbe oder waermstes Weiss).
        self._warm: tuple[int, tuple[float, float] | int] | None = None
        self._apply(coordinator.data)

    @callback
    def _handle_coordinator_update(self) -> None:
        self._apply(self.coordinator.data)
        super()._handle_coordinator_update()

    def _apply(self, state: protocol.State | None) -> None:
        if state is None:
            return
        self._attr_assumed_state = False
        if state.on is not None:
            self._attr_is_on = state.on
        if state.brightness:
            self._attr_brightness = max(1, round(state.brightness * 255 / 100))
        if self._warm and self._warm[1] in (state.hs, state.kelvin):
            self._attr_color_temp_kelvin = self._warm[0]
            self._attr_color_mode = ColorMode.COLOR_TEMP
        elif state.hs is not None:
            self._attr_hs_color = state.hs
            self._attr_color_mode = ColorMode.HS
        elif state.kelvin is not None and self._model.kelvin:
            self._attr_color_temp_kelvin = state.kelvin
            self._attr_color_mode = ColorMode.COLOR_TEMP
        if not self._effects:
            return
        if state.mode in (protocol.MODE_COLOR, protocol.MODE_WHITE):
            self._attr_effect = EFFECT_OFF
        elif state.scene is not None:
            self._attr_effect = next(
                (n for n, num in self._effects.items() if num == state.scene),
                self._attr_effect,
            )
        elif state.mode != protocol.MODE_OFF and self._attr_effect == EFFECT_OFF:
            # Ein anderer Modus laeuft, den die Lampe nicht genauer benennt.
            self._attr_effect = None

    async def _send(self, *frames: bytes) -> None:
        try:
            await self.coordinator.device.send(*frames)
        except NeewerError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="command_failed",
                translation_placeholders={"error": str(err)},
            ) from err

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Einschalten und bei Bedarf Farbe, Helligkeit oder Effekt setzen."""
        level = kwargs.get(ATTR_BRIGHTNESS, self._attr_brightness) or 255
        percent = max(1.0, level * 100 / 255)
        hs = kwargs.get(ATTR_HS_COLOR)
        kelvin = kwargs.get(ATTR_COLOR_TEMP_KELVIN)
        effect = kwargs.get(ATTR_EFFECT)
        frames = [] if self.is_on else [protocol.power(True)]
        if effect == EFFECT_OFF and hs is None and kelvin is None:
            hs = self._attr_hs_color
        if effect in self._effects:
            # Ein Effekt geht vor: Adaptive Lighting haengt beim Einschalten
            # von sich aus eine Farbe an.
            hs = kelvin = None
        warm = self._model.warm_color(kelvin) if kelvin is not None else None
        if hs is not None:
            frames.append(protocol.color(*hs, percent))
        elif warm is not None:
            frames.append(protocol.color(*warm, percent))
        elif kelvin is not None:
            white = max(kelvin, self._model.kelvin[0]) if self._model.kelvin else kelvin
            frames.append(protocol.temperature(white, percent))
        elif effect in self._model.effects:
            frames.append(protocol.effect(*self._model.effects[effect], percent))
        elif effect in self._model.scenes:
            number, content = self._model.scenes[effect]
            frames.append(protocol.scene(number, percent, content))
        elif ATTR_BRIGHTNESS in kwargs:
            frames.append(protocol.brightness(percent))
        await self._send(*(frames or [protocol.power(True)]))

        self._attr_is_on = True
        self._attr_brightness = level
        if hs is not None or kelvin is not None or effect in self._effects:
            self._warm = None
            if hs is None and kelvin is not None and self._model.kelvin:
                white = self._model.kelvin[0]
                if kelvin < white:
                    self._warm = (kelvin, warm or white)
        if hs is not None:
            self._attr_hs_color = hs
            self._attr_color_mode = ColorMode.HS
        elif kelvin is not None:
            self._attr_color_temp_kelvin = kelvin
            self._attr_color_mode = ColorMode.COLOR_TEMP
        if effect in self._effects:
            self._attr_effect = effect
        elif self._effects and (hs is not None or kelvin is not None):
            self._attr_effect = EFFECT_OFF
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Ausschalten."""
        await self._send(protocol.power(False))
        self._attr_is_on = False
        self.async_write_ha_state()
