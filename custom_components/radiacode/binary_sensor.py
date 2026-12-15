"""Binary sensor platform for the RadiaCode integration.

One binary sensor per device:
  • Connectivity — True when the BLE link is active (diagnostic)

The Radiation Alarm entity lives in the sensor platform (enum sensor with
No Alarm / L1 Alarm / L2 Alarm states) as of 1.1.0.
"""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    BINARY_SENSOR_CONNECTIVITY,
    CONF_ADDRESS,
    CONF_NAME,
    DOMAIN,
    build_device_info,
)
from .coordinator import RadiaCodeCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up RadiaCode binary sensors from a config entry."""
    coordinator: RadiaCodeCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([RadiaCodeConnectivitySensor(coordinator, entry)])


class RadiaCodeConnectivitySensor(
    CoordinatorEntity[RadiaCodeCoordinator], BinarySensorEntity
):
    """Binary sensor showing the active BLE connection state.

    Reflects whether the BLE link is currently established.  Unlike the
    BLE Connection switch (which is a user control), this is a read-only
    diagnostic that reports the true underlying connection state.

    This sensor is always available in HA — it can show "Disconnected"
    even when the coordinator has no fresh data.
    """

    _attr_has_entity_name = True
    _attr_name = "BLE Connected"
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    # Keep existing registry entries and automations. New devices use Monitoring status.
    _attr_entity_registry_enabled_default = False

    def __init__(
        self,
        coordinator: RadiaCodeCoordinator,
        entry: ConfigEntry,
    ) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.data[CONF_ADDRESS]}-{BINARY_SENSOR_CONNECTIVITY}"
        self._attr_device_info = build_device_info(
            entry.data[CONF_ADDRESS],
            entry.data.get(CONF_NAME, entry.data[CONF_ADDRESS]),
        )

    @property
    def available(self) -> bool:
        """Always available — connection state is knowable regardless of poll success."""
        return True

    @property
    def is_on(self) -> bool:
        """Return True when the BLE link to the device is active."""
        return self.coordinator.is_ble_connected

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Expose connection diagnostics as entity attributes."""
        return self.coordinator.bluetooth_connection_attributes
