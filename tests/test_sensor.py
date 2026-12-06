"""Tests for the sensors."""

from __future__ import annotations

import json
from pathlib import Path

from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.at_strahlenschutz.const import (
    CONF_AUSTRIA_SUMMARY,
    CONF_STATIONS,
    DOMAIN,
)


async def test_sensors(hass: HomeAssistant, mock_api) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=DOMAIN,
        options={CONF_STATIONS: ["AT2002", "AT9999"], CONF_AUSTRIA_SUMMARY: True},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    state = hass.states.get("sensor.messstelle_wien_radetzkystrasse_ambient_dose_rate")
    assert state.state == "64"
    assert state.attributes["unit_of_measurement"] == "nSv/h"
    assert state.attributes["level"] == "normal"
    assert state.attributes["altitude"] == 161
    assert state.attributes["station_id"] == "AT2002"

    offline = hass.states.get("sensor.messstelle_teststation_offline_ambient_dose_rate")
    assert offline.state == STATE_UNAVAILABLE

    max_state = hass.states.get(
        "sensor.strahlenfruhwarnsystem_osterreich_highest_dose_rate"
    )
    assert max_state.state == "120"
    assert max_state.attributes["station_name"] == "Obergurgl"

    avg = hass.states.get("sensor.strahlenfruhwarnsystem_osterreich_average_dose_rate")
    assert float(avg.state) == round((83 + 64 + 80 + 120) / 4, 1)

    level = hass.states.get("sensor.strahlenfruhwarnsystem_osterreich_highest_level")
    assert level.state == "normal"

    online = hass.states.get("sensor.strahlenfruhwarnsystem_osterreich_stations_online")
    assert online.state == "4"
    assert online.attributes["stations_offline"] == ["AT9999"]


async def test_user_agent(hass: HomeAssistant, mock_api) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=DOMAIN,
        options={CONF_STATIONS: [], CONF_AUSTRIA_SUMMARY: True},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    manifest = (
        Path(__file__).parent.parent
        / "custom_components"
        / "at_strahlenschutz"
        / "manifest.json"
    )
    version = json.loads(manifest.read_text(encoding="utf-8"))["version"]

    assert mock_api.mock_calls
    for _method, _url, _data, headers in mock_api.mock_calls:
        assert headers["User-Agent"].startswith(
            f"ha-at-strahlenschutz/{version} (+https://github.com/"
        )
