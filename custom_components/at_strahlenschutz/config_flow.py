"""Config flow for the Strahlenschutz Österreich integration."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    BooleanSelector,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .api import StrahlenschutzClient, StrahlenschutzConnectionError, StrahlenschutzError
from .const import CONF_AUSTRIA_SUMMARY, CONF_STATIONS, DOMAIN

_LOGGER = logging.getLogger(__name__)


async def _async_fetch_station_options(hass: HomeAssistant) -> list[SelectOptionDict]:
    client = StrahlenschutzClient(async_get_clientsession(hass))
    snapshot = await client.async_get_current()
    stations = sorted(snapshot.stations.values(), key=lambda s: s.name.casefold())
    return [
        SelectOptionDict(value=s.station_id, label=f"{s.name} ({s.station_id})")
        for s in stations
    ]


def _build_schema(
    station_options: list[SelectOptionDict],
    default_stations: list[str],
    default_summary: bool,
) -> vol.Schema:
    return vol.Schema(
        {
            vol.Optional(CONF_STATIONS, default=default_stations): SelectSelector(
                SelectSelectorConfig(
                    options=station_options,
                    multiple=True,
                    mode=SelectSelectorMode.DROPDOWN,
                    sort=False,
                )
            ),
            vol.Optional(CONF_AUSTRIA_SUMMARY, default=default_summary): BooleanSelector(),
        }
    )


def _validate(user_input: dict[str, Any], valid_ids: set[str]) -> dict[str, str]:
    errors: dict[str, str] = {}
    stations = user_input.get(CONF_STATIONS, [])
    if not stations and not user_input.get(CONF_AUSTRIA_SUMMARY):
        errors["base"] = "nothing_selected"
    elif any(sid not in valid_ids for sid in stations):
        errors[CONF_STATIONS] = "invalid_station"
    return errors


class StrahlenschutzConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Strahlenschutz Österreich."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Let the user pick the stations to monitor."""
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()

        try:
            station_options = await _async_fetch_station_options(self.hass)
        except StrahlenschutzConnectionError:
            return self.async_abort(reason="cannot_connect")
        except StrahlenschutzError:
            _LOGGER.exception("Unexpected response from Strahlenschutz API")
            return self.async_abort(reason="unknown")

        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _validate(user_input, {o["value"] for o in station_options})
            if not errors:
                return self.async_create_entry(
                    title="Strahlenschutz Österreich",
                    data={},
                    options={
                        CONF_STATIONS: list(user_input.get(CONF_STATIONS, [])),
                        CONF_AUSTRIA_SUMMARY: bool(user_input.get(CONF_AUSTRIA_SUMMARY)),
                    },
                )

        defaults = user_input or {}
        return self.async_show_form(
            step_id="user",
            data_schema=_build_schema(
                station_options,
                defaults.get(CONF_STATIONS, []),
                defaults.get(CONF_AUSTRIA_SUMMARY, True),
            ),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry) -> StrahlenschutzOptionsFlow:
        """Return the options flow."""
        return StrahlenschutzOptionsFlow()


class StrahlenschutzOptionsFlow(OptionsFlow):
    """Change the selected stations."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage the options."""
        try:
            station_options = await _async_fetch_station_options(self.hass)
        except StrahlenschutzError:
            return self.async_abort(reason="cannot_connect")

        valid_ids = {o["value"] for o in station_options}
        current = self.config_entry.options

        # Keep stations that are currently not published selectable.
        for sid in current.get(CONF_STATIONS, []):
            if sid not in valid_ids:
                station_options.append(SelectOptionDict(value=sid, label=sid))
                valid_ids.add(sid)

        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _validate(user_input, valid_ids)
            if not errors:
                return self.async_create_entry(
                    data={
                        CONF_STATIONS: list(user_input.get(CONF_STATIONS, [])),
                        CONF_AUSTRIA_SUMMARY: bool(user_input.get(CONF_AUSTRIA_SUMMARY)),
                    }
                )

        defaults = user_input or current
        return self.async_show_form(
            step_id="init",
            data_schema=_build_schema(
                station_options,
                defaults.get(CONF_STATIONS, []),
                defaults.get(CONF_AUSTRIA_SUMMARY, True),
            ),
            errors=errors,
        )
