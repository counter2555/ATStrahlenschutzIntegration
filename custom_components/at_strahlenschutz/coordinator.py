"""Data update coordinator for the Strahlenschutz Österreich integration."""

from __future__ import annotations

import asyncio
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.loader import async_get_integration

from .api import MeasurementSnapshot, StrahlenschutzClient, StrahlenschutzError
from .const import CONF_STATIONS, DEFAULT_SCAN_INTERVAL, DOMAIN, USER_AGENT_TEMPLATE

_LOGGER = logging.getLogger(__name__)

type StrahlenschutzConfigEntry = ConfigEntry[StrahlenschutzCoordinator]


async def async_create_client(hass: HomeAssistant) -> StrahlenschutzClient:
    """Create an API client that identifies itself with a descriptive User-Agent."""
    integration = await async_get_integration(hass, DOMAIN)
    user_agent = USER_AGENT_TEMPLATE.format(version=integration.version or "unknown")
    return StrahlenschutzClient(async_get_clientsession(hass), user_agent)


class StrahlenschutzCoordinator(DataUpdateCoordinator[MeasurementSnapshot]):
    """Fetch the current measurements of all Austrian stations."""

    config_entry: StrahlenschutzConfigEntry

    def __init__(self, hass: HomeAssistant, entry: StrahlenschutzConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=DEFAULT_SCAN_INTERVAL,
        )
        self.client: StrahlenschutzClient | None = None
        self.altitudes: dict[str, int | None] = {}

    async def _async_setup(self) -> None:
        """Load static station details (altitude) once; failures are not fatal."""
        self.client = await async_create_client(self.hass)
        station_ids: list[str] = self.config_entry.options.get(CONF_STATIONS, [])
        results = await asyncio.gather(
            *(self.client.async_get_station(sid) for sid in station_ids),
            return_exceptions=True,
        )
        for station_id, result in zip(station_ids, results, strict=True):
            if isinstance(result, BaseException):
                _LOGGER.debug("Could not load details of %s: %s", station_id, result)
                continue
            self.altitudes[station_id] = result.altitude

    async def _async_update_data(self) -> MeasurementSnapshot:
        if self.client is None:
            self.client = await async_create_client(self.hass)
        try:
            return await self.client.async_get_current()
        except StrahlenschutzError as err:
            raise UpdateFailed(str(err)) from err
