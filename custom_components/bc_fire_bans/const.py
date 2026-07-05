"""Constants for the BC Fire Bans integration."""

from datetime import timedelta

DOMAIN = "bc_fire_bans"

DEFAULT_SCAN_INTERVAL = timedelta(minutes=30)

CONF_LOCATION_TYPE = "location_type"
CONF_FIRE_CENTRE = "fire_centre"
CONF_CITY = "city"
CONF_LOCATION_NAME = "location_name"

LOCATION_TYPE_COORDINATES = "coordinates"
LOCATION_TYPE_CITY = "city"
LOCATION_TYPE_FIRE_CENTRE = "fire_centre"

# BC Wildfire Service ArcGIS layers and the BC Geocoder. All public, no keys.
BANS_LAYER_URL = (
    "https://services6.arcgis.com/ubm4tcTYICKBpist/arcgis/rest/services/"
    "British_Columbia_Bans_and_Prohibition_Areas_-_View/FeatureServer/14/query"
)
FIRE_ZONES_LAYER_URL = (
    "https://services6.arcgis.com/ubm4tcTYICKBpist/arcgis/rest/services/"
    "British_Columbia_Fire_Zone_Boundaries/FeatureServer/0/query"
)
BC_GEOCODER_URL = "https://geocoder.api.gov.bc.ca/addresses.json"

WILDFIRE_MAP_URL = "https://wildfiresituation.nrs.gov.bc.ca/map"
FIRE_BANS_OVERVIEW_URL = (
    "https://www2.gov.bc.ca/gov/content/safety/wildfire-status/"
    "prevention/fire-bans-and-restrictions"
)

# Keys match the short FIRE_CENTRE_NAME values used in the bans layer.
FIRE_CENTRES = [
    "Cariboo",
    "Coastal",
    "Kamloops",
    "Northwest",
    "Prince George",
    "Southeast",
]

FIRE_CENTRE_BAN_PAGES = {
    "Cariboo": f"{FIRE_BANS_OVERVIEW_URL}/cariboo-fire-centre-bans",
    "Coastal": f"{FIRE_BANS_OVERVIEW_URL}/coastal-fire-centre-bans",
    "Kamloops": f"{FIRE_BANS_OVERVIEW_URL}/kamloops-fire-centre-bans",
    "Northwest": f"{FIRE_BANS_OVERVIEW_URL}/northwest-fire-centre-bans",
    "Prince George": f"{FIRE_BANS_OVERVIEW_URL}/prince-george-fire-centre-bans",
    "Southeast": f"{FIRE_BANS_OVERVIEW_URL}/southeast-fire-centre-bans",
}

CATEGORY_DESCRIPTIONS = {
    1: "Campfires (fires no larger than 0.5 m high by 0.5 m wide)",
    2: "One or two open fires up to 2 m high by 3 m wide, stubble/grass burning "
    "up to 0.2 ha, and use of fireworks, sky lanterns, burn barrels, binary "
    "exploding targets and air curtain burners",
    3: "Large-scale burning: three or more fires, any fire larger than 2 m x 3 m, "
    "stubble/grass burning over 0.2 ha, and windrow burning",
}

STATE_PROHIBITED = "prohibited"
STATE_ALLOWED = "allowed"

ATTRIBUTION = "Data provided by the BC Wildfire Service"
