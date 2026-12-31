"""Constants for the RadiaCode integration."""

import re

from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo

DOMAIN = "radiacode"

# Config-entry data keys
CONF_ADDRESS = "address"
CONF_NAME = "name"

# Config-entry option keys
CONF_POLL_INTERVAL = "poll_interval"
DEFAULT_POLL_INTERVAL = 5    # seconds
MIN_POLL_INTERVAL = 5
MAX_POLL_INTERVAL = 300

# Spectrum poll interval (seconds); 0 disables spectrum polling
CONF_SPECTRUM_INTERVAL = "spectrum_interval"
DEFAULT_SPECTRUM_INTERVAL = 60
MAX_SPECTRUM_INTERVAL = 3600

# Experimental ATT write acknowledgments; compatibility mode stays the default.
CONF_ACKNOWLEDGED_WRITES = "acknowledged_writes"
DEFAULT_ACKNOWLEDGED_WRITES = False

# Sensor keys — must match RadiaCodeData field names exactly
SENSOR_DOSE_RATE        = "dose_rate"
SENSOR_COUNT_RATE       = "count_rate"
SENSOR_ACCUMULATED_DOSE = "accumulated_dose"
SENSOR_DOSE_COUNTER     = "dose_counter"
SENSOR_BATTERY          = "battery"
SENSOR_TEMPERATURE      = "temperature"
SENSOR_HARDNESS         = "hardness"

# Switch keys — must match RadiaCodeSettings field names exactly
SWITCH_SOUND_ON     = "sound_on"
SWITCH_VIBRO_ON     = "vibro_on"
SWITCH_DISPLAY_ON   = "display_on"
SWITCH_BACKLIGHT_ON = "display_backlight_on"

# Connection switch key (not a device setting — controls integration BLE state)
SWITCH_BLE_CONNECTED = "ble_connected"

# Number keys — must match RadiaCodeSettings field names exactly
NUMBER_DISPLAY_BRIGHTNESS = "display_brightness"
NUMBER_DR_ALARM_L1        = "dr_alarm_level1"
NUMBER_DR_ALARM_L2        = "dr_alarm_level2"
NUMBER_DS_ALARM_L1        = "ds_alarm_level1"
NUMBER_DS_ALARM_L2        = "ds_alarm_level2"
NUMBER_CR_ALARM_L1        = "cr_alarm_level1"
NUMBER_CR_ALARM_L2        = "cr_alarm_level2"

# Select keys — must match RadiaCodeSettings field names exactly
SELECT_DISPLAY_DIRECTION = "display_direction"
SELECT_DISPLAY_OFF_TIME  = "display_off_time"

# Button keys
BUTTON_DOSE_RESET = "dose_reset"
BUTTON_SPECTRUM_RESET = "spectrum_reset"

# Spectrum sensor key
SENSOR_SPECTRUM = "spectrum"

# Service names
SERVICE_GET_SPECTRUM = "get_spectrum"
ATTR_ACCUMULATED = "accumulated"

# Diagnostic sensor keys
SENSOR_RSSI = "rssi"

# Device-health sensor keys — must match RadiaCodeDiagnostics field names
SENSOR_SIPM_BIAS   = "sipm_bias_mv"
SENSOR_MCU_TEMP    = "mcu_temperature"
SENSOR_MCU_VREF    = "mcu_vref_mv"

# Removed-entity unique_id suffixes cleaned from the registry on setup
# (accelerometer registers are rejected over BLE by device firmware).
REMOVED_SENSOR_KEYS = ("acc_x", "acc_y", "acc_z")

# Radiation alarm enum sensor (moved from binary_sensor in 1.1.0)
SENSOR_RADIATION_ALARM = "radiation_alarm"
ALARM_STATE_NONE = "No Alarm"
ALARM_STATE_L1 = "L1 Alarm"
ALARM_STATE_L2 = "L2 Alarm"

# Binary sensor keys
BINARY_SENSOR_CONNECTIVITY = "connectivity"


def model_metadata(identity: str | None) -> dict[str, str]:
    """Return the public model field without turning a user label into a model."""
    # Advertisements can include both names, e.g. RadiaCode-103#RC-103-000123.
    value = (identity or "").rpartition("#")[2].strip()
    match = re.fullmatch(
        r"(?:RC-|Radiacode[- ])(101|102|103G?|110)(?:-[0-9]{1,16})?",
        value, re.IGNORECASE | re.ASCII,
    )
    if match:
        return {"model": f"Radiacode {match[1].upper()}"}
    # Omitting the field preserves a model already learned over Bluetooth.
    return {}


def build_device_info(address: str, name: str) -> DeviceInfo:
    """Build the device metadata shared by every entity on this detector.

    Centralised here so that manufacturer, model, and connection data are
    defined in exactly one place.  The serial number and firmware version
    are populated later by the coordinator once the BLE link is live.
    """
    return DeviceInfo(
        identifiers={(DOMAIN, address)},
        connections={(CONNECTION_BLUETOOTH, address)},
        name=name,
        manufacturer="Radiacode",
        **model_metadata(name),
    )
