"""Tests for setup and the stale device cleanup."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.at_strahlenschutz.const import (
    CONF_AUSTRIA_SUMMARY,
    CONF_STATIONS,
    DOMAIN,
    SUMMARY_DEVICE_ID,
)


def _device_identifiers(hass: HomeAssistant, entry: MockConfigEntry) -> set[str]:
    device_registry = dr.async_get(hass)
    return {
        ident
        for device in dr.async_entries_for_config_entry(device_registry, entry.entry_id)
        for domain, ident in device.identifiers
        if domain == DOMAIN
    }


async def test_stale_devices_removed_on_options_change(
    hass: HomeAssistant, mock_api, caplog
) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=DOMAIN,
        options={CONF_STATIONS: ["AT2002", "AT9999"], CONF_AUSTRIA_SUMMARY: True},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert _device_identifiers(hass, entry) == {"AT2002", "AT9999", SUMMARY_DEVICE_ID}

    # Deselect one station and the summary; the options update reloads the entry.
    hass.config_entries.async_update_entry(
        entry, options={CONF_STATIONS: ["AT2002"], CONF_AUSTRIA_SUMMARY: False}
    )
    await hass.async_block_till_done()

    assert _device_identifiers(hass, entry) == {"AT2002"}
    assert "remove_config_entry_id" not in caplog.text
