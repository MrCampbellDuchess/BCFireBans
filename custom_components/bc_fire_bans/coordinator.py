"""Data update coordinator for BC Fire Bans."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import BcFireBanApiClient, BcFireBanApiError, esri_date, parse_categories
from .const import (
    CONF_FIRE_CENTRE,
    CONF_LOCATION_TYPE,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    FIRE_CENTRE_BAN_PAGES,
    LOCATION_TYPE_FIRE_CENTRE,
)

_LOGGER = logging.getLogger(__name__)


class BcFireBansCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Fetches ban data for the configured location on a schedule."""

    config_entry: ConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        client: BcFireBanApiClient,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {entry.title}",
            update_interval=DEFAULT_SCAN_INTERVAL,
        )
        self.client = client
        self._zone_info: dict[str, str | None] | None = None

    @property
    def _is_fire_centre_mode(self) -> bool:
        return (
            self.config_entry.data.get(CONF_LOCATION_TYPE)
            == LOCATION_TYPE_FIRE_CENTRE
        )

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            if self._is_fire_centre_mode:
                fire_centre = self.config_entry.data[CONF_FIRE_CENTRE]
                features = await self.client.async_get_bans_for_fire_centre(
                    fire_centre
                )
                fire_zone = None
            else:
                latitude = self.config_entry.data[CONF_LATITUDE]
                longitude = self.config_entry.data[CONF_LONGITUDE]
                if self._zone_info is None:
                    self._zone_info = await self.client.async_get_fire_zone(
                        latitude, longitude
                    )
                features = await self.client.async_get_bans_for_point(
                    latitude, longitude
                )
                centre_full = self._zone_info.get("fire_centre") or ""
                # Zone layer uses e.g. "Kamloops Fire Centre"; bans layer "Kamloops".
                fire_centre = centre_full.replace(" Fire Centre", "") or None
                fire_zone = self._zone_info.get("fire_zone")
        except BcFireBanApiError as err:
            raise UpdateFailed(str(err)) from err

        return self._build_data(features, fire_centre, fire_zone)

    def _build_data(
        self,
        features: list[dict[str, Any]],
        fire_centre: str | None,
        fire_zone: str | None,
    ) -> dict[str, Any]:
        categories: dict[int, dict[str, Any]] = {
            1: {"prohibited": False},
            2: {"prohibited": False},
            3: {"prohibited": False},
        }
        other_restrictions: list[dict[str, Any]] = []

        for feature in features:
            effective = esri_date(feature.get("ACCESS_STATUS_EFFECTIVE_DATE"))
            summary = {
                "type": feature.get("TYPE"),
                "description": feature.get("ACCESS_PROHIBITION_DESCRIPTION"),
                "fire_centre": feature.get("FIRE_CENTRE_NAME") or fire_centre,
                "effective_date": effective,
                "bulletin_url": feature.get("BULLETIN_URL"),
            }
            cats = parse_categories(feature)
            if not cats:
                # Area restrictions / equipment prohibitions etc.
                other_restrictions.append(summary)
                continue
            for cat in cats:
                categories[cat] = {"prohibited": True, **summary}

        if not fire_centre:
            for feature in features:
                if feature.get("FIRE_CENTRE_NAME"):
                    fire_centre = feature["FIRE_CENTRE_NAME"]
                    break

        active = sum(c["prohibited"] for c in categories.values())
        return {
            "categories": categories,
            "other_restrictions": other_restrictions,
            "fire_centre": fire_centre,
            "fire_zone": fire_zone,
            "fire_centre_bans_url": FIRE_CENTRE_BAN_PAGES.get(fire_centre or ""),
            "active_count": active + len(other_restrictions),
            "last_poll": dt_util.utcnow(),
        }
