"""Constants for the component."""

import json
from pathlib import Path

# Component domain, used to store component data in hass data.
DOMAIN = "remko_mqtt"

# == Remko Const
CONF_ID = "id_name"
CONF_NAME = "Remko MQTT"
# Single source of truth for the version is manifest.json ("version"),
# the same value the release is tagged with. CONF_VER is derived from
# it so the two can never drift apart.
with open(Path(__file__).parent / "manifest.json", encoding="utf-8") as _fp:
    CONF_VER = f"v{json.load(_fp)['version']}"
CONF_MQTT_NODE = "V04P28"
CONF_MQTT_DBG = "remko_dbg"
CONF_LANGUAGE = "language"
CONF_DATA = "data_msg"
CONF_FREQ = "freq"
DEFAULT_DBG = False

# Internal "no data received yet" value in _hpstate, never published as a
# sensor state: entities map it to None so they show unknown until the first
# real MQTT message arrives.
INITIAL_STATE = -1
AVAILABLE_LANGUAGES = ["de", "en", "fr", "it", "nl"]


PLATFORM_AUTOMATION = "automation"
PLATFORM_GROUP = "group"
CONF_ENTITY_PLATFORM = "entity_platform"
