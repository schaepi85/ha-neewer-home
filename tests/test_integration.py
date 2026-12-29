"""Ablauf in Home Assistant mit simulierter Lampe."""
import json
import time
from pathlib import Path
from unittest.mock import patch

import pytest
from bleak.backends.device import BLEDevice
from bleak.backends.scanner import AdvertisementData
from bleak.exc import BleakError
from habluetooth import BluetoothServiceInfoBleak
from homeassistant.config_entries import SOURCE_BLUETOOTH, SOURCE_USER, ConfigEntryState
from homeassistant.const import CONF_ADDRESS, CONF_NAME
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.neewer_home import protocol as p
from custom_components.neewer_home.const import DOMAIN, NOTIFY_UUID, WRITE_UUID
from custom_components.neewer_home.diagnostics import async_get_config_entry_diagnostics
from custom_components.neewer_home.scenes import NF04_SCENES

ADDR = "AA:BB:CC:DD:EE:FF"
NS03 = "NH-PD20250145"
UNKNOWN = "NH-PD20259999"
MOD = "custom_components.neewer_home"
COMPONENT = Path(__file__).parents[1] / "custom_components/neewer_home"


class FakeLight:
    """Lampe, die Befehle ausfuehrt und ihren Zustand meldet."""

    def __init__(self):
        self.is_connected = True
        self.on, self.level, self.hue, self.sat, self.scene = True, 47, 119, 100, 0
        self.mode = 2
        self.answers = True
        self.once = self.answered = False
        self.kelvin = 27
        self.fail = 0
        self.connects = self.disconnects = 0
        self.written = []

    async def start_notify(self, uuid, callback):
        assert uuid == NOTIFY_UUID
        self.notify = callback

    async def disconnect(self):
        self.is_connected = False
        self.disconnects += 1

    async def write_gatt_char(self, uuid, frame, response):
        assert uuid == WRITE_UUID and response
        if self.fail:
            self.fail -= 1
            raise BleakError("weg")
        self.written.append(frame)
        [(cmd, data)] = p.FrameReader().feed(frame)
        if cmd == p.CMD_POWER:
            self.on = data[0] == 1
        elif cmd == p.CMD_BRIGHTNESS:
            self.level = data[1]
        elif cmd == p.CMD_COLOR:
            self.mode, self.level = 2, data[0]
            self.hue, self.sat = int.from_bytes(data[4:6], "big"), data[6]
        elif cmd == p.CMD_TEMPERATURE:
            self.mode, self.level, self.kelvin = 1, data[0], data[2]
        elif cmd == p.CMD_EFFECT:
            self.mode, self.scene = (3 if data[7] < 0xF0 else 9), data[7]
        elif cmd == p.CMD_SCENE:
            self.scene = int.from_bytes(data[:2], "big")
            if data[4] == 1:
                self.mode, self.level = 3, data[2]
                self.colors = data[17] if len(data) > 17 else 0
        elif cmd == p.CMD_QUERY and self.answers and not (self.once and self.answered):
            self.answered = True
            report = p.build(p.CMD_STATE, bytes([self.mode, 0, 3, 0, 1 if self.on else 2, 0,
                0, 8, 2, self.level, 0, 1, 100, *self.hue.to_bytes(2, "big"), self.sat,
                0, 4, 1, self.level, 0, self.kelvin,
                0, 5, 3, 0, self.scene, self.level, 0]))
            self.notify(None, bytearray(report[:20]))
            self.notify(None, bytearray(report[20:]))


@pytest.fixture
def lamp(enable_bluetooth):
    fake = FakeLight()

    async def connect(*args, **kwargs):
        fake.connects += 1
        fake.answered = False
        fake.is_connected = True
        return fake

    with (
        patch(f"{MOD}.device.establish_connection", side_effect=connect),
        patch(f"{MOD}.device.bluetooth.async_ble_device_from_address",
              return_value=BLEDevice(ADDR, NS03, {})) as find,
    ):
        fake.find = find
        yield fake


def info(name=NS03):
    adv = AdvertisementData(name, {}, {}, [], None, -50, ())
    return BluetoothServiceInfoBleak(name=name, address=ADDR, rssi=-50, manufacturer_data={},
        service_data={}, service_uuids=[], source="local", device=BLEDevice(ADDR, name, {}),
        advertisement=adv, connectable=False, time=time.monotonic(), tx_power=None)


async def setup(hass, name=NS03):
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDR, title="Lampe",
                            data={CONF_ADDRESS: ADDR, CONF_NAME: name})
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def light(hass):
    [state] = hass.states.async_all("light")
    return state


async def turn(hass, action, **data):
    await hass.services.async_call(
        "light", f"turn_{action}", {"entity_id": light(hass).entity_id, **data}, blocking=True)


async def test_control(hass, lamp):
    entry = await setup(hass)
    state = light(hass)
    assert state.state == "on"
    assert state.attributes["brightness"] == 120
    assert state.attributes["hs_color"] == (119, 100)

    await turn(hass, "off")
    assert light(hass).state == "off" and not lamp.on
    await turn(hass, "on", hs_color=[240, 80], brightness=255)
    assert (lamp.on, lamp.hue, lamp.sat, lamp.level) == (True, 240, 80, 100)
    await turn(hass, "on", brightness=128)
    assert lamp.level == 50
    await turn(hass, "on", effect="Halloween")
    assert (lamp.mode, lamp.scene) == (3, 0x3F)
    await entry.runtime_data.async_refresh()
    assert light(hass).attributes["effect"] == "Halloween"
    await turn(hass, "on", effect="off")
    assert lamp.mode == 2 and lamp.hue == 240

    assert lamp.connects == 1
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["frames"] and ADDR not in str(diag)

    await hass.config_entries.async_unload(entry.entry_id)
    assert lamp.disconnects == 1


async def test_white(hass, lamp):
    entry = await setup(hass, "NH-PD20250051")
    await turn(hass, "on", color_temp_kelvin=4000, brightness=255)
    assert (lamp.mode, lamp.kelvin, lamp.level) == (1, 40, 100)
    lamp.kelvin = 65
    await entry.runtime_data.async_refresh()
    attrs = light(hass).attributes
    assert attrs["color_mode"] == "color_temp" and attrs["color_temp_kelvin"] == 6500


async def test_warm_white_mixed_from_color(hass, lamp):
    entry = await setup(hass, "NH-PD20250051")
    assert light(hass).attributes["min_color_temp_kelvin"] == 2000
    await turn(hass, "on", color_temp_kelvin=2000, brightness=255)
    assert (lamp.mode, lamp.hue, lamp.sat, lamp.level) == (2, 30, 75, 100)
    # Die Lampe meldet eine Farbe; in HA bleibt es eine Farbtemperatur.
    await entry.runtime_data.async_refresh()
    attrs = light(hass).attributes
    assert (attrs["color_mode"], attrs["color_temp_kelvin"]) == ("color_temp", 2000)
    # Dazwischen das waermste Weiss, angezeigt wird die verlangte Temperatur.
    await turn(hass, "on", color_temp_kelvin=2500)
    assert (lamp.mode, lamp.kelvin) == (1, 27)
    await entry.runtime_data.async_refresh()
    assert light(hass).attributes["color_temp_kelvin"] == 2500
    await turn(hass, "on", color_temp_kelvin=2700)
    await entry.runtime_data.async_refresh()
    assert light(hass).attributes["color_temp_kelvin"] == 2700
    # Dieselbe Farbe, aber als Farbe gewaehlt oder von aussen eingestellt.
    await turn(hass, "on", hs_color=[30, 75])
    await entry.runtime_data.async_refresh()
    assert light(hass).attributes["color_mode"] == "hs"
    await turn(hass, "on", color_temp_kelvin=2000)
    lamp.hue = 200
    await entry.runtime_data.async_refresh()
    assert light(hass).attributes["color_mode"] == "hs"

async def test_scenes(hass, lamp):
    entry = await setup(hass, "NH-PD20250051")
    await turn(hass, "off")
    # Farbe daneben kommt z. B. von Adaptive Lighting und darf nicht gewinnen.
    await turn(hass, "on", effect="colorful", brightness=128, color_temp_kelvin=4000)
    assert (lamp.on, lamp.mode, lamp.scene, lamp.level) == (True, 3, 25, 50)
    assert lamp.colors  # sonst bleibt die echte Lampe dunkel
    lamp.scene, lamp.level = 73, 20
    await entry.runtime_data.async_refresh()
    attrs = light(hass).attributes
    assert (attrs["effect"], attrs["brightness"]) == ("las_vegas", 51)
    await turn(hass, "on", color_temp_kelvin=4000)
    assert lamp.mode == 1 and light(hass).attributes["effect"] == "off"


def test_scene_names_translated():
    for name in ("strings.json", "translations/en.json", "translations/de.json"):
        data = json.loads((COMPONENT / name).read_text())
        states = data["entity"]["light"]["light"]["state_attributes"]["effect"]["state"]
        assert list(states) == ["off", *NF04_SCENES]


async def test_lamp_answers_once_per_connection(hass, lamp):
    lamp.once = True
    entry = await setup(hass)
    lamp.on = False
    with patch(f"{MOD}.device.STATE_TIMEOUT", 0.01):
        await entry.runtime_data.async_refresh()
        assert light(hass).state == "off" and lamp.connects == 2
        await entry.runtime_data.async_refresh()
        assert lamp.connects == 2
        lamp.on = True
        with patch(f"{MOD}.device.RECONNECT_INTERVAL", 0):
            await entry.runtime_data.async_refresh()
    assert light(hass).state == "on" and lamp.connects == 3


async def test_external_change(hass, lamp):
    entry = await setup(hass)
    lamp.on = False
    await entry.runtime_data.async_refresh()
    assert light(hass).state == "off"


async def test_reconnects_once(hass, lamp):
    await setup(hass)
    lamp.fail = 1
    await turn(hass, "off")
    assert lamp.connects == 2 and not lamp.on
    lamp.fail = 9
    with pytest.raises(HomeAssistantError):
        await turn(hass, "on")
    assert light(hass).state == "off"


async def test_unavailable_when_gone(hass, lamp):
    entry = await setup(hass)
    lamp.is_connected = False
    lamp.find.return_value = None
    await entry.runtime_data.async_refresh()
    assert light(hass).state == "unavailable"


async def test_unknown_model_without_state(hass, lamp):
    lamp.answers = False
    with patch(f"{MOD}.device.STATE_TIMEOUT", 0.01):
        await setup(hass, UNKNOWN)
    state = light(hass)
    assert state.state == "unknown" and state.attributes["assumed_state"]
    assert "effect_list" not in state.attributes
    await turn(hass, "on", hs_color=[10, 100])
    assert light(hass).state == "on"


async def test_retry_when_unreachable(hass, lamp):
    lamp.find.return_value = None
    entry = await setup(hass)
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_flow_discovery(hass, lamp):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_BLUETOOTH}, data=info())
    assert result["step_id"] == "confirm"
    found, lamp.find.return_value = lamp.find.return_value, None
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["errors"] == {"base": "not_connectable"}
    lamp.find.return_value = found
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {CONF_ADDRESS: ADDR, CONF_NAME: NS03}
    await hass.async_block_till_done()


async def test_flow_user(hass, lamp):
    with patch(f"{MOD}.config_flow.async_discovered_service_info", return_value=[]):
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["reason"] == "no_devices_found"
    with patch(f"{MOD}.config_flow.async_discovered_service_info", return_value=[info(UNKNOWN)]):
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_ADDRESS: ADDR})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
