"""Config flow for the BC Fire Bans integration."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    LocationSelector,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
)

from .api import BcFireBanApiClient, BcFireBanApiError, GeocodeError
from .const import (
    CONF_CITY,
    CONF_FIRE_CENTRE,
    CONF_LOCATION_NAME,
    CONF_LOCATION_TYPE,
    DOMAIN,
    FIRE_CENTRES,
    LOCATION_TYPE_COORDINATES,
    LOCATION_TYPE_FIRE_CENTRE,
)


class BcFireBansConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the BC Fire Bans config flow."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Let the user pick how to specify the location."""
        return self.async_show_menu(
            step_id="user",
            menu_options=["fire_centre", "city", "coordinates"],
        )

    async def async_step_fire_centre(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Configure by BC Wildfire Service fire centre."""
        if user_input is not None:
            centre = user_input[CONF_FIRE_CENTRE]
            await self.async_set_unique_id(f"centre_{centre.lower()}")
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title=f"{centre} Fire Centre",
                data={
                    CONF_LOCATION_TYPE: LOCATION_TYPE_FIRE_CENTRE,
                    CONF_FIRE_CENTRE: centre,
                    CONF_LOCATION_NAME: f"{centre} Fire Centre",
                },
            )
        return self.async_show_form(
            step_id="fire_centre",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_FIRE_CENTRE): SelectSelector(
                        SelectSelectorConfig(
                            options=FIRE_CENTRES,
                            mode=SelectSelectorMode.DROPDOWN,
                        )
                    )
                }
            ),
        )

    async def async_step_city(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Configure by city/place name, geocoded via the BC Geocoder."""
        errors: dict[str, str] = {}
        if user_input is not None:
            client = BcFireBanApiClient(async_get_clientsession(self.hass))
            try:
                lat, lon, name = await client.async_geocode_city(
                    user_input[CONF_CITY]
                )
            except GeocodeError:
                errors["base"] = "city_not_found"
            except BcFireBanApiError:
                errors["base"] = "cannot_connect"
            else:
                return await self._async_create_point_entry(lat, lon, name)
        return self.async_show_form(
            step_id="city",
            data_schema=vol.Schema({vol.Required(CONF_CITY): TextSelector()}),
            errors=errors,
        )

    async def async_step_coordinates(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Configure by GPS coordinates."""
        if user_input is not None:
            location = user_input["location"]
            lat = location[CONF_LATITUDE]
            lon = location[CONF_LONGITUDE]
            return await self._async_create_point_entry(
                lat, lon, f"{lat:.4f}, {lon:.4f}"
            )
        return self.async_show_form(
            step_id="coordinates",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        "location",
                        default={
                            CONF_LATITUDE: self.hass.config.latitude,
                            CONF_LONGITUDE: self.hass.config.longitude,
                        },
                    ): LocationSelector()
                }
            ),
        )

    async def _async_create_point_entry(
        self, lat: float, lon: float, name: str
    ) -> ConfigFlowResult:
        await self.async_set_unique_id(f"point_{lat:.4f}_{lon:.4f}")
        self._abort_if_unique_id_configured()
        return self.async_create_entry(
            title=name,
            data={
                CONF_LOCATION_TYPE: LOCATION_TYPE_COORDINATES,
                CONF_LATITUDE: lat,
                CONF_LONGITUDE: lon,
                CONF_LOCATION_NAME: name,
            },
        )
