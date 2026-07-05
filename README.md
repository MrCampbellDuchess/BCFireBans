# BC Fire Bans for Home Assistant

Home Assistant custom integration that tracks BC Wildfire Service open-fire
prohibitions (fire bans) for a location. Data comes straight from the
province's public ArcGIS services and the BC Geocoder, so no API key is
needed.

## What you get

Each configured location shows up as a device with five sensors:

- **Category 1 fire ban** – campfires (up to 0.5 m x 0.5 m)
- **Category 2 fire ban** – larger open fires, fireworks, burn barrels, etc.
- **Category 3 fire ban** – large-scale/industrial burning
- **Active bans and restrictions** – a count, with area restrictions and
  equipment prohibitions listed in the attributes
- **Last updated** – when data was last pulled from the BC services

Category sensors report `prohibited` or `allowed`. Every sensor carries
click-through links in its attributes:

- `bulletin_url` – the official order behind the current ban
- `fire_centre_bans_url` – your fire centre's bans page on gov.bc.ca
- `province_wide_info_url` – the provincial fire bans overview
- `interactive_map_url` – the BC Wildfire Service map

For GPS and city setups the integration also figures out which fire centre
and fire zone the point falls in, and exposes both as attributes.

## Install

With HACS: add `https://github.com/MrCampbellDuchess/BCFireBans` as a custom
repository (category "Integration"), install, restart.

Manually: copy `custom_components/bc_fire_bans` into your `config/custom_components`
directory and restart.

## Configure

Settings → Devices & Services → Add Integration → **BC Fire Bans**.

You can point it at:

- a **fire centre** (Cariboo, Coastal, Kamloops, Northwest, Prince George or
  Southeast),
- a **city or place name** (looked up with the BC Geocoder), or
- **GPS coordinates** (defaults to your Home Assistant home location).

Add the integration more than once to watch multiple spots, e.g. home and
the cabin.

Data refreshes every 30 minutes.

## Automation example

```yaml
automation:
  - alias: Notify when a campfire ban starts
    trigger:
      - platform: state
        entity_id: sensor.bc_fire_bans_home_category_1_fire_ban
        to: prohibited
    action:
      - service: notify.mobile_app
        data:
          title: Campfire ban in effect
          message: >-
            Category 1 campfires are now prohibited in the
            {{ state_attr('sensor.bc_fire_bans_home_category_1_fire_ban', 'fire_centre') }}
            Fire Centre.
          data:
            url: >-
              {{ state_attr('sensor.bc_fire_bans_home_category_1_fire_ban', 'bulletin_url') }}
```

## Notes

Ban polygons don't always cover an entire fire centre, so a point-based
setup and a fire-centre setup can legitimately disagree — the point query
reflects the actual order boundaries.

Data sources: the [Bans and Prohibition Areas](https://www.arcgis.com/home/item.html?id=12ba26b283c24356a69cfe367d3be4e5)
and [Fire Zone Boundaries](https://services6.arcgis.com/ubm4tcTYICKBpist/arcgis/rest/services/British_Columbia_Fire_Zone_Boundaries/FeatureServer)
layers, plus the [BC Geocoder](https://www2.gov.bc.ca/gov/content/data/geographic-data-services/location-services/geocoder).

Not affiliated with the Government of British Columbia. Check the
[official fire bans page](https://www2.gov.bc.ca/gov/content/safety/wildfire-status/prevention/fire-bans-and-restrictions)
before lighting anything.
