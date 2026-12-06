"""The Strahlenschutz Österreich integration."""

from __future__ import annotations

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr

from .const import CONF_AUSTRIA_SUMMARY, CONF_STATIONS, DOMAIN, SUMMARY_DEVICE_ID
from .coordinator import StrahlenschutzConfigEntry, StrahlenschutzCoordinator

PLATFORMS: list[Platform] = [Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: StrahlenschutzConfigEntry) -> bool:
    """Set up Strahlenschutz Österreich from a config entry."""
    coordinator = StrahlenschutzCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator

    _remove_stale_devices(hass, entry)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: StrahlenschutzConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _async_update_listener(hass: HomeAssistant, entry: StrahlenschutzConfigEntry) -> None:
    """Reload the entry when the options change."""
    await hass.config_entries.async_reload(entry.entry_id)


def _remove_stale_devices(hass: HomeAssistant, entry: StrahlenschutzConfigEntry) -> None:
    """Remove devices of stations that are no longer selected."""
    wanted = set(entry.options.get(CONF_STATIONS, []))
    if entry.options.get(CONF_AUSTRIA_SUMMARY, True):
        wanted.add(SUMMARY_DEVICE_ID)

    device_registry = dr.async_get(hass)
    for device in dr.async_entries_for_config_entry(device_registry, entry.entry_id):
        identifiers = {ident for domain, ident in device.identifiers if domain == DOMAIN}
        if identifiers and not identifiers & wanted:
            # Devices of this integration only ever belong to its single config
            # entry, so remove them outright. Detaching them with
            # async_update_device(remove_config_entry_id=...) is deprecated and
            # stops working in Home Assistant 2027.8.
            device_registry.async_remove_device(device.id)
