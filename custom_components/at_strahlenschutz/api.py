"""Client for the Austrian radiation early warning system (Meldebild)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import aiohttp

from .const import CURRENT_URL, STATION_API_URL

REQUEST_TIMEOUT = aiohttp.ClientTimeout(total=30)


class StrahlenschutzError(Exception):
    """Base error for the API client."""


class StrahlenschutzConnectionError(StrahlenschutzError):
    """Raised when the API cannot be reached."""


class StrahlenschutzResponseError(StrahlenschutzError):
    """Raised when the API returns unexpected data."""


@dataclass(frozen=True, slots=True)
class StationMeasurement:
    """A single station with its latest measurement."""

    station_id: str
    name: str
    value: int | None
    """Ambient dose equivalent rate in nSv/h, ``None`` if the station is offline."""
    map_x: int | None = None
    map_y: int | None = None


@dataclass(frozen=True, slots=True)
class MeasurementSnapshot:
    """All current measurements published at one point in time."""

    timestamp: datetime
    stations: dict[str, StationMeasurement]


@dataclass(frozen=True, slots=True)
class StationDetails:
    """Static information and history of a station."""

    station_id: str
    name: str
    altitude: int | None
    history: dict[datetime, int | None]


def _parse_value(raw: Any) -> int | None:
    """Parse a measurement value. The site reports offline stations as 'nv'."""
    if raw is None or isinstance(raw, bool):
        return None
    if isinstance(raw, (int, float)):
        return int(round(raw))
    if isinstance(raw, str):
        try:
            return int(round(float(raw.replace(",", "."))))
        except ValueError:
            return None
    return None


def _as_int(raw: Any) -> int | None:
    return raw if isinstance(raw, int) and not isinstance(raw, bool) else None


def parse_current(payload: Any) -> MeasurementSnapshot:
    """Parse the payload of ``/api/current``."""
    try:
        timestamp = datetime.fromtimestamp(int(payload["time"]), tz=UTC)
        entries = payload["data"]
        stations: dict[str, StationMeasurement] = {}
        for entry in entries:
            station_id = str(entry["nummer"])
            stations[station_id] = StationMeasurement(
                station_id=station_id,
                name=str(entry.get("name") or station_id),
                value=_parse_value(entry.get("messwert")),
                map_x=_as_int(entry.get("koordinatenX")),
                map_y=_as_int(entry.get("koordinatenY")),
            )
    except (KeyError, TypeError, ValueError) as err:
        raise StrahlenschutzResponseError(f"Unexpected response: {err}") from err
    return MeasurementSnapshot(timestamp=timestamp, stations=stations)


def parse_station(payload: Any) -> StationDetails:
    """Parse the payload of ``/api/<station_id>``."""
    try:
        history = {
            datetime.fromtimestamp(int(ts), tz=UTC): _parse_value(value)
            for ts, value in payload.get("data", {}).items()
        }
        return StationDetails(
            station_id=str(payload["nummer"]),
            name=str(payload.get("name") or payload["nummer"]),
            altitude=_as_int(payload.get("seehöhe")),
            history=dict(sorted(history.items())),
        )
    except (KeyError, TypeError, ValueError, AttributeError) as err:
        raise StrahlenschutzResponseError(f"Unexpected response: {err}") from err


class StrahlenschutzClient:
    """Small async client for mb.strahlenschutz.gv.at."""

    def __init__(self, session: aiohttp.ClientSession, user_agent: str | None = None) -> None:
        self._session = session
        self._headers = {"Accept": "application/json"}
        if user_agent:
            self._headers["User-Agent"] = user_agent

    async def _get_json(self, url: str) -> Any:
        try:
            async with self._session.get(
                url,
                timeout=REQUEST_TIMEOUT,
                headers=self._headers,
            ) as response:
                response.raise_for_status()
                return await response.json(content_type=None)
        except aiohttp.ClientResponseError as err:
            raise StrahlenschutzResponseError(
                f"HTTP {err.status} for {url}"
            ) from err
        except (TimeoutError, aiohttp.ClientError) as err:
            raise StrahlenschutzConnectionError(
                f"Error connecting to {url}: {err}"
            ) from err
        except ValueError as err:
            raise StrahlenschutzResponseError(f"Invalid JSON from {url}") from err

    async def async_get_current(self) -> MeasurementSnapshot:
        """Return the latest measurement of all stations."""
        return parse_current(await self._get_json(CURRENT_URL))

    async def async_get_station(self, station_id: str) -> StationDetails:
        """Return details and history of one station."""
        return parse_station(
            await self._get_json(STATION_API_URL.format(station_id=station_id))
        )
