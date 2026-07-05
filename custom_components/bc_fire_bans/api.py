"""Client for the BC Wildfire Service ArcGIS layers and the BC Geocoder."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

import aiohttp

from .const import BANS_LAYER_URL, BC_GEOCODER_URL, FIRE_ZONES_LAYER_URL

REQUEST_TIMEOUT = aiohttp.ClientTimeout(total=30)

BAN_OUT_FIELDS = (
    "TYPE,ACCESS_PROHIBITION_DESCRIPTION,ACCESS_STATUS_EFFECTIVE_DATE,"
    "FIRE_CENTRE_NAME,FIRE_ZONE_NAME,BULLETIN_URL,CATEGORY,OBJECTID"
)

_CATEGORY_RE = re.compile(r"[123]")


class BcFireBanApiError(Exception):
    """A request to one of the BC data services failed."""


class GeocodeError(BcFireBanApiError):
    """The BC Geocoder had no match for a place name."""


class BcFireBanApiClient:
    """Wraps the handful of queries the integration needs."""

    def __init__(self, session: aiohttp.ClientSession) -> None:
        self._session = session

    async def _get_json(self, url: str, params: dict[str, Any]) -> dict[str, Any]:
        try:
            async with self._session.get(
                url, params=params, timeout=REQUEST_TIMEOUT
            ) as resp:
                resp.raise_for_status()
                data = await resp.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError) as err:
            raise BcFireBanApiError(f"Error fetching {url}: {err}") from err
        # ArcGIS reports errors inside a 200 response.
        if isinstance(data, dict) and "error" in data:
            raise BcFireBanApiError(f"ArcGIS error from {url}: {data['error']}")
        return data

    async def async_geocode_city(self, city: str) -> tuple[float, float, str]:
        """Resolve a BC place name to (latitude, longitude, matched name)."""
        params = {
            "addressString": f"{city}, BC",
            "maxResults": 1,
            "provinceCode": "BC",
            "autoComplete": "false",
        }
        data = await self._get_json(BC_GEOCODER_URL, params)
        features = data.get("features") or []
        if not features:
            raise GeocodeError(f"No geocoding match for '{city}'")
        feature = features[0]
        try:
            lon, lat = feature["geometry"]["coordinates"]
        except (KeyError, ValueError, TypeError) as err:
            raise GeocodeError(f"Malformed geocoder response for '{city}'") from err
        name = feature.get("properties", {}).get("fullAddress") or city
        return float(lat), float(lon), name

    async def async_get_fire_zone(
        self, latitude: float, longitude: float
    ) -> dict[str, str | None]:
        """Return the fire centre/zone containing a point."""
        params = {
            "where": "1=1",
            "geometry": f"{longitude},{latitude}",
            "geometryType": "esriGeometryPoint",
            "inSR": "4326",
            "spatialRel": "esriSpatialRelIntersects",
            "outFields": "FIRE_CENTRE,FIRE_ZONE,FIRE_ZONE_CODE,HEADQUARTERS",
            "returnGeometry": "false",
            "f": "json",
        }
        data = await self._get_json(FIRE_ZONES_LAYER_URL, params)
        features = data.get("features") or []
        if not features:
            return {"fire_centre": None, "fire_zone": None, "fire_zone_code": None}
        attrs = features[0].get("attributes", {})
        return {
            "fire_centre": attrs.get("FIRE_CENTRE"),
            "fire_zone": attrs.get("FIRE_ZONE"),
            "fire_zone_code": attrs.get("FIRE_ZONE_CODE"),
        }

    async def async_get_bans_for_point(
        self, latitude: float, longitude: float
    ) -> list[dict[str, Any]]:
        """Return all ban/prohibition features whose area contains a point."""
        params = {
            "where": "1=1",
            "geometry": f"{longitude},{latitude}",
            "geometryType": "esriGeometryPoint",
            "inSR": "4326",
            "spatialRel": "esriSpatialRelIntersects",
            "outFields": BAN_OUT_FIELDS,
            "returnGeometry": "false",
            "f": "json",
        }
        data = await self._get_json(BANS_LAYER_URL, params)
        return [f.get("attributes", {}) for f in data.get("features") or []]

    async def async_get_bans_for_fire_centre(
        self, fire_centre: str
    ) -> list[dict[str, Any]]:
        """Return all ban/prohibition features for a fire centre by name."""
        safe_name = fire_centre.replace("'", "''").upper()
        params = {
            "where": f"UPPER(FIRE_CENTRE_NAME) = '{safe_name}'",
            "outFields": BAN_OUT_FIELDS,
            "returnGeometry": "false",
            "f": "json",
        }
        data = await self._get_json(BANS_LAYER_URL, params)
        return [f.get("attributes", {}) for f in data.get("features") or []]


def parse_categories(feature: dict[str, Any]) -> set[int]:
    """Determine which open-fire categories (1/2/3) a feature prohibits."""
    categories: set[int] = set()
    raw = feature.get("CATEGORY") or ""
    categories.update(int(m) for m in _CATEGORY_RE.findall(raw))
    if not categories:
        desc = feature.get("ACCESS_PROHIBITION_DESCRIPTION") or ""
        for num in (1, 2, 3):
            if re.search(rf"category\s*{num}", desc, re.IGNORECASE):
                categories.add(num)
    # A full open-fire prohibition with no explicit categories covers all three.
    if not categories and "full" in (feature.get("TYPE") or "").lower():
        categories.update((1, 2, 3))
    return categories


def esri_date(value: Any) -> datetime | None:
    """Convert an Esri epoch-milliseconds date to an aware datetime."""
    if value is None:
        return None
    try:
        return datetime.fromtimestamp(int(value) / 1000, tz=timezone.utc)
    except (ValueError, TypeError, OSError):
        return None
