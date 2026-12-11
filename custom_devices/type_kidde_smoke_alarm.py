"""Class to hold a custom Kidde smoke alarm accessory."""

import logging

from custom_components.homekit.accessories import TYPES, HomeAccessory
from custom_components.homekit.const import (
    CHAR_NAME,
    CHAR_SMOKE_DETECTED,
    CHAR_STATUS_LOW_BATTERY,
    MAX_NAME_LENGTH,
    SERV_SMOKE_SENSOR,
)
from custom_components.homekit.pyhap.const import CATEGORY_SENSOR
from pyhap.util import callback as pyhap_callback

from homeassistant.const import STATE_ON
from homeassistant.core import HassJobType, callback
from homeassistant.helpers.event import async_track_state_change_event

from .const import CONF_LINKED_LOW_BATTERY_SENSOR, CONF_SERVICE_NAME_PREFIX

_LOGGER = logging.getLogger(__name__)


@TYPES.register("KiddeSmokeAlarm")
class KiddeSmokeAlarm(HomeAccessory):
    """Generate a KiddeSmokeAlarm accessory."""

    def __init__(self, *args) -> None:
        """Initialize a KiddeSmokeAlarm accessory object."""
        super().__init__(*args, category=CATEGORY_SENSOR)
        prefix = self.config.get(CONF_SERVICE_NAME_PREFIX, self.display_name)

        # Smoke Sensor
        smoke_chars = [
            CHAR_NAME,
            CHAR_SMOKE_DETECTED,
        ]
        # Low Battery Characteristic
        self.linked_low_battery_sensor = self.config.get(CONF_LINKED_LOW_BATTERY_SENSOR)
        if self.linked_low_battery_sensor:
            _LOGGER.debug(
                "%s: Found linked low battery sensor %s",
                self.entity_id,
                self.linked_low_battery_sensor,
            )
            low_battery_sensor_state = self.hass.states.get(
                self.linked_low_battery_sensor
            )
            if low_battery_sensor_state:
                smoke_chars.append(CHAR_STATUS_LOW_BATTERY)

        serv_smoke = self.add_preload_service(
            SERV_SMOKE_SENSOR,
            smoke_chars,
        )
        serv_smoke.configure_char(
            CHAR_NAME,
            value=f"{prefix} Smoke Detected"[:MAX_NAME_LENGTH],
        )
        self.char_smoke_detected = serv_smoke.configure_char(
            CHAR_SMOKE_DETECTED,
            value=0,
        )
        if CHAR_STATUS_LOW_BATTERY in smoke_chars:
            self.char_low_battery_detected = serv_smoke.configure_char(
                CHAR_STATUS_LOW_BATTERY,
                value=0,
            )
            self._async_update_low_battery_sensor_state(low_battery_sensor_state)

        state = self.hass.states.get(self.entity_id)
        assert state
        self.async_update_state(state)

    @callback
    @pyhap_callback
    def run(self) -> None:
        """Handle accessory driver started event."""
        super().run()
        if self.linked_low_battery_sensor:
            self._subscriptions.append(
                async_track_state_change_event(
                    self.hass,
                    [self.linked_low_battery_sensor],
                    self._async_update_low_battery_sensor_event,
                    job_type=HassJobType.Callback,
                )
            )

    @callback
    def async_update_state(self, new_state):
        """Update accessory after state change."""
        current_state = new_state.state == STATE_ON
        _LOGGER.debug("%s: Set current state to %s", self.entity_id, current_state)
        self.char_smoke_detected.set_value(int(current_state))

    @callback
    def _async_update_low_battery_sensor_event(self, event):
        """Handle state change event listener callback."""
        self._async_update_low_battery_sensor_state(event.data.get("new_state"))

    @callback
    def _async_update_low_battery_sensor_state(self, new_state):
        """Handle linked low battery sensor state change to update HomeKit value."""
        current_state = new_state.state == STATE_ON
        _LOGGER.debug("%s: Set low battery state to %s", self.entity_id, current_state)
        self.char_low_battery_detected.set_value(int(current_state))
