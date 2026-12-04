"""Tests for the config flow."""

from __future__ import annotations

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.at_strahlenschutz.const import (
    CONF_AUSTRIA_SUMMARY,
    CONF_STATIONS,
    CURRENT_URL,
    DOMAIN,
)


async def test_user_flow(hass: HomeAssistant, mock_api) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_STATIONS: [], CONF_AUSTRIA_SUMMARY: False}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "nothing_selected"}

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_STATIONS: ["AT2002"], CONF_AUSTRIA_SUMMARY: True}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["options"] == {CONF_STATIONS: ["AT2002"], CONF_AUSTRIA_SUMMARY: True}
    await hass.async_block_till_done()


async def test_cannot_connect(hass: HomeAssistant, aioclient_mock) -> None:
    aioclient_mock.get(CURRENT_URL, exc=TimeoutError())
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "cannot_connect"


async def test_options_flow(hass: HomeAssistant, mock_api) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=DOMAIN,
        options={CONF_STATIONS: ["AT2002"], CONF_AUSTRIA_SUMMARY: True},
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.messstelle_wien_radetzkystrasse_ambient_dose_rate")

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_STATIONS: ["AT2101"], CONF_AUSTRIA_SUMMARY: False}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    assert hass.states.get("sensor.messstelle_obergurgl_ambient_dose_rate").state == "120"
    states = hass.states.async_entity_ids("sensor")
    assert not any("strahlenfruhwarnsystem" in s for s in states)
