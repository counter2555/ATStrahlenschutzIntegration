"""Sensors for the Strahlenschutz Österreich integration."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import MeasurementSnapshot, StationMeasurement
from .const import (
    ATTRIBUTION,
    BASE_URL,
    CONF_AUSTRIA_SUMMARY,
    CONF_STATIONS,
    DOMAIN,
    LEVELS,
    MANUFACTURER,
    STATION_PAGE_URL,
    SUMMARY_DEVICE_ID,
    UNIT_NANOSIEVERT_PER_HOUR,
    level_for_value,
)
from .coordinator import StrahlenschutzConfigEntry, StrahlenschutzCoordinator

PARALLEL_UPDATES = 0


class _BaseEntity(CoordinatorEntity[StrahlenschutzCoordinator], SensorEntity):
    _attr_has_entity_name = True
    _attr_attribution = ATTRIBUTION


# --------------------------------------------------------------------------- #
# Station sensors
# --------------------------------------------------------------------------- #


class StationDoseRateSensor(_BaseEntity):
    """Ambient dose equivalent rate of one measuring station."""

    _attr_translation_key = "dose_rate"
    _attr_native_unit_of_measurement = UNIT_NANOSIEVERT_PER_HOUR
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 0

    def __init__(self, coordinator: StrahlenschutzCoordinator, station_id: str) -> None:
        super().__init__(coordinator)
        self._station_id = station_id
        self._attr_unique_id = f"{station_id}_dose_rate"
        station = self._station
        name = station.name if station else station_id
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, station_id)},
            name=f"Messstelle {name}",
            manufacturer=MANUFACTURER,
            model="Ortsdosisleistung",
            serial_number=station_id,
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=STATION_PAGE_URL.format(station_id=station_id),
        )

    @property
    def _station(self) -> StationMeasurement | None:
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.stations.get(self._station_id)

    @property
    def available(self) -> bool:
        station = self._station
        return super().available and station is not None and station.value is not None

    @property
    def native_value(self) -> int | None:
        station = self._station
        return station.value if station else None

    @property
    def extra_state_attributes(self) -> Mapping[str, Any]:
        station = self._station
        attrs: dict[str, Any] = {
            "station_id": self._station_id,
            "level": level_for_value(station.value if station else None),
        }
        if station:
            attrs["station_name"] = station.name
        if self.coordinator.data:
            attrs["measured_at"] = self.coordinator.data.timestamp.isoformat()
        altitude = self.coordinator.altitudes.get(self._station_id)
        if altitude is not None:
            attrs["altitude"] = altitude
        return attrs


# --------------------------------------------------------------------------- #
# Austria-wide summary sensors
# --------------------------------------------------------------------------- #


def _online(data: MeasurementSnapshot) -> list[StationMeasurement]:
    return [s for s in data.stations.values() if s.value is not None]


def _max_station(data: MeasurementSnapshot) -> StationMeasurement | None:
    online = _online(data)
    return max(online, key=lambda s: s.value or 0) if online else None


def _min_station(data: MeasurementSnapshot) -> StationMeasurement | None:
    online = _online(data)
    return min(online, key=lambda s: s.value or 0) if online else None


def _average(data: MeasurementSnapshot) -> float | None:
    online = _online(data)
    if not online:
        return None
    return round(sum(s.value or 0 for s in online) / len(online), 1)


def _station_attrs(station: StationMeasurement | None) -> dict[str, Any]:
    if station is None:
        return {}
    return {"station_id": station.station_id, "station_name": station.name}


def _highest_level(data: MeasurementSnapshot) -> str:
    station = _max_station(data)
    return level_for_value(station.value if station else None)


@dataclass(frozen=True, kw_only=True)
class SummarySensorDescription(SensorEntityDescription):
    """Describes an Austria-wide summary sensor."""

    value_fn: Callable[[MeasurementSnapshot], int | float | str | datetime | None]
    attrs_fn: Callable[[MeasurementSnapshot], dict[str, Any]] = lambda _: {}


SUMMARY_SENSORS: tuple[SummarySensorDescription, ...] = (
    SummarySensorDescription(
        key="max_dose_rate",
        translation_key="max_dose_rate",
        native_unit_of_measurement=UNIT_NANOSIEVERT_PER_HOUR,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda d: (s.value if (s := _max_station(d)) else None),
        attrs_fn=lambda d: _station_attrs(_max_station(d)),
    ),
    SummarySensorDescription(
        key="min_dose_rate",
        translation_key="min_dose_rate",
        native_unit_of_measurement=UNIT_NANOSIEVERT_PER_HOUR,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        entity_registry_enabled_default=False,
        value_fn=lambda d: (s.value if (s := _min_station(d)) else None),
        attrs_fn=lambda d: _station_attrs(_min_station(d)),
    ),
    SummarySensorDescription(
        key="average_dose_rate",
        translation_key="average_dose_rate",
        native_unit_of_measurement=UNIT_NANOSIEVERT_PER_HOUR,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=_average,
    ),
    SummarySensorDescription(
        key="highest_level",
        translation_key="highest_level",
        device_class=SensorDeviceClass.ENUM,
        options=LEVELS,
        value_fn=_highest_level,
        attrs_fn=lambda d: _station_attrs(_max_station(d)),
    ),
    SummarySensorDescription(
        key="stations_online",
        translation_key="stations_online",
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: len(_online(d)),
        attrs_fn=lambda d: {
            "stations_total": len(d.stations),
            "stations_offline": sorted(
                s.station_id for s in d.stations.values() if s.value is None
            ),
        },
    ),
    SummarySensorDescription(
        key="measured_at",
        translation_key="measured_at",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.timestamp,
    ),
)


class SummarySensor(_BaseEntity):
    """Austria-wide aggregated value."""

    entity_description: SummarySensorDescription

    def __init__(
        self,
        coordinator: StrahlenschutzCoordinator,
        description: SummarySensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{SUMMARY_DEVICE_ID}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, SUMMARY_DEVICE_ID)},
            name="Strahlenfrühwarnsystem Österreich",
            manufacturer=MANUFACTURER,
            model="Alle Messstellen",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=BASE_URL,
        )

    @property
    def native_value(self) -> int | float | str | datetime | None:
        if self.coordinator.data is None:
            return None
        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> Mapping[str, Any] | None:
        if self.coordinator.data is None:
            return None
        return self.entity_description.attrs_fn(self.coordinator.data) or None


async def async_setup_entry(
    hass: HomeAssistant,
    entry: StrahlenschutzConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensors."""
    coordinator = entry.runtime_data
    entities: list[SensorEntity] = [
        StationDoseRateSensor(coordinator, station_id)
        for station_id in entry.options.get(CONF_STATIONS, [])
    ]
    if entry.options.get(CONF_AUSTRIA_SUMMARY, True):
        entities.extend(SummarySensor(coordinator, desc) for desc in SUMMARY_SENSORS)
    async_add_entities(entities)
