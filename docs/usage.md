# Using Radiacode

[Documentation index](README.md) · [Installation](../README.md)

## Setup notes

Use Home Assistant 2026.9.4 or newer with a Radiacode 1XX detector and a local Bluetooth adapter or ESPHome proxy. Active Bluetooth connections must be enabled on the proxy. Close other Bluetooth clients before connecting; pairing through the Radiacode phone app is not required. Radiacode ZERO is not supported by this release.

In **Device info**, Home Assistant shows the product name (for example, **Radiacode 103**) above **by Radiacode**. If you added the detector manually with a custom name, the model can appear after the first successful Bluetooth connection. Your chosen name stays the same.

## Sensors

| Sensor | Unit | Description |
|--------|------|-------------|
| Dose Rate | µSv/h | Real-time ambient radiation dose rate |
| Count Rate | cps | Raw detector counts per second |
| Accumulated Dose | µSv | Total dose accumulated since last device reset |
| Dose Counter | µSv | Independent non-resettable counter on supported firmware; unaffected by Reset Accumulated Dose |
| Hardness | — | Dose-rate/count-rate ratio using the device convention (µR/h ÷ cps) |
| Battery | % | Device battery level *(diagnostic)* |
| Temperature | °C | Device internal temperature *(diagnostic)* |
| Signal Strength | dBm | BLE RSSI from advertisements *(diagnostic)* |
| Monitoring status | — | Bluetooth and measurement state, including while disconnected *(diagnostic)* |
| SiPM Bias Voltage | mV | Detector bias voltage *(diagnostic)* |
| MCU Temperature | °C | Processor temperature *(diagnostic, disabled by default)* |
| MCU Vref | mV | Processor reference voltage *(diagnostic, disabled by default)* |

> Device-health sensors are read once per minute and are hardware-verified on RC-103 firmware 4.14. Enable the disabled-by-default entities under the entity settings if you want them.

### Monitoring status

Open **Monitoring status** under Diagnostics to check Bluetooth and the measurement stream together. For an automation that runs on each new reading, watch for changes to `last_sample_at` while the status is `live`. The status can stay `live` across many readings. To check the Bluetooth link alone, use the `ble_connected` attribute.

| State for automations | Meaning |
|---|---|
| `disabled` | **Detector connection off**. The BLE Connection switch is off or the integration is stopping. |
| `waiting_for_advertisement` | **Waiting for detector signal**. Check that the detector is in range and the mobile app has disconnected. |
| `reconnecting` | The link is down and the integration is retrying on its normal schedule |
| `waiting_for_measurement` | Bluetooth is connected and the first accepted pair is still pending |
| `live` | **Live**. The latest check returned fresh dose-rate and count-rate readings. |
| `cached` | Bluetooth is connected and a recent pair remains available while awaiting new data |
| `stale` | Bluetooth is connected but the last accepted pair has expired |

Expand the attributes for more detail.

| Attribute | What it tells you |
|---|---|
| `ble_connected` | Whether the physical link is up, even while waiting for the first measurement or using cached readings |
| `measurement_available` | Whether the dose and count pair is still usable, including during a brief reconnect |
| `last_sample_at` | When HA received the last accepted pair in UTC. It starts empty after a reload. Repeated packets leave it unchanged. |
| `active_connection_source_name`, `active_connection_source` | Name and identifier of the active adapter or proxy, when available. Both clear on disconnect. |
| `connection_route_id`, `connection_source_evidence` | A session-specific route number and how the [active proxy](troubleshooting.md#identify-the-connected-proxy) was identified |
| `connection_count` | Successful Bluetooth connections since the integration loaded |
| `last_poll_duration` | Duration of the most recent completed poll in seconds. Appears after the first poll. |
| `last_error` | Problem reported by the latest primary poll, if any. A fresh pair clears it. |

For example, `ble_connected` can be true while the status is `stale`. During a brief reconnect, `ble_connected` can be false while `measurement_available` is still true. See [connection troubleshooting](troubleshooting.md#sensor-goes-unavailable-periodically).

Battery and Temperature update on their own schedules. Check `battery_age_seconds` or `temperature_age_seconds` for the age of that observation at the last update. The older `measurement_age_seconds` attribute describes the dose/count pair. Temperature keeps the last displayed value when `temperature_fresh` becomes false after 180 seconds. Repeated status records cannot postpone a scheduled temperature check.

### Alternate units

Under **Settings → Devices & services → Entities**, show disabled entities and filter by your detector. Enable only the additional sensors you want.

| Optional sensor | Value |
|---|---|
| Count rate (cpm) | Current count rate in cps × 60. This is a unit conversion of the current sample, without a one-minute averaging window. |
| Dose rate (µrem/h) | Dose rate in µSv/h × 100 |
| Accumulated dose (µrem) | Last observed since-reset dose in µSv × 100 |

Each sensor shares its source's availability, including the requirement for a new dose observation after an outage. They add no Bluetooth traffic. Temperature uses Home Assistant's unit preference. Existing entities, recorded units, alarm thresholds and the detector's display settings stay unchanged.

### Alarms

The three calculated alarm sensors use consistent names across Sensors and Configuration:

| Alarm sensor | Threshold controls | Unit |
|---|---|---|
| Accumulated Dose Alarm | Accumulated Dose Alarm L1 / L2 | µSv |
| Count Rate Alarm | Count Rate Alarm L1 / L2 | cps |
| Dose Rate Alarm | Dose Rate Alarm L1 / L2 | µSv/h |

Each shows `No Alarm`, `L1 Alarm`, or `L2 Alarm`, comparing its measurement with the thresholds **read from the device**. All expose `source: calculated`; they do not reproduce the firmware's latched, silenced, acknowledged, or out-of-scale states. Sound/vibration settings do not suppress these calculated states. Missing measurements or thresholds do not imply `No Alarm`.

**Names and existing automations:** Dose Rate Alarm was previously named Radiation Alarm; the accumulated-dose threshold controls were Dose Alarm L1/L2. Unique IDs, existing entity IDs, state strings and threshold attribute keys are preserved. User-customized display names remain user-controlled. The reset buttons are now Reset Accumulated Dose and Reset Spectrum.

**Grouping:** Home Assistant fixes the device-page sections (Sensors, Configuration, Diagnostic); an integration cannot insert its own Alarms subsection beneath Sensors. Alarm states remain primary sensors, and writable thresholds remain configuration entities. For a dedicated **Alarms** section below **Sensors** on a dashboard, use [the built-in-card example](../examples/alarms-card.yaml). It groups each alarm with its two threshold controls and requires no custom frontend integration. Replace the example IDs with the existing IDs from your device.

**Freshness:** Accumulated Dose and Accumulated Dose Alarm show the last observed since-reset total. Sparse counter updates no longer cause a separate 30-minute timeout: both stay available while accepted live dose/count measurements continue. The total and its alarm are based on the last actual observation, not an integrated estimate or a continuously sampled counter. Source and actual observation age remain visible in attributes and diagnostics.

On the [verified Radiacode 103 firmware 5.0 build](firmware-50.md#accumulated-dose), the detector sends the total periodically. It can take tens of minutes for the first report to arrive. The total and its alarm wait for that report even if dose rate is already live. The separate Dose Counter measures a different total.

If live readings stop for at least the measurement timeout (normally 60 seconds), or you turn off BLE Connection, both dose entities become unavailable. They need fresh live readings and a new dose observation to recover. A brief reconnect within the timeout preserves availability. See [troubleshooting](troubleshooting.md#accumulated-dose-or-its-alarm-becomes-unavailable) for the register status and observation age.

The RC-103/4.15 firmware defaults are **0.40 / 1.20 µSv/h**, **20 / 60 cps**, and **9,999,999.99 / 9,999,999.99 µSv** for dose-rate, count-rate and accumulated-dose thresholds respectively. These are device defaults, not recommended exposure limits. The integration reads the actual settings and does not reset them during installation. The accumulated-dose input range includes those defaults.

### Measurement quality and detector temperature (1XX)

Dose Rate and Count Rate include `uncertainty_percent`, `quality`, `quality_reasons`, and `quality_source: calculated`. The **Dose Rate Quality** and **Count Rate Quality** diagnostic sensors make the same status available to automations. A fresh low-confidence reading remains visible; this feature does not smooth or clamp measurements.

| Quality | Meaning |
|---------|---------|
| `normal` | Uncertainty is within its limit and a recent detector-temperature observation supports normal quality |
| `reduced` | Dose-rate uncertainty exceeds 30%, count-rate uncertainty exceeds 50%, or detector temperature exceeds 45 °C |
| `unknown` | Required information is missing, stale, or inconclusive; the quality entities show HA's unknown state |

The error percentage follows the exact accepted reading. Raw-data fallbacks lack an uncertainty field. Temperature evidence expires after 180 seconds; missing data is never treated as zero error. At exactly 45 °C, quality remains unknown because the manufacturer manual and release notes differ at that boundary. Values below −20 °C also cannot establish normal quality. MCU temperature is not used.

**Detector Temperature Status** shows `normal`, `low` (below −20 °C), or `high` (above 45 °C), with calculated source, limits, and observation age in attributes. It becomes unknown when temperature evidence expires. Its inclusive range boundaries describe the documented temperature alarm limits, while the quality indicator handles the separate 45 °C uncertainty described above.

Firmware is checked again after reconnect with bounded retries. A confirmed change refreshes dependent configuration and cached metadata. Recent raw device-event codes/flags are available in downloadable diagnostics; their acknowledgment semantics are not inferred. These changes target 1XX detectors; ZERO support remains a separate update. See the [stable field assessment](stable-field-review-2026-11-02.md).

### Gamma Spectrum

The **Spectrum** sensor exposes the device's gamma spectrum (default: refreshed every 60 s, configurable in the options). Its state is the total count; the full per-channel histogram and the channel→keV calibration live in attributes:

| Attribute | Description |
|-----------|-------------|
| `channels` | Per-channel counts (1024 bins; excluded from the recorder database) |
| `calibration_a0/a1/a2` | Energy calibration: E(ch) = a0 + a1·ch + a2·ch² keV |
| `duration_s` | Spectrum accumulation time in seconds |
| `truncated` | False for published snapshots; incomplete reads keep the previous complete snapshot |
| `acquired_at` | UTC time the last complete current-spectrum snapshot was received; empty before the first acquisition or after Reset Spectrum |
| `automatic_paused` | True while normal spectrum polling is paused after repeated failures |
| `automatic_recovery_pending` | True when timed recovery attempts are enabled during the pause |

A **Reset Spectrum** button clears the accumulation, and the **`radiacode.get_spectrum` action** returns the spectrum as response data (`accumulated: true` for the device's long-term accumulated spectrum) for use in scripts and automations.

Home Assistant registers **Get spectrum** when Radiacode starts. If no detector is loaded, the action reports a validation error. With more than one loaded detector, supply the Bluetooth `address` to select one. The selected detector needs a live Bluetooth connection to read the spectrum.

Open the Spectrum entity to inspect `acquired_at` and `automatic_paused`. Acquisition time is when Home Assistant received the complete snapshot, not when accumulation started; `duration_s` describes the accumulation period. Failed reads retain the last complete histogram and its acquisition time. At the default spectrum interval, failed reads retry after 1, 5, 10, then 15 minutes, with 60 seconds of healthy live readings on the current connection required before each retry. Slower configured intervals remain a minimum. After three failures the normal cadence is marked paused while these single recovery attempts continue. The first successful current-spectrum read after a failure advances the acquisition time and clears the pause. The integration waits at least five minutes (or your configured interval if longer) and confirms a second complete read before resuming normal polling. Diagnostics show `recovery_confirmation_pending` during that wait. These attributes also appear before a histogram is available. A false pause flag does not override a spectrum interval of 0, which disables automatic reads.

**Plotting the spectrum (recommended panel view)** — install [Plotly Graph Card](https://github.com/dbuezas/lovelace-plotly-graph-card) from **Settings → Marketplace** (HACS), then use a dedicated [Panel view](https://www.home-assistant.io/dashboards/panel/) for a full-width graph. The example sets the graph height to **800 pixels** and reduces the margins to give the spectrum more vertical space.

Replace `sensor.radiacode_spectrum` with your device's actual Spectrum entity ID (shown in Settings → Devices & Services → Entities). Add the example as a **dashboard view**; when editing the full dashboard configuration, add it as an item under `views:` with the appropriate list indentation. The copyable view example is also available in [examples/spectrum-panel.yaml](../examples/spectrum-panel.yaml).

Adjust `layout.height` to suit your screen, for example `600` or `1000`. The height belongs inside the Plotly card's `layout` section. Axis labels use `title.text` for compatibility with current Plotly versions.

Hover over a point for crosshairs at its energy and count. Drag a box to magnify a region, then double-click to reset the axes. The examples set a stable `layout.uirevision` so Plotly can retain zoom during in-place updates. A full card reload can reset it. Existing dashboards need the updated YAML.

For a graph within an existing dashboard view, paste [examples/spectrum-card.yaml](../examples/spectrum-card.yaml) into a **Manual card**. It uses the same height and margins without the outer panel-view settings.

> Keep the `"y"` key quoted when copying or editing the card. If a saved card contains a `true` key in its place, rename it to `"y"`; Plotly needs both `x` and `y` arrays when `raw_plotly_config` is enabled.

Large spectrum reads can fail on weak or busy Bluetooth links. The integration keeps the previous complete histogram and backs off retries, pausing after three consecutive failures. Check acquisition time, pause status, and diagnostics; see [spectrum recovery](troubleshooting.md#spectrum-stays-unchanged-through-a-bluetooth-proxy).

Firmware layout selection and private configuration caching are automatic. Exact known 4.15 builds can use bundled declarations; other builds use bounded configuration discovery. See [firmware declarations](firmware-415-beta-2026-11-01.md) and [firmware architecture](architecture.md#firmware-declarations-and-private-storage) for details.

### Binary Sensors

| Entity | Description |
|--------|-------------|
| BLE Connected | Optional link-only diagnostic for existing dashboards and automations. Its on/off state matches `ble_connected` on [Monitoring status](#monitoring-status). |

Home Assistant preserves the entity ID and enabled setting on upgrade. If nothing depends on **BLE Connected**, you can disable it in the entity settings. For new devices it starts disabled. To enable it, show disabled entities under **Settings → Devices & services → Entities**. The **BLE Connection** switch remains available for releasing the detector to the mobile app.

> Home Assistant checks Dose Rate and Count Rate every 5 seconds by default. Battery, Temperature, and Accumulated Dose can update less often. Home Assistant keeps the last observed values between updates. See [how to check their age](#monitoring-status). The independent Dose Counter updates much less often at background radiation levels and is cached separately. It remains Unknown on firmware without a recognized counter schema.

---

## Device Controls

The integration exposes the following device settings and reset controls.

### Switches

| Entity | Description |
|--------|-------------|
| Sound | Enable/disable click sound on detection events |
| Vibration | Enable/disable vibration on detection events |
| Display | Turn the device display on or off |
| Display Backlight | Enable/disable display backlight |
| BLE Connection | Turn off to release the device so the Radiacode mobile app can connect; turn back on to resume polling |

### Numbers

| Entity | Unit | Range | Description |
|--------|------|-------|-------------|
| Display Brightness | — | 0–9 | Screen brightness level |
| Dose Rate Alarm L1 | µSv/h | 0–10,000 | Level 1 dose rate alarm threshold |
| Dose Rate Alarm L2 | µSv/h | 0–10,000 | Level 2 dose rate alarm threshold |
| Count Rate Alarm L1 | cps | 0–100,000 | Level 1 count rate alarm threshold |
| Count Rate Alarm L2 | cps | 0–100,000 | Level 2 count rate alarm threshold |
| Accumulated Dose Alarm L1 | µSv | 0–10,000,000 | Level 1 accumulated dose alarm threshold |
| Accumulated Dose Alarm L2 | µSv | 0–10,000,000 | Level 2 accumulated dose alarm threshold |

### Selects

| Entity | Options | Description |
|--------|---------|-------------|
| Display Auto-Off | 5 s / 10 s / 15 s / 30 s | Display timeout duration |
| Display Orientation | Auto / Right / Left | Screen rotation mode |

### Buttons

| Entity | Description |
|--------|-------------|
| Reset Accumulated Dose | Clears the resettable accumulated dose; does not reset the independent Dose Counter |
| Reset Spectrum | Clears the current spectrum accumulation |

Firmware 5.0 offers optional PIN protection for accumulated dose resets. If the detector rejects a reset, Home Assistant leaves the last observed total in place. For a protected reset, disconnect Home Assistant using **BLE Connection**, use the Radiacode app, then close the app and turn **BLE Connection** back on. Home Assistant never asks for or stores the PIN.

---

## Configuration

### Automatic discovery

After installing the integration, restart Home Assistant. Turn on the detector and disconnect it from the mobile app. Under **Settings → Devices & services**, select **Configure** on the discovered detector and confirm.

### Manual setup

If the detector doesn’t appear, open **Settings → Devices & services → Add integration** and search for **Radiacode**. Enter the detector’s Bluetooth address, for example `AA:BB:CC:DD:EE:FF`. Dashes, dots, or no separators also work. You can give the detector a name or leave the name blank to use its address.

After either setup method, open the detector’s **Diagnostics** section and look for **Live** under [Monitoring status](#monitoring-status). If you’re still waiting for a signal, [check the Bluetooth connection](troubleshooting.md#sensor-goes-unavailable-periodically).

### Options

Select **Configure** on the Radiacode integration. Saving changes reloads the integration and briefly interrupts monitoring.

| Option | Default | Range | When to change it |
|---|---|---|---|
| Reading interval (seconds) | 5 | 5–300 | Increase the time between dose-rate and count-rate checks to reduce Bluetooth traffic. |
| Spectrum interval (seconds) | 60 | 0–3,600 | Increase the interval to request large transfers less often. Enter `0` to stop automatic requests. You can still use [Get spectrum](#on-demand-spectrum-action) when connected. |
| Confirm Bluetooth writes (experimental) | Off | On / Off | Leave off unless troubleshooting. This asks the detector to confirm each part of a command. Turn it off if your Bluetooth proxy slows down or stops responding. |

Home Assistant checks the detector’s reply in either mode. Confirming Bluetooth writes can’t recover missing parts of an incoming spectrum.

---

## On-demand spectrum action

Use `radiacode.get_spectrum` in a script or automation with a response variable:

```yaml
- action: radiacode.get_spectrum
  data:
    accumulated: false
  response_variable: spectrum
```

If multiple detectors are configured, add `address: "AA:BB:CC:DD:EE:FF"` under `data:` to select one. This action requires a response variable and returns `duration_s`, `channel_count`, `total_counts`, `calibration` (`a0`, `a1`, `a2`), `truncated`, and `channels`.

A current-spectrum read (`accumulated: false`) updates the current snapshot and, when successful, clears an automatic-acquisition pause. An accumulated-spectrum read returns the long-term spectrum without replacing the current snapshot or resuming its automatic acquisition.

For connection failures, stale measurements, or paused spectrum acquisition, see [troubleshooting](troubleshooting.md).

## Updates and removal

Open **Settings → Marketplace** (or **HACS** on older installations), update **Radiacode**, then restart Home Assistant. Stable releases do not require enabling beta versions. Release notes identify the minimum Home Assistant version and any migration steps.

To remove a detector, delete its entry under **Settings → Devices & Services → Radiacode**. This also removes its private configuration cache. To uninstall the integration, remove all its entries, remove its files through **Settings → Marketplace** (HACS) or delete the manually installed `custom_components/radiacode/` directory, and restart Home Assistant.
