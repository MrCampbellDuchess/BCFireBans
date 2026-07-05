"""Sensors for the BC Fire Bans integration."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    ATTRIBUTION,
    CATEGORY_DESCRIPTIONS,
    CONF_LOCATION_NAME,
    DOMAIN,
    FIRE_BANS_OVERVIEW_URL,
    STATE_ALLOWED,
    STATE_PROHIBITED,
    WILDFIRE_MAP_URL,
)
from .coordinator import BcFireBansCoordinator

CATEGORY_ICONS = {
    1: "mdi:campfire",
    2: "mdi:fire",
    3: "mdi:fire-alert",
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up BC Fire Bans sensors from a config entry."""
    coordinator: BcFireBansCoordinator = hass.data[DOMAIN][entry.entry_id]
    sensors = [
        BcFireBanCategorySensor(coordinator, entry, category)
        for category in (1, 2, 3)
    ]
    sensors.append(BcFireBanSummarySensor(coordinator, entry))
    sensors.append(BcFireBanLastUpdatedSensor(coordinator, entry))
    async_add_entities(sensors)


class BcFireBansBaseEntity(CoordinatorEntity[BcFireBansCoordinator]):
    """Shared device info for all BC Fire Bans entities."""

    _attr_attribution = ATTRIBUTION
    _attr_has_entity_name = True

    def __init__(
        self, coordinator: BcFireBansCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator)
        location_name = entry.data.get(CONF_LOCATION_NAME, entry.title)
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=f"BC Fire Bans {location_name}",
            manufacturer="BC Wildfire Service",
            model="Fire Ban Monitor",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=FIRE_BANS_OVERVIEW_URL,
        )


class BcFireBanCategorySensor(BcFireBansBaseEntity, SensorEntity):
    """Ban status for one open-fire category (1, 2 or 3)."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = [STATE_PROHIBITED, STATE_ALLOWED]

    def __init__(
        self,
        coordinator: BcFireBansCoordinator,
        entry: ConfigEntry,
        category: int,
    ) -> None:
        super().__init__(coordinator, entry)
        self._category = category
        self._attr_unique_id = f"{entry.entry_id}_category_{category}"
        self._attr_name = f"Category {category} fire ban"
        self._attr_icon = CATEGORY_ICONS[category]

    @property
    def _category_data(self) -> dict[str, Any]:
        return self.coordinator.data["categories"][self._category]

    @property
    def native_value(self) -> str:
        return (
            STATE_PROHIBITED
            if self._category_data["prohibited"]
            else STATE_ALLOWED
        )

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data
        cat = self._category_data
        return {
            "category": self._category,
            "category_includes": CATEGORY_DESCRIPTIONS[self._category],
            "fire_centre": data.get("fire_centre"),
            "fire_zone": data.get("fire_zone"),
            "prohibition_type": cat.get("type"),
            "prohibition_details": cat.get("description"),
            "effective_date": cat.get("effective_date"),
            "bulletin_url": cat.get("bulletin_url"),
            "fire_centre_bans_url": data.get("fire_centre_bans_url"),
            "province_wide_info_url": FIRE_BANS_OVERVIEW_URL,
            "interactive_map_url": WILDFIRE_MAP_URL,
            "last_updated": data.get("last_poll"),
        }


class BcFireBanSummarySensor(BcFireBansBaseEntity, SensorEntity):
    """Count of active bans/restrictions at the location, with details."""

    _attr_icon = "mdi:fire-off"

    def __init__(
        self, coordinator: BcFireBansCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_active_restrictions"
        self._attr_name = "Active bans and restrictions"
        self._attr_native_unit_of_measurement = "restrictions"

    @property
    def native_value(self) -> int:
        return self.coordinator.data["active_count"]

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data
        categories = data["categories"]
        return {
            "fire_centre": data.get("fire_centre"),
            "fire_zone": data.get("fire_zone"),
            "category_1_prohibited": categories[1]["prohibited"],
            "category_2_prohibited": categories[2]["prohibited"],
            "category_3_prohibited": categories[3]["prohibited"],
            "other_restrictions": [
                {
                    "type": r.get("type"),
                    "description": r.get("description"),
                    "effective_date": r.get("effective_date"),
                    "bulletin_url": r.get("bulletin_url"),
                }
                for r in data.get("other_restrictions", [])
            ],
            "fire_centre_bans_url": data.get("fire_centre_bans_url"),
            "province_wide_info_url": FIRE_BANS_OVERVIEW_URL,
            "interactive_map_url": WILDFIRE_MAP_URL,
            "last_updated": data.get("last_poll"),
        }


class BcFireBanLastUpdatedSensor(BcFireBansBaseEntity, SensorEntity):
    """Timestamp of the most recent successful pull from the BC services."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_icon = "mdi:update"

    def __init__(
        self, coordinator: BcFireBansCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_last_updated"
        self._attr_name = "Last updated"

    @property
    def native_value(self) -> datetime | None:
        return self.coordinator.data.get("last_poll")
