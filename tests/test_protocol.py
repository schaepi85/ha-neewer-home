"""Paketbau und -auswertung gegen die Beispiele der Protokollbeschreibung."""
from custom_components.neewer_home import protocol as p
from custom_components.neewer_home.scenes import FLOW, NF04_SCENES, Scene

REPORT = bytes.fromhex(
    "7a09003502"
    "0003000100"
    "000a09640001000100320000"
    "0008022f000119007764"
    "00050300316400"
    "000b0401006400323201004064"
    "0003056400"
    "1d"
)


def test_documented_frames():
    assert p.power(True).hex() == "7a0a010186"
    assert p.query().hex() == "7a08010083"
    assert p.brightness(80).hex() == "7a0b03005000d8"
    assert p.color(240, 100, 80).hex() == "7a0d000a5000016400f0640001009b"
    assert p.effect(0xFC, 0, 60).hex() == "7a0f00113c000101000000fc3200003201640000" "3fdc"


def test_limits():
    assert p.color(360, 100, 100)[8:10] == b"\x00\x00"
    assert p.brightness(150)[4:6] == bytes([100, 0])
    assert p.brightness(33.33)[4:6] == bytes([33, 3])


def test_state_report():
    [(cmd, data)] = p.FrameReader().feed(REPORT)
    assert cmd == p.CMD_STATE
    assert p.parse_state(data) == p.State(2, True, 47.0, (119.0, 100.0), None)


def test_white():
    assert p.temperature(4500, 60)[3:-1] == bytes([60, 0, 45, 0, 1, 0])
    state = p.parse_state(bytes.fromhex("01" "0003000100" "00040114001b"))
    assert state == p.State(1, True, 20.0, None, None, 2700)


def test_scene_report():
    state = p.parse_state(bytes.fromhex("03" "0003000200" "00050300316400"))
    assert state == p.State(3, False, 100.0, None, 0x31)


def test_scene():
    # Aufbau an der NF04 durch Hinsehen bestaetigt.
    content = Scene(FLOW, 50, ((0, 100, 100), (290, 80, 60)))
    assert p.scene(73, 55.5, content)[4:-1].hex() == (
        "0049" "3705" "01" "000000" "040332" "000000000000" "02" "64000064" "3c012250"
    )


def test_scene_content_in_range():
    for content in NF04_SCENES.values():
        assert 1 <= len(content.colors) <= 8 and 0 < content.speed <= 100
        assert max(light for _, _, light in content.colors) >= 60
        for hue, saturation, light in content.colors:
            assert 0 <= hue < 360 and 0 <= saturation <= 100 and 0 < light <= 100


def test_reader_split_and_garbage():
    reader = p.FrameReader()
    assert reader.feed(b"\x00\x01" + REPORT[:20]) == []
    assert len(reader.feed(REPORT[20:] + p.power(True))) == 2
    broken = bytearray(p.power(True))
    broken[-1] ^= 1
    assert reader.feed(bytes(broken)) == []
    assert reader.feed(p.power(True)) == [(p.CMD_POWER, b"\x01")]


def test_truncated_state():
    assert p.parse_state(b"") is None
    assert p.parse_state(bytes.fromhex("0200ff02")) == p.State(2)
