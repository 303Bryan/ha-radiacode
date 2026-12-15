"""Sensor platform for the RadiaCode integration.

Sensors per device:
  • Dose Rate          µSv/h   — real-time ambient radiation dose rate
  • Count Rate         cps     — raw detector counts per second
  • Accumulated Dose   µSv     — total dose since last reset
  • Dose Counter       µSv     — independent non-resettable counter (supported firmware)
  • Hardness           —       — spectral hardness coefficient (µR/h ÷ cps)
  • Dose Rate / Count Rate / Accumulated Dose Alarm — calculated L1/L2 levels
  • Battery            %       — device battery level (diagnostic)
  • Temperature        °C      — device temperature (diagnostic)
  • RSSI               dBm     — BLE signal strength from advertisements (diagnostic)
"""

from __future__ import annotations

import logging
import math
import time
from typing import Any, Optional

from homeassistant.components import bluetooth
from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    PERCENTAGE,
    SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
    UnitOfElectricPotential,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    ALARM_STATE_L1,
    ALARM_STATE_L2,
    ALARM_STATE_NONE,
    CONF_ADDRESS,
    CONF_NAME,
    DOMAIN,
    SENSOR_ACCUMULATED_DOSE,
    SENSOR_BATTERY,
    SENSOR_COUNT_RATE,
    SENSOR_DOSE_RATE,
    SENSOR_DOSE_COUNTER,
    SENSOR_HARDNESS,
    SENSOR_MCU_TEMP,
    SENSOR_MCU_VREF,
    SENSOR_RADIATION_ALARM,
    SENSOR_RSSI,
    SENSOR_SIPM_BIAS,
    SENSOR_SPECTRUM,
    SENSOR_TEMPERATURE,
    build_device_info,
)
from .coordinator import RadiaCodeCoordinator
from .radiacode_ble.protocol import RadiaCodeData, Spectrum

_LOGGER = logging.getLogger(__name__)

SENSOR_DESCRIPTIONS: tuple[SensorEntityDescription, ...] = (
    SensorEntityDescription(
        key=SENSOR_DOSE_RATE,
        name="Dose Rate",
        native_unit_of_measurement="µSv/h",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=4,
        icon="mdi:radioactive",
    ),
    SensorEntityDescription(
        key=SENSOR_COUNT_RATE,
        name="Count Rate",
        native_unit_of_measurement="cps",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        icon="mdi:pulse",
    ),
    SensorEntityDescription(
        key=SENSOR_ACCUMULATED_DOSE,
        name="Accumulated Dose",
        native_unit_of_measurement="µSv",
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=4,
        icon="mdi:radioactive",
    ),
    SensorEntityDescription(
        # Radiation hardness — dimensionless (µR/h ÷ cps), matching the
        # coefficient shown by the Radiacode mobile app.  Characterises
        # which energies dominate the spectrum independent of intensity;
        # each isotope has a characteristic hardness value.
        key=SENSOR_HARDNESS,
        name="Hardness",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        icon="mdi:chart-bell-curve",
    ),
    SensorEntityDescription(
        key=SENSOR_BATTERY,
        name="Battery",
        native_unit_of_measurement=PERCENTAGE,
        device_class=SensorDeviceClass.BATTERY,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    SensorEntityDescription(
        key=SENSOR_TEMPERATURE,
        name="Temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    SensorEntityDescription(
        key=SENSOR_DOSE_COUNTER,
        name="Dose Counter",
        native_unit_of_measurement="µSv",
        # This independent device counter is not affected by the dose reset.
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=2,
        icon="mdi:counter",
    ),
)


# Optional views of the existing measurements. Never change a recorder series
# in place or write a display preference to the detector.
ALTERNATE_UNITS = (
    (SENSOR_COUNT_RATE, 60, SensorEntityDescription(
        key="count_rate_cpm", translation_key="count_rate_cpm",
        native_unit_of_measurement="cpm", state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1, icon="mdi:pulse",
        entity_registry_enabled_default=False,
    )),
    (SENSOR_DOSE_RATE, 100, SensorEntityDescription(
        key="dose_rate_urem_h", translation_key="dose_rate_urem_h",
        native_unit_of_measurement="µrem/h", state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2, icon="mdi:radioactive",
        entity_registry_enabled_default=False,
    )),
    (SENSOR_ACCUMULATED_DOSE, 100, SensorEntityDescription(
        key="accumulated_dose_urem", translation_key="accumulated_dose_urem",
        native_unit_of_measurement="µrem", state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=2, icon="mdi:radioactive",
        entity_registry_enabled_default=False,
    )),
)


# Device-health sensors, read from VSFR registers ~once per minute.
# Hardware-verified on RC-103 FW 4.14 (SiPM bias ~27 V, MCU temp in
# centi-°C, Vref ~2.1 V).  A register a firmware rejects shows as Unknown.
HEALTH_SENSOR_DESCRIPTIONS: tuple[SensorEntityDescription, ...] = (
    SensorEntityDescription(
        key=SENSOR_SIPM_BIAS,
        name="SiPM Bias Voltage",
        native_unit_of_measurement=UnitOfElectricPotential.MILLIVOLT,
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    SensorEntityDescription(
        key=SENSOR_MCU_TEMP,
        name="MCU Temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key=SENSOR_MCU_VREF,
        name="MCU Vref",
        native_unit_of_measurement=UnitOfElectricPotential.MILLIVOLT,
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up RadiaCode sensors from a config entry."""
    coordinator: RadiaCodeCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities: list = [
        RadiaCodeSensor(coordinator, entry, description)
        for description in SENSOR_DESCRIPTIONS
    ]
    entities.extend(
        RadiaCodeSensor(coordinator, entry, description, source=source, scale=scale)
        for source, scale, description in ALTERNATE_UNITS
    )
    entities.append(RadiaCodeMonitoringSensor(coordinator, entry))
    entities.extend(
        RadiaCodeHealthSensor(coordinator, entry, description)
        for description in HEALTH_SENSOR_DESCRIPTIONS
    )
    entities.append(RadiaCodeRSSISensor(coordinator, entry))
    entities.append(RadiaCodeRadiationAlarmSensor(coordinator, entry))
    entities.extend(RadiaCodeRadiationAlarmSensor(coordinator, entry, kind)
                    for kind in (SENSOR_COUNT_RATE, SENSOR_ACCUMULATED_DOSE))
    entities.extend(RadiaCodeQualitySensor(coordinator, entry, kind)
                    for kind in (SENSOR_DOSE_RATE, SENSOR_COUNT_RATE))
    entities.append(RadiaCodeTemperatureStatusSensor(coordinator, entry))
    entities.append(RadiaCodeSpectrumSensor(coordinator, entry))
    async_add_entities(entities)


class RadiaCodeSensor(CoordinatorEntity[RadiaCodeCoordinator], SensorEntity):
    """A single RadiaCode sensor entity backed by the polling coordinator."""

    _attr_has_entity_name = True
    _unrecorded_attributes = frozenset({
        "measurement_age_seconds", "battery_age_seconds", "temperature_age_seconds",
    })

    def __init__(
        self,
        coordinator: RadiaCodeCoordinator,
        entry: ConfigEntry,
        description: SensorEntityDescription,
        *,
        source: str | None = None,
        scale: int = 1,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._source = source or description.key
        self._scale = scale
        self._attr_unique_id = f"{entry.data[CONF_ADDRESS]}-{description.key}"
        self._attr_device_info = build_device_info(
            entry.data[CONF_ADDRESS],
            entry.data.get(CONF_NAME, entry.data[CONF_ADDRESS]),
        )

    @property
    def available(self) -> bool:
        """Hold a recent sample during brief BLE recovery, then expire it."""
        if self._source == SENSOR_ACCUMULATED_DOSE:
            return self.coordinator.accumulated_dose_fresh
        return self.coordinator.measurement_available

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Distinguish a cached measurement from current acquisition."""
        if self._source == SENSOR_ACCUMULATED_DOSE:
            return self.coordinator.accumulated_dose_status
        attrs = self.coordinator.measurement_attributes
        if self._source in (SENSOR_DOSE_RATE, SENSOR_COUNT_RATE):
            attrs.update(self.coordinator.radiation_quality(self._source))
        elif self._source == SENSOR_BATTERY:
            attrs["battery_age_seconds"] = self.coordinator.battery_age_seconds
        elif self._source == SENSOR_TEMPERATURE:
            status = self.coordinator.detector_temperature_status
            attrs["temperature_age_seconds"] = status["temperature_age_seconds"]
            attrs["temperature_fresh"] = status["status"] is not None
        return attrs

    @property
    def native_value(self) -> Optional[float]:
        """Return the current sensor value from the coordinator's data."""
        if self.coordinator.data is None:
            return None
        data: RadiaCodeData = self.coordinator.data.sensors
        value = getattr(data, self._source, None)
        return value if value is None or self._scale == 1 else value * self._scale


class RadiaCodeMonitoringSensor(CoordinatorEntity[RadiaCodeCoordinator], SensorEntity):
    """Always show why monitoring is paused, even before the first sample."""

    _attr_has_entity_name = True
    _attr_translation_key = "monitoring_status"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:bluetooth-connect"
    _attr_options = [
        "disabled", "waiting_for_advertisement", "reconnecting",
        "waiting_for_measurement", "live", "cached", "stale",
    ]
    # Keep high-frequency timing and identifying details out of recorder history.
    _unrecorded_attributes = frozenset({
        "last_sample_at", "last_poll_duration", "last_error",
        "active_connection_source", "active_connection_source_name",
    })

    def __init__(self, coordinator: RadiaCodeCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        address = entry.data[CONF_ADDRESS]
        self._attr_unique_id = f"{address}-monitoring_status"
        self._attr_device_info = build_device_info(address, entry.data.get(CONF_NAME, address))

    @property
    def available(self) -> bool:
        return True

    @property
    def native_value(self) -> str:
        return self.coordinator.monitoring_status

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {
            "ble_connected": self.coordinator.is_ble_connected,
            **self.coordinator.bluetooth_connection_attributes,
            "last_sample_at": self.coordinator.last_sample_at,
            "measurement_available": self.coordinator.measurement_available,
        }


class RadiaCodeHealthSensor(RadiaCodeSensor):
    """A device-health sensor backed by the diagnostics VSFR batch."""

    @property
    def native_value(self) -> Optional[float]:
        """Return the current value from the coordinator's diagnostics."""
        if self.coordinator.data is None:
            return None
        return getattr(
            self.coordinator.data.diagnostics,
            self.entity_description.key,
            None,
        )


# Keep showing the last known RSSI for this long after the scanner history
# expires while the device is NOT connected.  While a BLE connection is
# active the device stops advertising entirely, so the cache is used for
# the whole duration of the connection regardless of age.
_RSSI_CACHE_TTL = 15 * 60  # seconds


class RadiaCodeRSSISensor(CoordinatorEntity[RadiaCodeCoordinator], SensorEntity):
    """BLE signal strength (RSSI) reported by the HA Bluetooth scanner.

    RSSI is sourced from BLE advertisement packets.  While the integration
    holds an active BLE connection the device stops advertising, so the HA
    scanner's advertisement history expires and would otherwise read
    "Unknown" for most of the time (the connection is open ~continuously).
    To avoid the intermittent gaps this caused, the sensor caches the last
    observed RSSI and keeps reporting it while the connection is active,
    plus a grace window after the last advertisement when disconnected.

    In addition to the coordinator poll, this entity subscribes to BLE
    advertisement callbacks so the value refreshes whenever the scanner
    actually receives a new advertisement.
    """

    _attr_has_entity_name = True
    _attr_name = "Signal Strength"
    _attr_native_unit_of_measurement = SIGNAL_STRENGTH_DECIBELS_MILLIWATT
    _attr_device_class = SensorDeviceClass.SIGNAL_STRENGTH
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self,
        coordinator: RadiaCodeCoordinator,
        entry: ConfigEntry,
    ) -> None:
        super().__init__(coordinator)
        self._address: str = entry.data[CONF_ADDRESS]
        self._attr_unique_id = f"{self._address}-{SENSOR_RSSI}"
        self._attr_device_info = build_device_info(
            self._address,
            entry.data.get(CONF_NAME, self._address),
        )
        self._last_rssi: Optional[int] = None
        self._last_seen: float = 0.0

    async def async_added_to_hass(self) -> None:
        """Subscribe to BLE advertisements for real-time RSSI updates."""
        await super().async_added_to_hass()
        self.async_on_remove(
            bluetooth.async_register_callback(
                self.hass,
                self._handle_bluetooth_update,
                bluetooth.BluetoothCallbackMatcher(
                    address=self._address,
                ),
                bluetooth.BluetoothScanningMode.PASSIVE,
            )
        )

    def _handle_bluetooth_update(
        self,
        service_info: bluetooth.BluetoothServiceInfoBleak,
        change: bluetooth.BluetoothChange,
    ) -> None:
        """Called on each BLE advertisement — triggers an immediate state write."""
        self.async_write_ha_state()

    @property
    def available(self) -> bool:
        """Always available — RSSI comes from BT advertisements, not the connection."""
        return True

    @property
    def native_value(self) -> Optional[int]:
        """Return the most recent RSSI, falling back to the cached value.

        Checks connectable scanner history first, then non-connectable
        (passive proxies).  When the scanner history has expired — which
        is the norm while the device is connected, since a connected BLE
        peripheral does not advertise — the cached value is returned.
        """
        service_info = bluetooth.async_last_service_info(
            self.hass, self._address, connectable=True
        )
        if service_info is None:
            service_info = bluetooth.async_last_service_info(
                self.hass, self._address, connectable=False
            )
        if service_info is not None:
            self._last_rssi = service_info.rssi
            self._last_seen = time.monotonic()
            return service_info.rssi

        if self._last_rssi is None:
            return None
        # No advertisement history: while connected the device can't
        # advertise, so the cache is authoritative.  When disconnected,
        # honour the cache only within the grace window.
        if self.coordinator.is_ble_connected:
            return self._last_rssi
        if time.monotonic() - self._last_seen <= _RSSI_CACHE_TTL:
            return self._last_rssi
        return None


# Device alarm thresholds are stored in µR/h; dose rate is µSv/h.
_uR_PER_uSv = 100.0


class RadiaCodeQualitySensor(CoordinatorEntity[RadiaCodeCoordinator], SensorEntity):
    """Calculated quality of the currently accepted radiation sample."""

    _attr_has_entity_name = True
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["normal", "reduced"]
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:check-decagram-outline"

    def __init__(self, coordinator, entry, kind: str) -> None:
        super().__init__(coordinator)
        self._kind = kind
        self._attr_name = "Dose Rate Quality" if kind == SENSOR_DOSE_RATE else "Count Rate Quality"
        self._attr_unique_id = f"{entry.data[CONF_ADDRESS]}-{kind}_quality"
        self._attr_device_info = build_device_info(entry.data[CONF_ADDRESS], entry.data.get(CONF_NAME, entry.data[CONF_ADDRESS]))

    @property
    def available(self) -> bool:
        return self.coordinator.measurement_available

    @property
    def native_value(self) -> Optional[str]:
        quality = self.coordinator.radiation_quality(self._kind)["quality"]
        return None if quality == "unknown" else quality

    @property
    def extra_state_attributes(self) -> dict:
        return self.coordinator.radiation_quality(self._kind)


class RadiaCodeTemperatureStatusSensor(CoordinatorEntity[RadiaCodeCoordinator], SensorEntity):
    """Calculated detector-temperature range status with a bounded lifetime."""

    _attr_has_entity_name = True
    _attr_name = "Detector Temperature Status"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["normal", "low", "high"]
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:thermometer-alert"
    _unrecorded_attributes = frozenset({"temperature_age_seconds"})

    def __init__(self, coordinator, entry) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.data[CONF_ADDRESS]}-detector_temperature_status"
        self._attr_device_info = build_device_info(entry.data[CONF_ADDRESS], entry.data.get(CONF_NAME, entry.data[CONF_ADDRESS]))

    @property
    def available(self) -> bool:
        return not self.coordinator.user_disconnected

    @property
    def native_value(self) -> Optional[str]:
        return self.coordinator.detector_temperature_status["status"]

    @property
    def extra_state_attributes(self) -> dict:
        return self.coordinator.detector_temperature_status


class RadiaCodeRadiationAlarmSensor(
    CoordinatorEntity[RadiaCodeCoordinator], SensorEntity
):
    """Calculated threshold level, not the firmware's latched alarm state.

    States: "No Alarm", "L1 Alarm", "L2 Alarm" — compared against the
    device's own L1/L2 thresholds for the selected measurement, independently
    of sound/vibration. Threshold attributes use µSv/h, cps, or µSv.

    Replaces the Safe/Unsafe binary sensor from 1.0.0; an enum sensor can
    represent the L1/L2 distinction directly in its state.
    """

    _attr_has_entity_name = True
    _attr_name = "Dose Rate Alarm"
    _unrecorded_attributes = frozenset({"measurement_age_seconds"})
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = [ALARM_STATE_NONE, ALARM_STATE_L1, ALARM_STATE_L2]

    def __init__(
        self,
        coordinator: RadiaCodeCoordinator,
        entry: ConfigEntry,
        kind: str = SENSOR_DOSE_RATE,
    ) -> None:
        super().__init__(coordinator)
        self._kind = kind
        key, self._attr_name = {
            SENSOR_DOSE_RATE: (SENSOR_RADIATION_ALARM, "Dose Rate Alarm"),
            SENSOR_COUNT_RATE: ("count_rate_alarm", "Count Rate Alarm"),
            SENSOR_ACCUMULATED_DOSE: ("accumulated_dose_alarm", "Accumulated Dose Alarm"),
        }[kind]
        self._attr_unique_id = (
            f"{entry.data[CONF_ADDRESS]}-{key}"
        )
        self._attr_device_info = build_device_info(
            entry.data[CONF_ADDRESS],
            entry.data.get(CONF_NAME, entry.data[CONF_ADDRESS]),
        )

    @property
    def available(self) -> bool:
        """Keep the alarm state available for the same bounded sample lease."""
        if self._kind == SENSOR_ACCUMULATED_DOSE:
            return self.coordinator.accumulated_dose_fresh
        return self.coordinator.measurement_available

    def _thresholds(self) -> tuple[Optional[float], Optional[float]]:
        """Return (L1, L2) in the selected measurement units, or None if unknown."""
        if self.coordinator.data is None:
            return None, None
        settings = self.coordinator.data.settings
        prefix, scale = {
            SENSOR_DOSE_RATE: ("dr", _uR_PER_uSv),
            SENSOR_COUNT_RATE: ("cr", 10.0),
            SENSOR_ACCUMULATED_DOSE: ("ds", _uR_PER_uSv),
        }[self._kind]
        l1 = getattr(settings, f"{prefix}_alarm_level1")
        l2 = getattr(settings, f"{prefix}_alarm_level2")
        return (
            l1 / scale if l1 is not None else None,
            l2 / scale if l2 is not None else None,
        )

    @property
    def native_value(self) -> Optional[str]:
        """Return the current alarm state."""
        if self.coordinator.data is None:
            return None
        value = getattr(self.coordinator.data.sensors, self._kind)
        l1, l2 = self._thresholds()
        if value is None or not math.isfinite(value) or l1 is None or l1 <= 0:
            return None
        if l2 is not None and l2 > 0 and value >= l2:
            return ALARM_STATE_L2
        if value >= l1:
            return ALARM_STATE_L1
        return ALARM_STATE_NONE

    @property
    def icon(self) -> str:
        """Reflect the alarm state in the icon."""
        state = self.native_value
        if state == ALARM_STATE_L2:
            return "mdi:alert-octagram"
        if state == ALARM_STATE_L1:
            return "mdi:alert"
        return "mdi:shield-check"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Expose the alarm thresholds for automations."""
        l1, l2 = self._thresholds()
        unit = {SENSOR_DOSE_RATE: "usv_h", SENSOR_COUNT_RATE: "cps", SENSOR_ACCUMULATED_DOSE: "usv"}[self._kind]
        attrs: dict[str, Any] = {"source": "calculated", "measurement": self._kind}
        if self._kind == SENSOR_ACCUMULATED_DOSE:
            attrs.update(self.coordinator.accumulated_dose_status)
        if l1 is not None:
            attrs[f"level1_threshold_{unit}"] = l1
        if l2 is not None:
            attrs[f"level2_threshold_{unit}"] = l2
        return attrs


class RadiaCodeSpectrumSensor(
    CoordinatorEntity[RadiaCodeCoordinator], SensorEntity
):
    """Gamma spectrum snapshot.

    State is the total count across all channels; the full per-channel
    histogram and the channel→keV calibration live in attributes, ready
    for charting (e.g. a Plotly Graph Card — see the README for a
    copy-paste example) or for the ``radiacode.get_spectrum`` action.

    The ``channels`` attribute (1024 integers) is excluded from the
    recorder so spectrum snapshots don't bloat the HA database.
    """

    _attr_has_entity_name = True
    _attr_name = "Spectrum"
    _attr_icon = "mdi:chart-histogram"
    _attr_native_unit_of_measurement = "counts"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _unrecorded_attributes = frozenset({"channels"})

    def __init__(
        self,
        coordinator: RadiaCodeCoordinator,
        entry: ConfigEntry,
    ) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.data[CONF_ADDRESS]}-{SENSOR_SPECTRUM}"
        self._attr_device_info = build_device_info(
            entry.data[CONF_ADDRESS],
            entry.data.get(CONF_NAME, entry.data[CONF_ADDRESS]),
        )
        self._cached_spectrum: Optional[Spectrum] = None
        self._cached_spectrum_metadata: Optional[dict[str, Any]] = None
        self._attr_native_value: Optional[int] = None
        self._attr_extra_state_attributes: dict[str, Any] = {}
        self._last_available = self.available
        self._refresh_spectrum_cache()

    async def async_added_to_hass(self) -> None:
        """Prepare the latest snapshot before Home Assistant's first state write."""
        await super().async_added_to_hass()
        self._refresh_spectrum_cache()
        self._last_available = self.available

    def _refresh_spectrum_cache(self) -> bool:
        """Refresh snapshots once and publish scalar metadata independently."""
        spectrum = (
            self.coordinator.data.spectrum
            if self.coordinator.data is not None
            else None
        )
        metadata = self.coordinator.spectrum_entity_attributes
        spectrum_changed = spectrum is not self._cached_spectrum
        metadata_changed = metadata != self._cached_spectrum_metadata
        # Normal radiation polls reuse both the snapshot and scalar metadata.
        # They must not repeatedly traverse all 1024 spectrum channels.
        if not spectrum_changed and not metadata_changed:
            return False
        self._cached_spectrum_metadata = dict(metadata)
        if not spectrum_changed:
            # Preserve already published attribute dictionaries while reusing
            # the entity-owned histogram without copying or summing it again.
            self._attr_extra_state_attributes = {
                **self._attr_extra_state_attributes, **metadata,
            }
            return True

        self._cached_spectrum = spectrum
        if spectrum is None:
            self._attr_native_value = None
            self._attr_extra_state_attributes = dict(metadata)
            return True

        # Keep an entity-owned copy so a published state's histogram remains
        # consistent with its total even if the source list is later changed.
        channels = list(spectrum.counts)
        self._attr_native_value = sum(channels)
        self._attr_extra_state_attributes = {
            "duration_s": spectrum.duration_s,
            "channel_count": len(channels),
            "calibration_a0": spectrum.a0,
            "calibration_a1": spectrum.a1,
            "calibration_a2": spectrum.a2,
            "truncated": spectrum.truncated,
            "channels": channels,
            **metadata,
        }
        return True

    @callback
    def _handle_coordinator_update(self) -> None:
        """Publish spectrum, scalar metadata and availability changes."""
        spectrum_changed = self._refresh_spectrum_cache()
        available = self.available
        if spectrum_changed or available != self._last_available:
            self._last_available = available
            self.async_write_ha_state()
