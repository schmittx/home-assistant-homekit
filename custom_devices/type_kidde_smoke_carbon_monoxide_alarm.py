"""Class to hold a custom Kidde smoke and carbon monoxide alarm accessory."""

import logging

from custom_components.homekit.accessories import TYPES, HomeAccessory
from custom_components.homekit.const import (
    CHAR_CARBON_MONOXIDE_DETECTED,
    CHAR_NAME,
    CHAR_SMOKE_DETECTED,
    CHAR_STATUS_LOW_BATTERY,
    MAX_NAME_LENGTH,
    SERV_CARBON_MONOXIDE_SENSOR,
    SERV_SMOKE_SENSOR,
)
from custom_components.homekit.pyhap.const import CATEGORY_SENSOR
from pyhap.util import callback as pyhap_callback

from homeassistant.const import STATE_ON
from homeassistant.core import HassJobType, callback
from homeassistant.helpers.event import async_track_state_change_event

from .const import (
    CONF_LINKED_CARBON_MONOXIDE_SENSOR,
    CONF_LINKED_LOW_BATTERY_SENSOR,
    CONF_LINKED_SMOKE_SENSOR,
    CONF_SERVICE_NAME_PREFIX,
)

_LOGGER = logging.getLogger(__name__)


@TYPES.register("KiddeSmokeCarbonMonoxideAlarm")
class KiddeSmokeCarbonMonoxideAlarm(HomeAccessory):
    """Generate a KiddeSmokeCarbonMonoxideAlarm accessory."""

    def __init__(self, *args) -> None:
        """Initialize a KiddeSmokeCarbonMonoxideAlarm accessory object."""
        super().__init__(*args, category=CATEGORY_SENSOR)
        prefix = self.config.get(CONF_SERVICE_NAME_PREFIX, self.display_name)

        self.linked_low_battery_sensor = self.config.get(CONF_LINKED_LOW_BATTERY_SENSOR)

        # Smoke Sensor
        self.linked_smoke_sensor = self.config.get(CONF_LINKED_SMOKE_SENSOR)
        if self.linked_smoke_sensor:
            smoke_chars = [
                CHAR_NAME,
                CHAR_SMOKE_DETECTED,
            ]
            if self.linked_low_battery_sensor:
                _LOGGER.debug(
                    "%s: Found linked low battery sensor %s",
                    self.linked_smoke_sensor,
                    self.linked_low_battery_sensor,
                )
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
                self.char_smoke_low_battery_detected = serv_smoke.configure_char(
                    CHAR_STATUS_LOW_BATTERY,
                    value=0,
                )
            smoke_sensor_state = self.hass.states.get(self.linked_smoke_sensor)
            assert smoke_sensor_state
            self._async_update_smoke_sensor_state(smoke_sensor_state)

        # Carbon Monoxide Sensor
        self.linked_carbon_monoxide_sensor = self.config.get(
            CONF_LINKED_CARBON_MONOXIDE_SENSOR
        )
        if self.linked_carbon_monoxide_sensor:
            carbon_monoxide_chars = [
                CHAR_NAME,
                CHAR_CARBON_MONOXIDE_DETECTED,
            ]
            if self.linked_low_battery_sensor:
                _LOGGER.debug(
                    "%s: Found linked low battery sensor %s",
                    self.linked_carbon_monoxide_sensor,
                    self.linked_low_battery_sensor,
                )
                carbon_monoxide_chars.append(CHAR_STATUS_LOW_BATTERY)

            serv_carbon_monoxide = self.add_preload_service(
                SERV_CARBON_MONOXIDE_SENSOR,
                carbon_monoxide_chars,
            )
            serv_smoke.add_linked_service(serv_carbon_monoxide)
            serv_carbon_monoxide.configure_char(
                CHAR_NAME,
                value=f"{prefix} Carbon Monoxide Detected"[:MAX_NAME_LENGTH],
            )
            self.char_carbon_monoxide_detected = serv_carbon_monoxide.configure_char(
                CHAR_CARBON_MONOXIDE_DETECTED,
                value=0,
            )
            if CHAR_STATUS_LOW_BATTERY in carbon_monoxide_chars:
                self.char_carbon_monoxide_low_battery_detected = (
                    serv_carbon_monoxide.configure_char(
                        CHAR_STATUS_LOW_BATTERY,
                        value=0,
                    )
                )
            carbon_monoxide_sensor_state = self.hass.states.get(
                self.linked_carbon_monoxide_sensor
            )
            assert carbon_monoxide_sensor_state
            self._async_update_carbon_monoxide_sensor_state(
                carbon_monoxide_sensor_state
            )

        if self.linked_low_battery_sensor:
            low_battery_sensor_state = self.hass.states.get(
                self.linked_low_battery_sensor
            )
            assert low_battery_sensor_state
            self._async_update_low_battery_sensor_state(low_battery_sensor_state)

        state = self.hass.states.get(self.entity_id)
        assert state
        self.async_update_state(state)

    @callback
    @pyhap_callback
    def run(self) -> None:
        """Handle accessory driver started event."""
        super().run()
        if self.linked_smoke_sensor:
            self._subscriptions.append(
                async_track_state_change_event(
                    self.hass,
                    [self.linked_smoke_sensor],
                    self._async_update_smoke_sensor_event,
                    job_type=HassJobType.Callback,
                )
            )
        if self.linked_carbon_monoxide_sensor:
            self._subscriptions.append(
                async_track_state_change_event(
                    self.hass,
                    [self.linked_carbon_monoxide_sensor],
                    self._async_update_carbon_monoxide_sensor_event,
                    job_type=HassJobType.Callback,
                )
            )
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
        return

    @callback
    def _async_update_smoke_sensor_event(self, event):
        """Handle state change event listener callback."""
        self._async_update_smoke_sensor_state(event.data.get("new_state"))

    @callback
    def _async_update_smoke_sensor_state(self, new_state):
        """Handle linked smoke sensor state change to update HomeKit value."""
        current_state = new_state.state == STATE_ON
        _LOGGER.debug(
            "%s: Set smoke state to %s",
            self.linked_smoke_sensor,
            current_state,
        )
        self.char_smoke_detected.set_value(int(current_state))

    @callback
    def _async_update_carbon_monoxide_sensor_event(self, event):
        """Handle state change event listener callback."""
        self._async_update_carbon_monoxide_sensor_state(event.data.get("new_state"))

    @callback
    def _async_update_carbon_monoxide_sensor_state(self, new_state):
        """Handle linked carbon monoxide sensor state change to update HomeKit value."""
        current_state = new_state.state == STATE_ON
        _LOGGER.debug(
            "%s: Set carbon monoxide state to %s",
            self.linked_carbon_monoxide_sensor,
            current_state,
        )
        self.char_carbon_monoxide_detected.set_value(int(current_state))

    @callback
    def _async_update_low_battery_sensor_event(self, event):
        """Handle state change event listener callback."""
        self._async_update_low_battery_sensor_state(event.data.get("new_state"))

    @callback
    def _async_update_low_battery_sensor_state(self, new_state):
        """Handle linked low battery sensor state change to update HomeKit value."""
        current_state = new_state.state == STATE_ON
        _LOGGER.debug(
            "%s: Set smoke low battery state to %s",
            self.linked_low_battery_sensor,
            current_state,
        )
        if self.linked_smoke_sensor:
            self.char_smoke_low_battery_detected.set_value(int(current_state))
        if self.linked_carbon_monoxide_sensor:
            self.char_carbon_monoxide_low_battery_detected.set_value(int(current_state))
