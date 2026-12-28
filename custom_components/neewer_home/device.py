"""Bluetooth-Verbindung zu einer Lampe."""

from __future__ import annotations

import asyncio
import logging
import time
from collections import deque

from bleak.exc import BleakError
from bleak_retry_connector import BleakClientWithServiceCache, establish_connection
from homeassistant.components import bluetooth
from homeassistant.core import HomeAssistant

from . import protocol
from .const import NOTIFY_UUID, WRITE_UUID

_LOGGER = logging.getLogger(__name__)

WRITE_TIMEOUT = 5
STATE_TIMEOUT = 2
# So oft wird fuer eine Abfrage neu verbunden, wenn die Lampe nur einmal je
# Verbindung antwortet.
RECONNECT_INTERVAL = 300


class NeewerError(Exception):
    """Lampe nicht erreichbar oder antwortet nicht."""


class NotConnectable(NeewerError):
    """Kein Bluetooth-Empfaenger mit aktiver Verbindung sieht die Lampe."""


class NeewerDevice:
    """Haelt eine Verbindung offen; die Lampe erlaubt genau eine."""

    def __init__(self, hass: HomeAssistant, address: str, name: str) -> None:
        self.hass = hass
        self.address = address
        self.name = name
        self.frames: deque[str] = deque(maxlen=40)
        self._client: BleakClientWithServiceCache | None = None
        self._lock = asyncio.Lock()
        self._reader = protocol.FrameReader()
        self._answers_once = False
        self._last_answer = 0.0
        self._state: asyncio.Future[protocol.State] | None = None

    @property
    def connected(self) -> bool:
        return self._client is not None and self._client.is_connected

    async def _connect(self) -> BleakClientWithServiceCache:
        if self._client is not None and self._client.is_connected:
            return self._client
        ble_device = bluetooth.async_ble_device_from_address(
            self.hass, self.address, connectable=True
        )
        if ble_device is None:
            raise NotConnectable(f"{self.name} ist fuer keine aktive Verbindung erreichbar")
        self._reader.reset()
        client = await establish_connection(
            BleakClientWithServiceCache, ble_device, self.name, max_attempts=2
        )
        try:
            async with asyncio.timeout(WRITE_TIMEOUT):
                await client.start_notify(NOTIFY_UUID, self._on_notify)
        except BaseException:
            await self._drop(client)
            raise
        self._client = client
        return client

    async def _drop(self, client: BleakClientWithServiceCache) -> None:
        try:
            async with asyncio.timeout(WRITE_TIMEOUT):
                await client.disconnect()
        except (BleakError, TimeoutError, OSError) as err:
            _LOGGER.debug("%s: Trennen fehlgeschlagen: %s", self.name, err)

    def _on_notify(self, _char: object, data: bytearray) -> None:
        self.frames.append(f"< {bytes(data).hex()}")
        for cmd, payload in self._reader.feed(bytes(data)):
            if cmd != protocol.CMD_STATE:
                continue
            state = protocol.parse_state(payload)
            if state and self._state and not self._state.done():
                self._state.set_result(state)

    async def _write(self, frames: tuple[bytes, ...]) -> None:
        client = await self._connect()
        for frame in frames:
            self.frames.append(f"> {frame.hex()}")
            # Ohne Frist haengt ein unbestaetigter Schreibvorgang fuer immer.
            async with asyncio.timeout(WRITE_TIMEOUT):
                await client.write_gatt_char(WRITE_UUID, frame, response=True)

    async def _run(self, *frames: bytes) -> None:
        try:
            await self._write(frames)
        except (BleakError, TimeoutError, OSError) as err:
            await self._close()
            raise NeewerError(str(err) or type(err).__name__) from err

    async def send(self, *frames: bytes) -> None:
        """Befehle der Reihe nach senden."""
        async with self._lock:
            reused = self.connected
            try:
                await self._run(*frames)
            except NotConnectable:
                raise
            except NeewerError:
                # Nur eine bestehende Verbindung kann unbemerkt abgerissen sein.
                if not reused:
                    raise
                await self._run(*frames)

    async def read_state(self) -> protocol.State | None:
        """Zustand abfragen; None, wenn die Lampe die Abfrage nicht beantwortet.

        Manche Lampen (belegt: NF04) antworten nur auf die erste Abfrage einer
        Verbindung. Dann wird gelegentlich neu verbunden, statt bei jeder Abfrage.
        """
        async with self._lock:
            reused = self.connected
            if reused and self._answers_once:
                if time.monotonic() - self._last_answer < RECONNECT_INTERVAL:
                    return None
                await self._close()
                reused = False
            state = await self._query(protocol.query())
            if state is None:
                state = await self._query(protocol.query(current_only=True))
            if state is None and reused:
                await self._close()
                state = await self._query(protocol.query())
                self._answers_once = state is not None
            if state is not None:
                self._last_answer = time.monotonic()
            return state

    async def _query(self, frame: bytes) -> protocol.State | None:
        self._state = asyncio.get_running_loop().create_future()
        try:
            await self._run(frame)
            async with asyncio.timeout(STATE_TIMEOUT):
                return await self._state
        except TimeoutError:
            return None
        finally:
            self._state = None

    async def _close(self) -> None:
        client, self._client = self._client, None
        if client is not None:
            await self._drop(client)

    async def close(self) -> None:
        """Verbindung freigeben."""
        async with self._lock:
            await self._close()
