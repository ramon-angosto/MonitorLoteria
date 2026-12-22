"""Download and validate one draw for all its sensors."""
import asyncio
from datetime import datetime
import logging
from zoneinfo import ZoneInfo

import aiohttp
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DEFAULT_SCAN_INTERVAL, DOMAIN, GAME_NAVIDAD
from .draw import BASE_URL, FILES, Draw, parse_file

_LOGGER = logging.getLogger(__name__)


class DrawCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry, game):
        super().__init__(hass, _LOGGER, name=f"{DOMAIN}_{game}",
                         config_entry=entry, update_interval=DEFAULT_SCAN_INTERVAL)
        self.game = game
        self.session = async_get_clientsession(hass)
        self.tz = ZoneInfo("Europe/Madrid")

    async def _read(self, name, year):
        url = f"{BASE_URL}{self.game}/{name}.js"
        async with self.session.get(url, timeout=aiohttp.ClientTimeout(total=15)) as response:
            response.raise_for_status()
            return parse_file(name, await response.text(encoding="latin1"), year)

    async def _async_update_data(self):
        now = datetime.now(self.tz)
        start = (12, 22) if self.game == GAME_NAVIDAD else (1, 6)
        if (now.month, now.day) < start:
            return now.year, "pendiente", None
        try:
            files = await asyncio.gather(*(self._read(n, now.year) for n in FILES[self.game]))
            draw = Draw(self.game, *files)
        except (ValueError, aiohttp.ClientError, TimeoutError) as err:
            raise UpdateFailed(f"No se pudo validar el sorteo de {now.year}: {err}") from err
        return now.year, "completo" if draw.complete else "en_curso", draw
