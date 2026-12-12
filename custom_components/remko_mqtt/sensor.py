import logging
from homeassistant.core import callback


from homeassistant.components.sensor import (
    SensorEntity, 
    SensorStateClass,
    SensorDeviceClass
)

from homeassistant.const import (
    ATTR_IDENTIFIERS,
    ATTR_MANUFACTURER,
    ATTR_MODEL,
    ATTR_NAME,
)
from homeassistant.helpers.device_registry import DeviceEntryType

from homeassistant.const import (
    UnitOfTemperature,
    UnitOfEnergy,
    UnitOfPower
)

from .const import (
    DOMAIN,
    CONF_ID,
    CONF_NAME,
    CONF_VER,
    INITIAL_STATE,
)

from .remko_regs import (
    FIELD_REGNUM,
    FIELD_REGTYPE,
    FIELD_UNIT,
    id_names,
    reg_id,
)

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass, config_entry, async_add_entities, discovery_info=None
):
    """Set up platform for a new integration.

    Called by the HA framework after async_setup_platforms has been called
    during initialization of a new integration.
    """

    @callback
    def async_add_sensor(sensor):
        """Add a Remko sensor property"""
        async_add_entities([sensor], True)
        # _LOGGER.debug('Added new sensor %s / %s', sensor.entity_id, sensor.unique_id)

    worker = hass.data[DOMAIN].worker
    heatpump = hass.data[DOMAIN]._heatpumps[config_entry.data[CONF_ID]]
    entities = []

    for key in reg_id:
        if reg_id[key][FIELD_REGTYPE] in [
            "temperature",
            "sensor",
            "sensor_el",
            "sensor_elc",
            "sensor_en",
            "sensor_input",
            "sensor_mode",
            "number",
        ]:
            device_id = key
            if key in id_names:
                friendly_name = id_names[key][heatpump._langid]
            else:
                friendly_name = None
            vp_reg = reg_id[key][FIELD_REGNUM]
            vp_type = reg_id[key][FIELD_REGTYPE]
            vp_unit = reg_id[key][FIELD_UNIT]

            entities.append(
                HeatPumpSensor(
                    hass,
                    heatpump,
                    device_id,
                    vp_reg,
                    friendly_name,
                    vp_type,
                    vp_unit,
                )
            )
    entities.append(DebugValueSensor(hass, heatpump))
    async_add_entities(entities)


class HeatPumpSensor(SensorEntity):
    """Common functionality for all entities."""

    def __init__(
        self, hass, heatpump, device_id, vp_reg, friendly_name, vp_type, vp_unit
    ):
        self.hass = hass
        self._heatpump = heatpump
        self._hpstate = heatpump._hpstate

        # self._attr_native_value = state
        # self._attr_native_unit_of_measurement = unit_of_measurement
        if vp_type not in [
            "sensor_mode",
            "sensor_en",
            "generated_sensor",
        ]:
            self._attr_state_class = SensorStateClass.MEASUREMENT

        if vp_type == "sensor_en":
            self._attr_device_class = SensorDeviceClass.ENERGY
            self._attr_state_class = SensorStateClass.TOTAL_INCREASING

        if vp_type in ["sensor_el", "sensor_elc"]:
            self._attr_device_class = SensorDeviceClass.ENERGY

        # set HA instance attributes directly (mostly don't use property)
        self._attr_unique_id = f"{heatpump._domain}_{device_id}"
        self.entity_id = f"sensor.{heatpump._domain}_{device_id}"

        _LOGGER.debug("entity_id:" + self.entity_id)
        _LOGGER.debug("idx:" + device_id)
        self._name = friendly_name
        self._state = None
        self._icon = None
        if (
            vp_type
            in [
                "temperature",
                "temperature_input",
            ]
        ) or (
            vp_unit
            in [
                "C",
            ]
        ):
            self._icon = "mdi:temperature-celsius"
            self._unit = UnitOfTemperature.CELSIUS
        elif vp_type == "sensor_en":
            self._icon = "mdi:lightning-bolt"
            self._unit = UnitOfEnergy.KILO_WATT_HOUR
        elif vp_type in ["sensor_el", "sensor_elc"]:
            self._icon = "mdi:flash"
            self._unit = UnitOfPower.WATT
        else:
            if vp_unit:
                self._unit = vp_unit
            else:
                self._unit = None
            self._icon = "mdi:gauge"
        # "mdi:thermometer" ,"mdi:oil-temperature", "mdi:gauge", "mdi:speedometer", "mdi:alert"
        self._entity_picture = None
        self._available = True

        self._idx = device_id
        self._vp_reg = vp_reg

        # Listen for the Remko rec event indicating new data
        hass.bus.async_listen(
            heatpump._domain + "_" + heatpump._id + "_msg_rec_event",
            self._async_update_event,
        )

        self._attr_device_info = {
            ATTR_IDENTIFIERS: {(heatpump._id, "Remko-MQTT")},
            ATTR_NAME: CONF_NAME,
            ATTR_MANUFACTURER: "Remko",
            ATTR_MODEL: CONF_VER,
            "entry_type": DeviceEntryType.SERVICE,
        }

    @property
    def name(self):
        """Return the name of the sensor."""
        return self._name

    @property
    def should_poll(self):
        """No need to poll. Coordinator notifies entity of updates."""
        return False

    @property
    def state(self):
        """Return the state of the sensor."""
        return self._state

    @property
    def vp_reg(self):
        """Return the device class of the sensor."""
        return self._vp_reg

    @property
    def native_unit_of_measurement(self):
        """Return the unit of measurement."""
        return self._unit

    @property
    def icon(self):
        """Return the icon of the sensor."""
        return self._icon

    async def _async_update_event(self, event):
        """Update the new state of the sensor."""

        _LOGGER.debug("event: " + self._idx)
        state = self._hpstate[self._vp_reg]
        if state == INITIAL_STATE:
            # No real data received yet, keep the sensor unknown
            state = None
        if state is None:
            _LOGGER.debug("Could not get data for %s", self._idx)
        if self._state != state:
            self._state = state
            self.async_schedule_update_ha_state()
            _LOGGER.debug("async_update_ha: %s", str(state))


class DebugValueSensor(SensorEntity):
    """Debug output: value of the selected debug register as decimal state,
    with the raw hex string as an attribute."""

    def __init__(self, hass, heatpump):
        self.hass = hass
        self._heatpump = heatpump
        self._attr_unique_id = f"{heatpump._domain}_debug_value"
        self.entity_id = f"sensor.{heatpump._domain}_debug_value"
        self._name = "Debug value"
        self._icon = "mdi:bug"
        self._state = None
        self._attr_device_info = {
            ATTR_IDENTIFIERS: {(heatpump._id, "Remko-MQTT")},
            ATTR_NAME: CONF_NAME,
            ATTR_MANUFACTURER: "Remko",
            ATTR_MODEL: CONF_VER,
            "entry_type": DeviceEntryType.SERVICE,
        }
        hass.bus.async_listen(
            heatpump._domain + "_" + heatpump._id + "_msg_rec_event",
            self._async_update_event,
        )

    @property
    def name(self):
        """Return the name of the sensor."""
        return self._name

    @property
    def should_poll(self):
        """No need to poll."""
        return False

    @property
    def state(self):
        """Return the decimal value of the debug register."""
        return self._state

    @property
    def icon(self):
        """Return the icon of the sensor."""
        return self._icon

    @property
    def extra_state_attributes(self):
        """Return the raw hex value and the selected register id."""
        return {
            "register": self._heatpump._debug_reg,
            "hex": self._heatpump._debug_raw,
        }

    async def _async_update_event(self, event):
        """Update from the last received raw value of the debug register."""
        raw = self._heatpump._debug_raw
        if raw is None or raw == "":
            self._state = None
        else:
            try:
                val = int(raw, 16)
                if val > 32768:
                    val -= 65536
                self._state = val
            except ValueError:
                self._state = None
        self.async_write_ha_state()
