# Radiacode for Home Assistant

[![GitHub Release](https://img.shields.io/github/v/release/303Bryan/ha-radiacode)](https://github.com/303Bryan/ha-radiacode/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

See live dose and count rates, track accumulated dose, and plot gamma spectra in Home Assistant. This community integration connects locally to your Radiacode detector over Bluetooth. You can also check battery level and temperature, adjust alarm thresholds, and control the display, sound, and vibration.

## Before you start

- **Home Assistant 2026.9.4 or newer**.
- **Bluetooth** through a local adapter or an [ESPHome Bluetooth proxy](https://esphome.io/components/bluetooth_proxy/) with active connections enabled.
- **A Radiacode 100-series detector.** Built-in profiles cover specific firmware 4.15 builds for the 101, 102, 103, 103G, and 110. The [firmware 5.0 profile](docs/firmware-50.md) was tested on a Radiacode 103 (build `Dec 28 2026 10:59:07`). Other builds may work if the detector supplies a compatible configuration. Radiacode ZERO is currently unsupported.

**Disconnect the Radiacode mobile app before setup.** The detector accepts one Bluetooth connection at a time. You don’t need to pair it with your phone.

<!-- ha-marketplace:exclude-start -->
## Installation

[![Open Radiacode in Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=303Bryan&repository=ha-radiacode&category=integration)

### Marketplace (custom repository)

Use the button above to open Radiacode in Marketplace, or add the repository yourself.

1. Open **Settings → Marketplace** (**HACS** on older installations).
2. Open the three-dot menu and select **Custom repositories**.
3. Add `https://github.com/303Bryan/ha-radiacode` and choose **Integration** as the category.
4. Find **Radiacode** and download it.

### Manual installation

Extract the source archive from the [latest stable release](https://github.com/303Bryan/ha-radiacode/releases/latest). Copy the `radiacode` folder from `custom_components/` into Home Assistant’s `config/custom_components/` directory. You should have `config/custom_components/radiacode/manifest.json`.
<!-- ha-marketplace:exclude-end -->

## Connect your detector

Restart Home Assistant after installing or updating Radiacode. If you’re upgrading, keep your existing detector entry and [check your readings](#checking-your-readings).

For a new setup, turn on the detector and open **Settings → Devices & services**.

- If Home Assistant finds the detector, select **Configure** on its discovery card and confirm.
- If it doesn’t appear, select **Add integration → Radiacode**. [Enter its Bluetooth address](docs/usage.md#manual-setup) and an optional name.

## Checking your readings

Open the detector’s device page and find [**Monitoring status**](docs/usage.md#monitoring-status) under **Diagnostics**. **Live** means Home Assistant is receiving fresh dose-rate and count-rate readings. If you see **Waiting for detector signal**, [check the connection](docs/troubleshooting.md#sensor-goes-unavailable-periodically).

| Reading | What to expect |
| --- | --- |
| **Dose Rate** and **Count Rate** | Home Assistant checks both every 5 seconds by default. You can enable [additional units](docs/usage.md#alternate-units). |
| **Accumulated Dose** | The detector reports the total since its last dose reset. Check `measurement_age_seconds` to see how old the total is. |
| **Dose Counter** | A separate, non-resettable total on supported firmware. It updates on its own schedule. |
| **Spectrum** | Home Assistant requests a spectrum every 60 seconds by default. Check `acquired_at` for the time of the last complete transfer. |

**Waiting for accumulated dose?** Battery and dose reports can take tens of minutes to arrive on the verified firmware 5.0 build. Accumulated Dose and its alarm can remain unavailable while monitoring is live. [Check the reporting status](docs/troubleshooting.md#accumulated-dose-or-its-alarm-becomes-unavailable). Don’t use **Reset Accumulated Dose** to refresh the reading. It clears the detector’s total.

**Spectrum unchanged?** If a transfer is incomplete, Home Assistant keeps the last complete spectrum and waits longer between retries. [Check spectrum recovery](docs/troubleshooting.md#spectrum-stays-unchanged-through-a-bluetooth-proxy).

## Settings and the mobile app

Select **Configure** on the integration to [adjust the reading and spectrum intervals](docs/usage.md#options). Saving changes briefly interrupts monitoring.

- Set **Spectrum interval** to `0` to stop automatic requests. You can still use [Get spectrum](docs/usage.md#on-demand-spectrum-action) while connected.
- Leave **Confirm Bluetooth writes (experimental)** off unless troubleshooting. It can slow down some proxies and won’t recover missing parts of an incoming spectrum.
- To use the mobile app, turn off **BLE Connection** in Home Assistant. Disconnect the app and turn the switch back on to resume monitoring.

## Alarms and dashboards

Home Assistant [calculates alarms](docs/usage.md#alarms) from readings and the detector’s thresholds. Acknowledging an alarm on the detector can leave it active in Home Assistant. If an alarm shows **Unknown** or **Unavailable**, check the reading and thresholds before assuming the alarm has cleared.

The [alarm card](examples/alarms-card.yaml) groups each alarm with its threshold controls using built-in Home Assistant cards. Replace the example entity IDs with your detector’s IDs.

### Gamma spectrum

![Example gamma spectrum showing counts by energy in keV](docs/images/spectrum-dashboard.png)

1. Install [Plotly Graph Card](https://github.com/dbuezas/lovelace-plotly-graph-card) through **Settings → Marketplace**.
2. Add the [spectrum card](examples/spectrum-card.yaml) to an existing view or add the [full dashboard view](examples/spectrum-panel.yaml) under `views:` in your dashboard configuration.
3. Replace `sensor.radiacode_spectrum` with your detector’s Spectrum entity ID.

Hover over the curve to see counts by energy. Drag a box to zoom.

## Help and feedback

- [Sensors, controls, and automations](docs/usage.md)
- [What to check after a detector firmware update](docs/troubleshooting.md#after-a-detector-firmware-update)
- [Bluetooth and troubleshooting](docs/troubleshooting.md)
- [Release notes](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Report a problem](https://github.com/303Bryan/ha-radiacode/issues/new/choose)

## License

[MIT](LICENSE) © Bryan Fleming. The integration includes the [project license](custom_components/radiacode/LICENSE) and [Maxim Andreev’s MIT notice](custom_components/radiacode/radiacode_ble/LICENSE.cdump.txt) for the adapted decoder code.

## External references

<details>
<summary>Sources for firmware support, Bluetooth, dashboards, and development tools</summary>

### Radiacode documentation and applications

- **Manufacturer documentation** — The [100-series overview](https://www.radiacode.com/100-series?lang=en) provides public product names. The [device manual](https://downloads.radiacode.com/EN/RC-10x_Device_Manual.pdf) and [technical specifications](https://radiacode.com/docs/en/100-series/device/tech-specs) describe device operation and measurement behavior.
- **Measurement and display behavior** — [spectrum-channel documentation (PDF)](https://dl.radiacode.com/Radiacode_documentation_en.pdf), [Monitor mode](https://radiacode.com/docs/en/100-series/display-modes/monitor-mode), [Search mode](https://radiacode.com/docs/en/100-series/display-modes/search-mode), and [alarms](https://radiacode.com/docs/en/100-series/alarms/how-alarms-work/) — channel counts, averaging, display timing, and device alarm behavior.
- **Software and firmware evidence** — [official downloads](https://www.radiacode.com/downloads) and [manufacturer changelog](https://radiacode.com/changelog). Windows 1.17.01 and iOS 2.0.1 supplied firmware 5.00. The changelog describes optional PIN protection for dose resets. The RC-103 itself supplied the 5.0 field definitions. Android 1.66.03, Windows 1.16.00/1.16.01 and macOS 1.0.17 provided manuals and firmware 4.15 field definitions. Download pages may now serve different builds. Public tests use generated data in place of the full configurations.
- **Monitoring and display design** — Radiacode’s [iOS version history, 2.0.0](https://apps.apple.com/us/app/radiacode/id6449358533) informed Bluetooth rediscovery, status readings, alternate units and spectrum interaction. The [US Nuclear Regulatory Commission glossary](https://www.nrc.gov/education-regulatory-research/glossary/full-text) defines the sievert-to-rem conversion.

### Protocol libraries and independent research

- **[cdump/radiacode](https://github.com/cdump/radiacode)** by Maxim Andreev — the integration adapts [record types](https://github.com/cdump/radiacode/blob/2b217916f49f5eedddf8f0d9116fcfd3c6b8832e/src/radiacode/types.py), the [DATA_BUF decoder](https://github.com/cdump/radiacode/blob/2b217916f49f5eedddf8f0d9116fcfd3c6b8832e/src/radiacode/decoders/databuf.py) and the [spectrum decoder](https://github.com/cdump/radiacode/blob/2b217916f49f5eedddf8f0d9116fcfd3c6b8832e/src/radiacode/decoders/spectrum.py). The [upstream MIT notice](https://github.com/cdump/radiacode/blob/2b217916f49f5eedddf8f0d9116fcfd3c6b8832e/LICENSE) ships beside the decoder in `LICENSE.cdump.txt`. Other protocol references include [device commands](https://github.com/cdump/radiacode/blob/2b217916f49f5eedddf8f0d9116fcfd3c6b8832e/src/radiacode/radiacode.py), [Bluetooth framing](https://github.com/cdump/radiacode/blob/2b217916f49f5eedddf8f0d9116fcfd3c6b8832e/src/radiacode/transports/bluetooth.py), and [live-data example](https://github.com/cdump/radiacode/blob/2b217916f49f5eedddf8f0d9116fcfd3c6b8832e/src/radiacode/examples/webserver.py). [Issue #45](https://github.com/cdump/radiacode/issues/45) supplied additional alarm-event evidence.
- **[mkgeiger/RadiaCode](https://github.com/mkgeiger/RadiaCode)** — Arduino/ESP32 protocol and register reference, also used for independent transport comparison.
- **[petriska/qtradiacode](https://github.com/petriska/qtradiacode/tree/e71f13e23a01c2ba5ca6ab5167de06d88e2d741b)** and **[ckuethe/radiacode-tools](https://github.com/ckuethe/radiacode-tools)** — references for the retained serialized transport and separate acquisition tasks.
- **[Am6er/BecqMoni decoder](https://github.com/Am6er/BecqMoni/blob/11c4235f060873b910d7e5f36275e933f21939da/BecquerelMonitor/RadiaCodeIn.cs#L1511)** and [releases](https://github.com/Am6er/BecqMoni/releases) — compressed-spectrum encoding, signed deltas, and empty-group handling.
- **[darkmatter2222/Open-RadiaCode-Android decoder](https://github.com/darkmatter2222/Open-RadiaCode-Android/blob/2c8fd97d7f72c71dfab80e3b2b65367e1510e2c7/android_app/app/src/main/java/com/radiacode/ble/RadiacodeBleClient.kt#L433)** — independent spectrum-decoding comparison. This community project is separate from the manufacturer's Android application.
- **darkmatter2222/radiacode-firmware** (source currently unavailable) — `pipeline/rcfmt.py` at `3a208390b146f3a0aa3caa80b6cdcd2840bce20c` was an offline tool for examining vendor 4.15 field declarations. The RC-102/4.14 register readout and `firmware.md` at `6501c6bdfea8b633c6b3e66e7be28be2326a7e8c` informed status-only register handling. [WeebDataHoarder/PhytonUtils](https://github.com/WeebDataHoarder/PhytonUtils) documents the container format credited by that decoder.

### Home Assistant and Bluetooth

- **Integration lifecycle and privacy** — Home Assistant’s [action setup](https://contributors.home-assistant.io/core/quality-scale/action-setup/) and [diagnostics](https://contributors.home-assistant.io/core/quality-scale/diagnostics/) guides inform startup registration, target checks and redaction of diagnostic downloads.
- **Home Assistant integration guidance** — [Bluetooth](https://contributors.home-assistant.io/core/integrations/bluetooth/), [config flows](https://contributors.home-assistant.io/core/integrations/config-flow/), [manifests](https://contributors.home-assistant.io/core/integrations/manifest/), [fetching data](https://contributors.home-assistant.io/core/integrations/fetching-data/), [entity properties](https://contributors.home-assistant.io/core/entities/entity-class/), and [sensor entities](https://contributors.home-assistant.io/core/entities/sensor/) — discovery, setup, coordinated polling, availability, classification, and state semantics.
- **Home Assistant implementation references** — coordinator source for [2026.9.4](https://github.com/home-assistant/core/blob/2026.9.4/homeassistant/helpers/update_coordinator.py) and [2026.10.0](https://github.com/home-assistant/core/blob/2026.10.0/homeassistant/helpers/update_coordinator.py), [2026.10.4 storage](https://github.com/home-assistant/core/blob/2026.10.4/homeassistant/helpers/storage.py), and the [entity](https://github.com/home-assistant/core/blob/2026.10.1/homeassistant/helpers/entity_registry.py), [device](https://github.com/home-assistant/core/blob/2026.10.1/homeassistant/helpers/device_registry.py), and [base registry](https://github.com/home-assistant/core/blob/2026.10.1/homeassistant/helpers/registry.py) implementations — lifecycle, cache, and runtime-test investigations. The [Bluetooth](https://github.com/home-assistant/core/blob/2026.10.0/homeassistant/components/bluetooth/manifest.json) and [ESPHome](https://github.com/home-assistant/core/blob/2026.10.0/homeassistant/components/esphome/manifest.json) manifests record the dependency versions examined. The 2026.11.0 [Bluetooth](https://github.com/home-assistant/core/blob/2026.11.0/homeassistant/components/bluetooth/manifest.json), [USB](https://github.com/home-assistant/core/blob/2026.11.0/homeassistant/components/usb/manifest.json), and [Supervisor](https://github.com/home-assistant/core/blob/2026.11.0/homeassistant/components/hassio/manifest.json) manifests supply the additional runtime-test dependency pins. The 2026.11.0 [config-entry manager](https://github.com/home-assistant/core/blob/2026.11.0/homeassistant/config_entries.py) and [entity registry](https://github.com/home-assistant/core/blob/2026.11.0/homeassistant/helpers/entity_registry.py) define the startup ordering used by the runtime fixtures.
- **BLE transport** — [Bleak client API](https://bleak.readthedocs.io/en/latest/api/client.html#bleak.BleakClient.write_gatt_char), [bleak-retry-connector 4.7.1](https://github.com/Bluetooth-Devices/bleak-retry-connector/blob/v4.7.1/src/bleak_retry_connector/__init__.py), [habluetooth wrappers](https://github.com/Bluetooth-Devices/habluetooth/blob/c5b7eca3a35bfb4afcb55dccded730aa77d5e9d9/src/habluetooth/wrappers.py), and [bleak-esphome scanner](https://github.com/Bluetooth-Devices/bleak-esphome/blob/b2fb6bf4cb2ea4bf52284ce8664d11e3de46fdf4/src/bleak_esphome/backend/scanner.py) — write modes, retry behavior, backend selection, and proxy discovery. [Home Assistant's connection monitor](https://www.home-assistant.io/integrations/bluetooth/#connection-monitor) supports field diagnosis. The [habluetooth 7.1.2 connected-scanner fields](https://github.com/Bluetooth-Devices/habluetooth/blob/v7.1.2/src/habluetooth/wrappers.py) and [bleak-esphome 4.0.0 client](https://github.com/Bluetooth-Devices/bleak-esphome/blob/v4.0.0/src/bleak_esphome/backend/client.py) document how to identify the active adapter or proxy. The integration uses these fields only for diagnostics.

### ESPHome proxy investigations

- **Setup and configuration** — [Bluetooth proxy documentation](https://esphome.io/components/bluetooth_proxy/), [proxy installer](https://esphome.github.io/bluetooth-proxies/), [Native API](https://esphome.io/components/api/), [network configuration](https://esphome.io/components/network/#configuration-variables), and [2026.9.0 changelog](https://esphome.io/changelog/2026.9.0/) — proxy setup, connection limits, and send queues.
- **Notification forwarding** — [2026.7.4 notification handler](https://github.com/esphome/esphome/blob/2026.7.4/esphome/components/bluetooth_proxy/bluetooth_connection.cpp#L477), [API send path](https://github.com/esphome/esphome/blob/2026.7.4/esphome/components/api/api_connection.cpp#L2149), [reviewed relay implementation](https://github.com/esphome/esphome/blob/2d56559f04d43095467c4a37c46ad5a97e471f18/esphome/components/bluetooth_connection/bluetooth_connection_hub.cpp#L360), [2026.9.0 warning implementation](https://github.com/esphome/esphome/blob/2026.9.0/esphome/components/bluetooth_connection/bluetooth_connection_hub.cpp#L360-L385), [2026.10.0 notification forwarding](https://github.com/esphome/esphome/blob/2026.10.0/esphome/components/bluetooth_connection/bluetooth_connection_hub.cpp#L360-L384), and [PR #18605](https://github.com/esphome/esphome/pull/18605) — source evidence used to investigate incomplete transfers and interpret forwarding warnings.

### Dashboards, packaging, and validation

- **Home Assistant Marketplace** — the [catalog guide](https://contributors.home-assistant.io/marketplace/guides/catalog/) covers the installation link and submission process. The [repository structure reference](https://contributors.home-assistant.io/marketplace/reference/repository-structure/) describes how to omit duplicate installation instructions in Marketplace.
- **Spectrum dashboard** — [dbuezas/Plotly Graph Card](https://github.com/dbuezas/lovelace-plotly-graph-card) and [Home Assistant Panel views](https://www.home-assistant.io/dashboards/panel/) — spectrum chart component and full-width dashboard layout.
- **Spectrum navigation** — Plotly’s [axis settings](https://plotly.com/javascript/reference/layout/xaxis/) and [UI revision guide](https://plotly.com/javascript/uirevision/) explain the example’s crosshairs and zoom retention during data updates.
- **HACS** — [custom repositories](https://www.hacs.xyz/docs/faq/custom_repositories/), [publishing and version requirements](https://www.hacs.xyz/docs/publish/start/#versions), [catalog inclusion requirements](https://github.com/hacs/documentation/blob/main/source/docs/publish/include.md), and [submission template](https://github.com/hacs/default/blob/master/.github/PULL_REQUEST_TEMPLATE.md) — installation and publication guidance.
- **Release conventions** — [Python version specification](https://packaging.python.org/en/latest/specifications/version-specifiers/) and [Keep a Changelog](https://keepachangelog.com/en/1.0.0/) — version formatting and changelog conventions.
- **Validation tools** — [pytest](https://docs.pytest.org/en/stable/), [Home Assistant hassfest](https://github.com/home-assistant/actions/tree/master/hassfest), [HACS action](https://github.com/hacs/action), and GitHub Actions [checkout](https://github.com/actions/checkout) / [setup-python](https://github.com/actions/setup-python) — test execution, integration validation, and continuous-integration tooling.
- **Source attribution** — [GitHub permanent links](https://docs.github.com/en/repositories/working-with-files/using-files/getting-permanent-links-to-files), [CITATION files](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-citation-files), [REUSE guidance](https://reuse.software/faq/), and [MIT license terms](https://choosealicense.com/licenses/mit/) — citation, provenance, and notice-preservation guidance for contributors.

</details>
