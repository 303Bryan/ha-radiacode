# Changelog

All notable changes to this project will be documented here.

Format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).
New releases use [calendar versioning](docs/release-versioning.md) (`YYYY.MM.N`), with PEP 440 prerelease suffixes. Historical entries retain their original version identifiers and tag links.

---

## [Unreleased]

### Changed
- Require ongoing review of README references for relevance to the current build, with source-verification and attribution guidance in agent/contributor instructions and the PR checklist; remove obsolete comparison-only references.
- Add an external-reference bibliography to the README covering manufacturer resources, protocol research, Bluetooth/proxy references, dashboards, and release tooling.
- Reorganize installation, compatibility, usage, troubleshooting, architecture, and contributor documentation; retain dated field evidence and archive the superseded initial specification.
- Add repository instructions, issue/PR templates, and automated local-documentation link checks.
- Classify the integration under Sensors in its manifest.
- Require successful validation of the exact main commit and a matching changelog section before release publication; add release-gate regression tests and update GitHub Actions.

---

## [2027.01.1] — 2027-01-01

Radiacode 2027.01.1 adds support for **firmware 5.0**. Profiles for earlier firmware versions remain unchanged. Compatibility verified on a **Radiacode 103**. Firmware 5.0 is expected to work on other Radiacode 100-series models. If you encounter a problem, please [report it on GitHub](https://github.com/303Bryan/ha-radiacode/issues/new/choose) and include your detector model and firmware version.

### How to update

Requires **Home Assistant 2026.9.4 or newer**. Update **Radiacode** in **Settings → Marketplace** (HACS on older installations), then restart Home Assistant. Keep your existing detector entry. Your custom name, entity IDs, and saved options carry over.

### What changed since 2026.12.2

- **Accumulated Dose** uses periodic reports on the verified 5.0 build. Home Assistant skips a direct request that this build rejects. Other builds keep their existing checks.
- **After a detector firmware change**, Home Assistant waits for fresh Accumulated Dose and Dose Counter readings before displaying them. The integration leaves both totals on the detector intact.
- **Device info** now shows the public model name, such as **Radiacode 103**, with **by Radiacode** underneath.
- **Setup and settings** explain discovery, manual entry, and each option. **Monitoring status** has clearer labels. The values used by automations stay the same.
- **Diagnostics** include summaries of up to three recent configuration transfers to help identify incomplete downloads.
- **Installation packages** include the project’s MIT license and Maxim Andreev’s MIT notice for the adapted decoder.

### After restarting

Check that **Monitoring status** returns to **Live** and that Dose Rate and Count Rate are updating. Battery and Accumulated Dose can take tens of minutes to appear. If automatic spectrum updates are enabled, check that `acquired_at` advances on the Spectrum sensor. Home Assistant keeps the last complete spectrum while retrying an interrupted transfer.

Don’t reset accumulated dose to refresh the reading. For a PIN-protected reset, turn off **BLE Connection**, use the Radiacode app, then disconnect the app and turn **BLE Connection** back on. Home Assistant never asks for or stores your PIN.

---

## [2027.01.1b2] — 2026-12-31

This beta requires Home Assistant 2026.9.4 or newer. Update Radiacode with prereleases enabled in **Settings → Marketplace**, then restart Home Assistant. Keep your existing detector configuration.

### What changed

- Device info now shows the public model name, such as **Radiacode 103**, above **by Radiacode**. Custom names, entity IDs and saved settings stay the same.
- On the RC-103 running firmware 5.0 built December 28, 2026 at 10:59:07, Home Assistant skips a direct Accumulated Dose request that the detector rejects. The detector continues to report the total periodically. Other builds keep their existing register checks.

### What to test

Check that Monitoring status returns to **Live**, the device model is correct and the spectrum acquisition time advances. Allow time for the first Accumulated Dose report. On the verified build, `register_read_status` should show `unsupported` with zero failures. This describes only the direct request. Once the detector reports its total, `measurement_source` should show `rare_data`. Leave the accumulated dose intact during testing.

---

## [2027.01.1b1] — 2026-12-31

This beta requires Home Assistant 2026.9.4 or newer. After updating in **Settings → Marketplace**, restart Home Assistant and keep your existing Radiacode entry.

### Firmware upgrades

- Recognize the RC-103 running firmware 5.0 built December 28, 2026 at 10:59:07. The integration uses the verified layout immediately after identifying the detector. This avoids a large Bluetooth configuration download on that build.
- Decode the shorter live flags and wider measurement session ID. Other builds can supply their own supported declarations. The five existing 4.15 profiles are unchanged.
- Clear the old Dose Counter and Accumulated Dose when the detector reports a new firmware version or build. Each reading returns when the detector reports a new value.
- If a detector on firmware 5.0 rejects an accumulated dose reset, Home Assistant now explains how to handle PIN protection. The integration never requests or stores a PIN.
- Keep the last three configuration transfer summaries in diagnostics so a missing Bluetooth packet can be distinguished from an unsupported record layout.
- Include Bryan Fleming’s MIT license in Marketplace and manual installations alongside Maxim Andreev’s existing notice for the decoder.

### What to test

Check that Monitoring status returns to Live, the dose and count rates update together, and the spectrum acquisition time advances. Give the detector time to send its slower battery and dose records. Check the two dose sensors separately. Leave the accumulated dose intact during routine testing.

---

## [2026.12.3b1] — 2026-12-30

This beta requires Home Assistant 2026.9.4 or newer. Install it from your Radiacode repository in **Settings → Marketplace** with beta releases enabled, then restart Home Assistant. Keep your existing detector configuration.

### What changed

- Setup explains Bluetooth discovery, manual entry, and when to disconnect the mobile app. Each option now includes guidance on the settings screen. Confirm Bluetooth writes remains off by default.
- Monitoring status now shows **Detector connection off** and **Waiting for detector signal**. The values used by automations stay the same.
- Home Assistant shows **Radiacode** as the detector manufacturer. Device IDs, entity IDs, saved options, and measurement behavior are unchanged.
- The README explains how to confirm live readings, interpret calculated alarms, and add the dashboard examples.
- The integration now includes Maxim Andreev’s full MIT notice for code adapted from cdump/radiacode. Public firmware tests use synthetic inputs, with separate optional comparisons against five original configurations.

### What to test

Check that your existing detector appears once, **Monitoring status** returns to **Live**, and your dashboard receives fresh readings. Open **Configure** to check the help text and saved values. If automatic spectrum requests are enabled, check that the spectrum acquisition time advances.

---

## [2026.12.2] — 2026-12-16

- **Diagnostic privacy.** Downloaded diagnostics now hide error messages that can include Bluetooth addresses and proxy names. Failed operations, timing and transfer statistics remain available. Review older downloads and raw logs before sharing them.
- **Get spectrum.** Home Assistant now recognizes the action when the integration starts, even before a detector loads. The action selects only loaded detectors. If several are loaded, pass the Bluetooth address as before.

Requires Home Assistant 2026.9.4 or newer. Update Radiacode in **Settings → Marketplace** (HACS on older installations), then restart Home Assistant. No migration is required. Measurement behavior, entity IDs and Bluetooth timing are unchanged.

---

## [2026.12.1] — 2026-12-16

**Requires Home Assistant 2026.9.4 or newer.** Update Radiacode in **Settings → Marketplace** (HACS on older installations), then restart Home Assistant. Existing devices, entity IDs and automations need no migration. Beta 2 users get the same runtime code.

- **Monitoring status** brings the Bluetooth link and measurement freshness together. See when readings are live, cached or stale, which adapter or proxy is active when known, and when the last sample arrived. The link can stay connected while readings are cached.
- **Bluetooth recovery.** Home Assistant can retry earlier when a missing detector advertises again. Repeated failures update the connection details even when the status stays the same.
- **BLE Connected** keeps its existing ID and enabled setting on upgrade. New devices leave this optional sensor disabled. Use the **BLE Connection** switch to release the detector to the mobile app.
- **Battery and temperature** show the age of each observation. Replayed status packets no longer replace newer battery readings or delay temperature checks.
- **Optional units.** Enable Count rate (cpm), Dose rate (µrem/h) or Accumulated dose (µrem) in entity settings. The original readings, history and thresholds stay unchanged.
- **Spectrum dashboards.** Copy the updated [panel](https://github.com/303Bryan/ha-radiacode/blob/v2026.12.1/examples/spectrum-panel.yaml) or [card](https://github.com/303Bryan/ha-radiacode/blob/v2026.12.1/examples/spectrum-card.yaml) YAML to add crosshairs and retain zoom during in-place Plotly updates.

**Known limitations.** Incomplete Bluetooth transfers can still delay spectrum updates. Home Assistant retains the last complete spectrum while retrying. If the detector rejects direct accumulated-dose reads, the total updates from periodic detector reports while live readings continue.

---

## [2026.12.1b2] — 2026-12-15

- **Monitoring status** now shows the Bluetooth link, active adapter or proxy when known, connection count, last accepted measurement, measurement availability, poll duration and any current polling error together. The `ble_connected` attribute can be true while readings are cached or expired.
- **BLE Connected** keeps its existing entity ID and enabled setting on upgrade. New devices leave this optional binary sensor disabled. If no dashboard or automation uses it, you can disable it after upgrading. The **BLE Connection** switch still releases the detector to the mobile app.
- **Reconnect diagnostics** update after repeated failed polls, even when the status stays the same. A disconnected link clears the live adapter or proxy details.

**Beta testing.** Requires Home Assistant 2026.9.4 or newer. This update keeps Beta 1's measurement timing, units, firmware support and spectrum behavior. Physical testing of Beta 2 is pending.

---

## [2026.12.1b1] — 2026-12-11

- **Bluetooth rediscovery.** Home Assistant can retry early when a missing detector advertises again. Normal polling continues as a fallback. Turning off BLE Connection still releases the detector for the mobile app.
- **Monitoring status.** See when HA is waiting for a connection or first measurement, reconnecting, using cached readings, live, stale or disabled. The diagnostic sensor includes the last accepted sample time.
- **Battery and temperature.** Replayed status packets can no longer replace newer battery readings or postpone temperature checks. Both sensors show the age of their own observations.
- **Optional units.** Enable Count rate (cpm), Dose rate (µrem/h) or Accumulated dose (µrem) in the entity settings. These are local conversions. The original sensors, history, thresholds and device settings stay unchanged.
- **Spectrum dashboards.** The updated [panel](https://github.com/303Bryan/ha-radiacode/blob/v2026.12.1b1/examples/spectrum-panel.yaml) and [card](https://github.com/303Bryan/ha-radiacode/blob/v2026.12.1b1/examples/spectrum-card.yaml) add crosshairs and retain zoom during in-place Plotly updates. Copy the YAML to update an existing dashboard.

**Beta testing.** Requires Home Assistant 2026.9.4 or newer. Physical detector and proxy testing is pending. Incomplete spectrum transfers remain possible. Firmware support and spectrum retry timing are unchanged.

---

## [2026.11.2] — 2026-11-07

- **Accumulated dose and alarms.** Accumulated Dose and its alarm keep the last total reported by the detector while live dose-rate and count-rate readings continue. After a live-reading outage, both wait for a new dose observation.
- **Consistent alarm names.** Accumulated Dose Alarm, Count Rate Alarm, and Dose Rate Alarm now use the same names across sensors and threshold controls. Existing automations can keep using the same entity IDs. The accumulated-dose threshold range now accommodates the detector’s factory default.
- **Bluetooth reconnects.** The integration verifies firmware before the first live read on each connection. Diagnostics identify the active proxy when Home Assistant provides it, and reconnect messages distinguish waiting for a Bluetooth advertisement from a connection timeout.
- **Automatic spectrum recovery.** When automatic collection is enabled, the integration retries incomplete transfers and publishes the first complete spectrum immediately. It waits at least five minutes, or your configured interval if longer, for a second complete read before resuming normal polling.

**Known issue with Bluetooth proxies.** A spectrum transfer can arrive incomplete even while dose-rate and count-rate readings continue. The likely cause is a limitation somewhere along the Bluetooth proxy connection, though testing has not pinpointed where data is lost. Keeping the detector closer to the active proxy may help. Home Assistant keeps the last complete spectrum and its acquisition time visible while it retries.

---

## [2026.11.2b5] — 2026-11-07

- Publish the first recovered current spectrum immediately. Wait at least five minutes, or the configured interval if longer, before confirming recovery. Two complete reads separated by this interval restore normal polling. An incomplete confirmation keeps the last complete histogram and starts retries at the longer interval.
- Verify firmware on each connection after the stale-buffer drain and before the first live measurement read. Failed verification retains the existing 60-second cooldown across reconnects.
- Distinguish waiting for a connectable advertisement from a BLE connection establishment timeout. Timeout messages include elapsed time and the configured limit.
- For overnight testing, compare gaps between fresh paired readings, reconnects, and time between complete spectra. Diagnostics expose `recovery_confirmation_pending` and the retry countdown. Physical testing of this beta is pending.

---

## [2026.11.2b4] — 2026-11-06

Beta for faster spectrum recovery and confirmed Bluetooth route visibility after the overnight beta-3 run.

### Changed
- At the default spectrum interval, retry failed automatic reads after 1, 5, 10, then 15 minutes, capped at 15 minutes instead of an hour. Respect slower configured intervals. Require a minute of healthy live measurements on the current connection before every retry, including the first.
- Preserve strict complete-frame validation, failed-stream retirement, primary polling priority, prior snapshot age, retry deadlines across reconnects/toggles, and disabled automatic collection.

### Diagnostics
- Show the confirmed connected proxy source/name on BLE Connected when the backend exposes it. Clear live route attributes on disconnect and keep requested/advertisement sources separate. Home Assistant still chooses the route.
- Record the selected backend, route evidence, and session-local route ID. Retain the last 20 spectrum transfer summaries separately from primary polls, with the route at command start and last notification size. Downloadable diagnostics redact proxy identities.

### Testing and limits
- Add missing-middle-packet, route-selection, unknown-backend, disconnect, bounded-history, retry-cadence, stable-stream gating, and actual HA entity/redaction regressions.
- The prior run completed 10 of 35 spectrum reads; 16 of 25 incomplete reads contained short notifications while missing whole 20-byte chunks. This supports investigating notification loss, not merely increasing deadlines. The loss location remains unconfirmed; this beta changes recovery and observability, not detector firmware or proxy settings. See [evidence and the acceptance plan](docs/spectrum-route-beta4-2026-11-06.md).

---

## [2026.11.2b3] — 2026-11-06

Beta for sparse accumulated-dose availability and automatic spectrum recovery after the longer beta-2 field run.

### Fixed
- Keep Accumulated Dose and Accumulated Dose Alarm available across sparse counter updates while live dose/count measurements remain continuous. Remove the separate 30-minute expiry; preserve the last actual total, source, and observation age. After a real live-stream outage or a user BLE disconnect, require new dose evidence before recovering these entities.
- Replace the indefinite spectrum pause with timed single recovery attempts: after three failures wait at least 30 minutes, increasing to at most one hour after further failures. Wait for 60 seconds of healthy live measurements on the current connection before probing. A complete current spectrum restores the configured cadence automatically.
- Preserve spectrum retry deadlines across reconnects and BLE toggles, count cancelled automatic transfers against the retry budget, and keep interval 0 disabled. Failed reads retain the last complete histogram and acquisition time.

### Diagnostics
- Expose dose availability basis and whether a new observation is required; retain actual observation age. The legacy `fresh` attribute follows the continuity policy and `freshness_limit_seconds` is empty.
- Expose `automatic_recovery_pending` on Spectrum and keep the diagnostic retry countdown visible during recovery pauses.

### Testing and limits
- Add synthetic multi-hour dose and spectrum regressions, delayed expiry, outage/recovery, in-flight read, reconnect, cancellation, and disabled-polling coverage. Test actual HA entity publication and add Home Assistant 2026.11.0 to the existing runtime matrix.
- This beta still requires physical testing with automatic spectrum enabled. Initial dose availability can wait tens of minutes for a real record on firmware that rejects register reads. The alarm uses the last observed total; BLE/proxy packet loss is not claimed fixed. See [field evidence and the acceptance plan](docs/dose-spectrum-beta3-2026-11-06.md).

---

## [2026.11.2b2] — 2026-11-02

Beta follow-up for the failed accumulated-dose fallback and delayed measurement recovery observed while testing 2b1.

### Fixed
- Revalidate firmware promptly on each new connection after a successful identity check. Retain the one-minute cooldown across reconnects only when identity actually fails.
- Defer automatic spectrum acquisition until a fresh paired measurement has been accepted on the current connection, preventing optional bulk work from interrupting initial recovery.
- Decode a status-only register rejection as an error, never a zero dose; require the exact successful reply length and record payload failures in transport diagnostics.

### Changed
- Retain the last observed Accumulated Dose and calculated alarm for at most 30 minutes, covering the approximately 28-minute dose-record gaps in the supplied capture. Both now also require fresh live dose/count measurements. Their observation timestamp and age remain unchanged between actual dose records, successful reads, or resets. This is a bounded cached total, not a continuously updated dose estimate.
- Pause the fallback dose-register read after three consecutive failures, including across reconnects. Reload or a confirmed firmware/build change retries it. Regular RareData observations continue while the register read is paused.
- Preserve alarm names, entity identities, existing device thresholds, live-rate freshness, and spectrum/configuration retry limits.

### Testing and limits
- Regressions cover sparse 28-minute dose updates, independent 30-minute expiry, status-only/malformed replies, paused reads, live-stream expiry, rapid reconnects, and retained identity-failure backoff. Home Assistant runtime tests verify entity availability with these rules.
- The RC-103/4.15 capture establishes failed register reads, not a supported replacement query. Initial dose availability still requires an actual dose observation. Physical beta-2 validation remains pending; this beta does not claim to eliminate BLE/proxy transfer failures. See [the evidence and acceptance plan](docs/alarm-recovery-beta2-2026-11-02.md).

---

## [2026.11.2b1] — 2026-11-02

Beta for consistent alarm naming and accumulated-dose availability with sparse device status records.

### Fixed
- Read the resettable accumulated-dose register individually when RareData has not refreshed it within 60 seconds. Successful unchanged readings renew only the dose observation; rejected, malformed or failed reads do not. Keep primary radiation polling ahead of this small maintenance read and retain its cooldown across reconnects.
- Give Accumulated Dose and its alarm the same independent 180-second expiry. A successful device reset establishes a bounded zero observation; an older in-flight register read cannot undo it. Non-resettable Dose Counter data and live dose/count-rate freshness remain separate.
- Expand accumulated-dose threshold inputs to 10,000,000 µSv so the RC-103/4.15 firmware default of 9,999,999.99 µSv fits. Existing thresholds are read from the device, never reset on upgrade.

### Improved
- Use Accumulated Dose Alarm, Count Rate Alarm and Dose Rate Alarm consistently across sensor names, threshold controls and documentation. Rename reset actions to Reset Accumulated Dose / Reset Spectrum and align count-threshold units with the cps sensor. Preserve unique IDs, existing entity IDs, alarm state strings and threshold attribute keys.
- Expose accumulated-dose observation source, age and expiry in entity attributes and downloadable diagnostics.
- Include a dashboard card with Sensors followed by Alarms, grouping the three alarm states and their L1/L2 thresholds. Home Assistant's standard device page does not permit a custom Alarms subsection; its Sensors/Configuration classification remains correct.

### Testing and limits
- Regression coverage includes a simulated 30-minute live stream without RareData, unchanged/zero dose reads, rejected and incomplete register replies, expiry/recovery, a reset during an in-flight read, unit conversions and existing entity identities. The pinned Home Assistant runtime matrix exercises actual entity publication and default threshold controls.
- Physical AIR-1 testing is still required. The supplied history contains short BLE disconnects as well as the separate three-minute dose-alarm expiry pattern; this beta does not claim to eliminate proxy disconnects or implement firmware alarm acknowledgment/out-of-scale states. See [the field review and test plan](docs/alarm-availability-beta-2026-11-02.md).

---

## [2026.11.1] — 2026-11-02

Stable release of the tested 1XX firmware 4.15 decoding, measurement-quality and bounded-maintenance improvements. Relative to the overnight-tested beta, production changes are limited to diagnostic labels and release metadata.

### Added and improved since 2026.10.3
- Decode validated device declarations for channel order, widths, units and scaling, including 4.15's two-byte real-time flags, rem-based dose units and longer measurement-session records. Preserve following battery, temperature, accumulated-dose and counter records; session-only traffic cannot extend live-reading freshness.
- Select bundled record layouts for exact known RC-101, RC-102, RC-103, RC-103G and RC-110 application builds using existing identity replies, avoiding a large configuration download. Unknown builds retain bounded discovery; complete device declarations remain authoritative. Reconnects and application-build changes revalidate or invalidate metadata as appropriate.
- Add dose/count uncertainty and calculated quality, count-rate and accumulated-dose alarm levels, temperature status and opaque device-event diagnostics. These calculated conditions do not claim to reproduce firmware alarm acknowledgment or latching.
- Bound configuration downloads to three automatic attempts and separate the diagnostic register-directory download from firmware checks. Persist validated complete device configuration in private Home Assistant storage with device, firmware/build, parser and integrity checks.

### Final corrections
- Retain allowlisted configuration-source and bundled-profile labels in downloadable diagnostics while continuing to redact device and Bluetooth-proxy identities. Arbitrary source/name values remain redacted.
- Show the declared native dose unit in debug logs (`rem/h` for the supported new firmware, `R/h` for the legacy convention). Numerical readings and conversion factors are unchanged.

### Field acceptance and limits
- The RC-103/4.15 overnight run recorded 8,420 successful ordinary measurement reads, 8,416 fresh readings and a maximum 15.05-second fresh-reading gap over 11 hours 42 minutes. There were no freshness expirations or recurring byte-22 alignment failures, and no configuration downloads.
- Spectrum acquisition succeeded on 630 of 634 attempts. Each incomplete response was rejected, the connection recovered, and the next scheduled spectrum attempt succeeded. Complete-frame validation, timing, write mode and freshness behavior are unchanged from the tested beta.
- Regression coverage includes privacy-preserving diagnostic labels and setup/unload/reload profile activation in the pinned Home Assistant runtime matrix. The physical capture begins after startup; reload coverage is automated with controlled identity replies, not a separate new physical soak.
- Requires Home Assistant 2026.9.4 or newer. Other device/proxy combinations can still lose notifications; spectrum age and retry state remain visible. ZERO is not included. See the [stable field assessment](docs/stable-field-review-2026-11-02.md).

---

## [2026.11.1b1] — 2026-11-01

Decode the vendor's 1XX firmware 4.15 layouts and avoid the large configuration download when the detector reports an exact known application build. Continues the October beta series under the November calendar release line.

### Fixed
- Accept declared `rem/h`, `rem` and `urem` dose units alongside the supported legacy declarations. Preserve existing numerical conversion factors and expose the declared units in layout diagnostics.
- Decode the declared 16-bit real-time flags, preserving following battery, temperature, accumulated-dose and counter records. The configuration-driven 8-bit legacy layout remains supported.
- Consume group-5 measurement-session records using their validated 19-byte payload instead of the legacy 16-byte skip. Session-only traffic cannot renew live radiation freshness. Unknown or malformed declared layouts stop decoding.

### Added
- Bundled record declarations for the exact RC-101, RC-102, RC-103, RC-103G and RC-110 4.15 vendor builds. Selection requires the serial model, firmware version and complete application build timestamp from the existing `GET_VERSION` reply. It adds no BLE command and avoids automatic configuration downloads for a matching build. Unknown builds retain bounded discovery.
- Diagnostics identify `source: firmware_profile`, the application build and the bundled layout's provenance hashes. These hashes describe the source files; they are not a live flash checksum or cryptographic attestation. A complete device configuration remains authoritative, and bundled declarations are never saved as downloaded device configuration.
- Reconfirm profiles after reconnect and invalidate metadata on application-build changes even when the numeric firmware version is unchanged. Private configuration storage now also matches the build timestamp; older cache envelopes are discarded and rediscovered or replaced by a matching profile.

### Validation and limits
- Regression fixtures include configuration extracted from all five CRC-verified 4.15 vendor containers and a captured 1,009-byte 4.14 measurement buffer. Tests cover following-record alignment, both flag widths, unit validation, group-5 truncation, exact build/model selection, corrupt bundles, reconnects, cache precedence and same-version build changes. Generated 4.15 record streams are explicitly synthetic.
- Complete-frame rejection, write mode, command deadlines, primary-poll priority, freshness limits and optional-transfer retry budgets remain in place. The earlier proxy/discovery failures are not claimed fixed. ZERO remains outside this release.
- Physical 4.15/proxy acceptance remains pending. See [firmware evidence and beta test steps](docs/firmware-415-beta-2026-11-01.md).

---

## [2026.10.4b4] — 2026-10-31

Use validated 1XX device declarations and retain verified configuration across reloads, while preserving the bounded transport and freshness behavior from earlier builds.

### Changed
- Decode supported realtime, raw, dose-rate database and rare records in their declared channel order. Validate IDs, wire and representation types, units and known scaling before use. Explicit declarations can select one-byte or two-byte realtime flags; firmware version alone cannot select a layout. Unsupported declared groups stop decoding, and absent declarations retain the legacy fallback.
- Persist complete supported configurations in private, atomic Home Assistant storage. Reuse requires matching address, serial number, confirmed firmware, parser version and SHA-256. Reject corrupt or mismatched caches, invalidate after confirmed firmware changes, and remove storage when the integration is deleted. Cache reads/writes run in maintenance, and storage errors do not retire the Bluetooth connection.
- Add sanitized configuration source, scalar-group validation results, representation types and storage status to diagnostics. Raw configuration and cache identity are not included.

### Validation and limits
- Regression coverage includes legacy equivalence, both explicitly declared flag widths, channel reordering, record-tail decoding, every truncated-buffer boundary, unsupported declarations, identity/version/hash rejection, reloads and storage failures. Real HA storage round trips and firmware invalidation are exercised in the pinned runtime matrix.
- The newest capture contains 227 complete measurement-buffer responses and 18 failed measurement-buffer transfers. There are 207 accepted fresh readings, with a largest observed gap of 37.674 seconds. Configuration and spectrum limits pause as intended; two measurement-buffer failures occur after both pauses. This does not establish a healthy physical link.
- No complete firmware 4.15 configuration has yet been captured from the affected detector. The new layouts are covered by explicitly labeled synthetic fixtures, not represented as hardware-verified. One successful configuration read is still needed to activate/cache the actual layout. Preserve strict frame validation, command deadlines, write-mode defaults and three-attempt limits. ZERO remains out of scope.
- See [build comparison and field acceptance steps](docs/beta4-stability-review-2026-10-31.md). This is a testing beta; stable promotion requires fresh evidence from this exact candidate.

---

## [2026.10.4b3] — 2026-10-30

Bound automatic configuration discovery after the longer stationary 1XX field test.

### Fixed
- **Five-minute configuration reconnect loop** — pause automatic configuration downloads after three unsuccessful attempts, retaining the five-minute delay between attempts. The budget survives reconnects and the BLE Connection switch, including cancelled transfers. Reloading the integration, changing detectors or detecting a confirmed firmware change permits new attempts. A successful explicit configuration read clears the pause and caches only the complete reply.
- Expose `automatic_attempts`, `automatic_attempt_limit` and `automatic_paused` in `transport.configuration` diagnostics. A paused download has no scheduled retry; one warning explains how to retry it. Primary radiation polling and other maintenance continue.

### Evidence and limits
- In the later 28-minute segment of the supplied log, all 344 measurement-buffer commands succeeded and 336 fresh dose/count pairs were accepted. Five configuration downloads failed and each retired its connection at roughly five-minute intervals. The largest accepted-reading gap in that segment was 15 seconds. See [field findings and beta 3 test steps](docs/beta3-connection-review-2026-10-30.md).
- Regressions cover incomplete framed replies, repeated reconnects, cancellation, successful recovery and firmware/address/reload reset behavior. Hardware acceptance of this beta remains pending.
- This change prevents indefinite automatic retries; it does not repair missing Bluetooth notifications or the firmware 4.15 record-boundary mismatch. No speculative decoder change, transfer-timeout increase or ZERO support is included.

---

## [2026.10.4b2] — 2026-10-30

Connection recovery follow-up for 1XX devices after the first firmware 4.15 field capture.

### Fixed
- **Register-directory reconnect loop** — separate the large diagnostic SFR download from the small firmware check. Attempt it once per integration load/confirmed firmware version, including when it fails or is cancelled. Reconnecting no longer retries that failed download every minute; firmware checks still run after reconnect.
- **Configuration blocking connection setup** — defer configuration discovery to optional maintenance after primary publication. An incomplete configuration response still retires its connection and backs off, but cannot fail connection initialization or trigger its immediate retry path.

### Diagnostics and validation
- Include a bounded record-layout summary from the actual device configuration: known group/channel names, numeric IDs/types/scales, and recognized units. Device identity and unrelated configuration text are excluded.
- Add reconnect-loop/cancellation regressions and HA 2026.10.4 to the runtime matrix.
- The supplied field log also shows incomplete spectrum transfers and a firmware 4.15 record-boundary mismatch. These remain unresolved; no speculative record-width or dose-counter-unit change is included. Live radiation readings continued during the later capture, while battery/accumulated-dose/counter data were missing. See [field findings and b2 testing](docs/beta2-connection-review-2026-10-30.md).

---

## [2026.10.4b1] — 2026-10-30

Beta for testing the 1XX measurement-quality and alarm improvements prompted by Windows 1.16.01 / firmware 4.15. ZERO support is not included.

### Added
- **Measurement uncertainty and quality** — Dose Rate and Count Rate expose `uncertainty_percent`, calculated `quality`, reasons, and opaque measurement flags. New Dose Rate Quality and Count Rate Quality diagnostic sensors show `normal`, `reduced`, or unknown. Error metadata stays attached to the accepted measurement; reduced accuracy does not suppress the reading or renew its freshness.
- **Calculated alarm/status entities** — Count Rate Alarm and Accumulated Dose Alarm compare readings against the device's configured thresholds. Detector Temperature Status reports `normal`, `low`, or `high`; it becomes unknown after 180 seconds without an actual observation. Accumulated Dose Alarm becomes unavailable after its own 180-second observation window. These are calculated conditions, not firmware acknowledgment or latched alarm states.
- **Device event diagnostics** — retain up to ten recent decoded events with opaque codes/flags and native-unit channel values. Event-only traffic cannot renew radiation freshness.

### Fixed
- **Additional alarm-event payloads** — use a validated device configuration to decode optional and combined event channels, including temperature, so later live readings in the same buffer remain readable. Reject malformed/unknown schemas, undeclared mask bits, and truncated events. Existing limited legacy layouts remain available before configuration is known.
- **Temperature below −20 °C** — decode the documented signed temperature field instead of wrapping a negative raw value into a large positive temperature.
- **Firmware changes after reconnect** — recheck firmware with bounded optional maintenance; a previous connection's record schema waits for confirmation. On a detected change, invalidate configuration, spectrum metadata/snapshot, register directory, settings, and temperature freshness, then refresh them. Reconnect failures retain existing backoff and primary-poll priority.

### Validation and limits
- Protocol, transport, coordinator, entity and HA runtime regressions cover the new behavior. New alarm fixtures are synthetic representations of the inspected manufacturer schema, not captured firmware 4.15 alarms.
- Quality uses the documented 30% dose-rate / 50% count-rate uncertainty limits and detector temperature. Missing/stale evidence produces unknown quality; exactly 45 °C remains unknown because the manufacturer documents disagree at that boundary. MCU temperature is not used.
- Dose/count values, numerical unit conversions, BLE chunking, write mode, and transfer deadlines are unchanged. No fix for proxy notification loss is claimed. No firmware flashing or ZERO support is added.
- Physical 1XX / firmware 4.15 and Bluetooth-proxy testing is pending. See [beta test guide](docs/1xx-quality-beta-2026-10-30.md) for the checks and diagnostics to collect.

---

## [2026.10.3] — 2026-10-11

Promotes the tested RC5 implementation to stable. This release includes the cumulative connectivity, measurement-selection, dose-counter and spectrum-status improvements from RC1–RC5; runtime behavior is unchanged from RC5.

### Fixed
- **Responsive live radiation updates** — prefer valid live measurement pairs and track freshness independently for each record stream. A raw/database fallback cannot block the next live reading; repeated records cannot renew the freshness lease.
- **Bounded Bluetooth recovery** — limit connection establishment and cleanup, handle fragmented response headers, enforce negotiated frame limits, and discard incomplete replies. A 60-second minimum measurement lease supports brief recoveries without hiding prolonged loss of fresh readings.
- **Optional transfer isolation** — publish primary readings before background work, back off configuration acquisition, retain the last complete spectrum, and pause automatic spectrum reads after three consecutive failures. Connected controls use link availability independently of radiation freshness.
- **Modern dose-counter decoding** — use the confirmed configuration-dependent record layout so counter records do not consume subsequent measurements; preserve recognized legacy layouts.

### Added
- **Dose Counter sensor** — expose the separate non-resettable device counter in µSv. Accumulated Dose and its reset action retain their existing meaning.
- **Spectrum acquisition status** — expose `acquired_at` and `automatic_paused` on the Spectrum entity and in diagnostics. Failed reads retain the last complete snapshot and acquisition time; successful current-spectrum reads resume acquisition, and a successful reset clears the snapshot and metadata.
- **Experimental confirmed Bluetooth writes** — optional command acknowledgments remain disabled by default. Existing saved choices are preserved; changing the option reloads the integration.
- **Calendar release naming** — use `YYYY.MM.N` for new manifests, tags and release titles. Older releases retain their original tags and downloads; historical display names follow the documented calendar mapping.
- **Diagnostics and regression coverage** — include record selection, sample progression, transport boundaries, dose-counter semantics, options, spectrum metadata and Home Assistant runtime checks.

### Compatibility and known limits
- Requires Home Assistant 2026.9.4 or newer; runtime coverage includes 2026.9.4, 2026.10.0 and 2026.10.1.
- Field history showed approximately 17 hours without recorded sensor unavailability before user-confirmed updates/reloads. The final startup/reload capture continued primary polling through incomplete configuration and spectrum transfers; this is evidence of bounded recovery, not uninterrupted Bluetooth connectivity.
- Incomplete bulk transfers persist on the observed ESPHome proxy routes, including the previously identified AIR-1 / ESPHome 2026.9.1 path. Spectrum snapshots can remain old or automatic acquisition can pause; check `acquired_at` and `automatic_paused`. Confirmed writes did not establish a repair and the final supplied capture had them enabled. Keep them off for the planned comparison.
- The stable package changes only release metadata from RC5. It does not add averaging, clamp ordinary readings, infer unverified firmware layouts, or guarantee backfill of consumed measurements after a failed transfer. See [the final field review](https://github.com/303Bryan/ha-radiacode/blob/v2026.10.3/docs/stable-field-review-2026-10-11.md).

---

## [2.0.2rc5] — 2026-10-11

### Added
- **Spectrum acquisition time** — the Spectrum entity and downloadable diagnostics expose `acquired_at`, the UTC time the last complete current-spectrum snapshot was received. Failed reads keep that timestamp; a successful spectrum reset clears it. Accumulation duration remains a separate value.
- **Visible automatic-read pause** — the Spectrum entity exposes `automatic_paused`, including when no histogram has been acquired. Pause/resume changes publish with the retained snapshot, so an old histogram no longer hides stopped acquisition.

### Fixed
- **Metadata publication with cached spectra** — timestamp and pause changes update the entity without rebuilding or traversing the 1,024-channel histogram. Ordinary radiation polls with unchanged spectrum metadata do not republish it. Manual current-spectrum failures also publish pause changes promptly.

### Validation limits
- These fields describe acquisition state; they do not recover missing incoming Bluetooth fragments or change spectrum retry, measurement freshness, or write-mode behavior. Confirm Bluetooth writes remains off by default; existing saved choices are preserved for the planned comparison.

---

## [2.0.2rc4] — 2026-10-10

### Fixed
- **Modern dose-counter records** — identify group 4 from the actual detector configuration and decode the confirmed six-byte counter payload without consuming following live records. Preserve the recognized older 16-byte UserData layout; unknown schemas stop conservatively.
- **Split Bluetooth response headers** — assemble the four-byte length header across notifications and reject invalid or oversized declarations immediately. Enforce the incoming limit negotiated by SET_EXCHANGE, with a hard limit before negotiation; reconnects discard stale transport limits.

### Added
- **Dose Counter sensor** — expose the independent non-resettable counter in µSv, cached separately from the existing accumulated dose since reset. Reset Accumulated Dose affects only its original sensor. Sparse counter updates cannot renew live measurement availability.
- **Experimental confirmed writes** — optional acknowledged Bluetooth writes, disabled by default for existing proxy compatibility. Unsupported characteristics are rejected before command delivery; stalled writes remain bounded and retire the transport without mode fallback or same-connection replay. Options changes use the existing integration reload path.
- **Protocol diagnostics** — record requested/effective write mode, negotiated transmit/receive limits and recognized group-4 schema without exposing full configuration payloads.
- Captured-record, legacy-schema, split-header, negotiated-limit, ACK-stall and Home Assistant entity/options regressions; source evidence and an AIR-1 acceptance plan.

### Validation limits
- Configuration parsing supports the confirmed modern counter and recognized legacy layout; it does not guess other firmware schemas. Reload after a firmware change to refresh cached configuration.
- Full response validation, primary-poll priority, bounded recovery, spectrum circuit breaking and RC3's separate live-stream freshness remain in place. No timestamp bias or packet-stall deadline is relaxed.
- Acknowledged writes are a controlled hardware experiment, not a confirmed repair for incoming proxy notification loss. The manufacturer describes consumed history and connected measurements that are not saved locally; complete backfill after a failed transfer cannot be assumed. Physical AIR-1 soak testing remains pending.

---

## [2.0.2rc3] — 2026-10-10

### Fixed
- **Live measurements rejected after raw/database records** — prefer the newest valid RealTimeData pair over RawData and DoseRateDB in a mixed buffer. The supplied firmware 4.14 logs show raw timestamps about 125–128 seconds ahead of receipt and database timestamps about 41–48 seconds ahead. Selecting them as globally newest displaced current live readings and caused false freshness expiry.
- **Freshness across measurement streams** — keep accepted timestamp watermarks separately for each record type within the current connection. A fallback-only buffer cannot block the next live reading; alternating replayed streams cannot renew the freshness lease. New connections reset timestamp comparisons without extending a cached sample's lease.
- **Sample progression diagnostics** — omit device-time progression across different record types rather than report an invalid cross-stream interval.

### Added
- Field review of RC2's October 10 logs/activity and regressions for future raw/database records, fallback-to-live transitions, cross-stream replays, and real Home Assistant entity publication.
- Home Assistant 2026.10.1 runtime validation, matching the new supplied diagnostics, alongside the existing 2026.9.4 and 2026.10.0 matrix.

### Validation limits
- Retains RC2's bounded recovery, control availability, strict complete-frame checks, spectrum circuit breaker and 60-second minimum measurement lease.
- The supplied logs also contain incomplete DATA_BUF responses while automatic spectrum reads are already paused. This release addresses the confirmed live-sample selection defect; physical proxy notification loss remains unresolved and requires further testing.

---

## [2.0.2rc2] — 2026-10-09

### Fixed
- **Connected controls going unavailable** — device switches, numbers, selects and reset buttons now use Bluetooth availability independently of radiation freshness. A stale radiation stream no longer disables a connected device's known settings. Unknown settings remain unavailable; BLE off, link loss and shutdown disable device controls immediately on publication.
- **Unbounded connection attempts** — enforce a 30-second deadline around the entire connector establishment operation, including its internal retries. Retain the client as soon as the connector constructs it so timeout and cancellation can release partially established proxy resources. Disconnect cleanup remains separately bounded and cancellation-safe. This deadline covers establishment, not the complete initialization or two-attempt coordinator cycle.
- **Truncated sample-block diagnostics** — identify incomplete variable-length blocks rather than silently reporting them fully decoded.

### Added
- **Sample-gap diagnostics** — bounded DATA_BUF summaries include record counts, stopping boundary, valid/invalid measurement candidates and their timestamp ranges. Radiation diagnostics report empty pairs, absent timestamps, repeated/regressed timestamps and suppressed outliers, with the last 20 sample decisions. Full raw buffers and proxy identifiers are not added.
- **Current Home Assistant validation** — test actual coordinator, controls and connection-library behavior on both Home Assistant 2026.9.4 and the supplied 2026.10.0 runtime, alongside decoder and fake-transport regressions.
- **Connectivity review** — October 9 activity, history and primary documentation findings with a controlled AIR-1 proxy acceptance plan in `docs/connectivity-review-2026-10-09.md`.

### Validation limits
- Includes RC1's bounded spectrum retries, 60-second minimum radiation lease and bulk-transfer deadlines. It does not establish why some complete DATA_BUF replies contain no advancing accepted measurement; the new diagnostics distinguish those cases for the next capture. Physical AIR-1/M5Stack proxy soak testing remains required before promoting to stable.

---

## [2.0.2rc1] — 2026-10-03

### Fixed
- **Repeated spectrum reconnects** — pause automatic spectrum acquisition after three consecutive failures. Keep the last complete histogram and continue radiation polling. A successful manual current-spectrum read resumes acquisition; an explicit spectrum reset or integration reload permits a new bounded series of attempts. Manually disabled spectrum polling remains disabled.
- **Brief BLE outages** — retain the last accepted radiation sample for up to 60 seconds (or three configured poll intervals, if longer) during reconnects. An independent expiry timer makes stale measurements unavailable even while a reconnect is still running. Empty buffers and repeated samples never renew this window, and manually disabling BLE makes measurements unavailable immediately.
- **Slow bulk transfers** — allow up to 30 seconds for spectra, configuration and the register directory once response packets start arriving, while retaining the two-second packet-stall deadline and strict complete-frame validation. Ordinary commands, hung writes and reads without any reply retain their ten-second deadline.
- **Interrupted disconnect cleanup** — finish bounded BLE teardown before propagating repeated cancellation, helping release the proxy's connection slot during unload or user disconnect.

### Added
- Spectrum diagnostics report whether automatic acquisition is paused, consecutive failures and the retry limit. Transport diagnostics identify each command's deadline; radiation diagnostics distinguish retained readings from fresh measurements.
- Regression coverage for repeated spectrum failures, manual recovery, stalled versus progressing bulk transfers, and measurement expiry during connection recovery.

### Validation limits
- This is a release candidate for device testing. The reported disconnect intervals match the existing spectrum retry schedule (5, 10, 20, 40, then 60 minutes), which points to failed automatic spectrum transfers; device diagnostics are still needed to confirm that cause.
- Longer deadlines cannot recover notifications that a proxy drops. Pausing failed optional reads prevents an ongoing reconnect loop; it does not repair proxy forwarding loss.

---

## [2.0.1] — 2026-10-03

### Fixed
- **Spectrum acquisition and decoding** — request the histogram directly, accept compressed empty groups, and correctly decode absolute uint32 values and wrapping deltas. Publish only a complete, uniquely valid 1,024-channel spectrum; a successful manual current-spectrum action also updates the dashboard entity.
- **Spectrum chart example** — quote the Plotly `"y"` key so the count array remains assigned to the correct axis. Check the saved card configuration if its key was converted to `true`.
- **Delayed HA readings** — publish radiation measurements before optional identity, temperature, settings, health and spectrum requests. One managed maintenance task handles optional work and is cancelled on disconnect, unload and shutdown.
- **Measurement freshness** — keep dose and count paired, accept genuine zero readings, and expire cached radiation after three poll intervals (at least 15 seconds) without an advancing accepted measurement. Empty buffers, replays and suppressed outliers cannot renew freshness.
- **Alarm record alignment** — consume confirmed count-rate and dose-rate Event payloads so their extra bytes do not prevent decoding subsequent measurements. Unsupported masks stop conservatively.

### Added
- **Transfer diagnostics** — bounded command histories report targets, sequences, link generations, declared/received bytes, notification sizes, latency/gaps, errors and disconnect reasons. Diagnostics also expose measurement freshness, optional-operation status and spectrum attempt/success ages, with source identifiers redacted.
- **Protocol research and regression coverage** — captured-record and synthetic decoder cases, fake BLE transport tests, and coordinator/entity lifecycle tests using Home Assistant 2026.9.4 and Python 3.14.
- **Proxy troubleshooting** — guidance for correlating incomplete HA transfers with ESPHome notification-forwarding warnings and checking the age of the retained spectrum.

### Changed
- **HA requirement** — Home Assistant 2026.9.4 or newer, matching the validated background-task lifecycle.

### Hardware validation and remaining limitations
- RC-103G firmware 4.14 produced complete automatic and manual 1,024-channel spectra and a populated Home Assistant chart. Search mode at 0.5 seconds per bar scrolled steadily. Primary measurements updated at the configured five-second cadence, and one failed spectrum test recovered fresh readings within seven seconds.
- Some spectrum transfers still lose notifications through Bluetooth proxies. An ESPHome `Failed to send notify data response` warning was captured during an incomplete transfer. The integration rejects that transfer, retains the last complete spectrum, releases the affected connection and backs off automatic retries. This release improves decoding and recovery; proxy forwarding loss remains unresolved.
- The previously reported device error code was not captured, and prolonged connection stability has not been established. No proxy firmware or TCP-buffer change is part of this integration release.

---

## [2.0.1rc3] — 2026-10-03

### Fixed
- **Compressed spectra with empty groups** — accept zero-count groups as no-ops, matching the reference clients. A fully received firmware 4.14 spectrum began with two empty groups that RC1 and RC2 rejected. Each group still consumes its header; unsupported encodings, excess channels and incomplete histograms remain rejected.

### Validation limits
- Close-range tests reproduced missing notifications through two different proxies. One subsequent AIR-1 transfer arrived completely and exposed this decoder defect. RC3 still requires repeated complete spectra, a populated dashboard, device-display checks and prolonged connection testing before production promotion.

---

## [2.0.1rc2] — 2026-10-03

### Fixed
- **Measurement buffer alignment after alarms** — consume the confirmed count-rate and dose-rate payloads carried by Event records. RC1's four-byte Event assumption left six bytes unread on the captured count-alarm event and stopped decoding later measurements. Unverified channel masks stop conservatively.

### Added
- Regression coverage using the exact captured 17-byte count-alarm Event followed by a synthetic measurement record, plus legacy, dose-alarm, truncated and unsupported-mask cases.

### Validation limits
- RC1 hardware testing confirmed that spectrum transfers still lose notification packets through the installed proxy, despite bypassing configuration acquisition. RC2 corrects an additional decoder defect; proxy transport reliability and physical display behavior remain under investigation. Do not promote to production until hardware acceptance passes.

---

## [2.0.1rc1] — 2026-10-03

### Fixed
- **Spectrum acquisition** — request the histogram directly instead of requiring a large configuration download first. Validate both supported encodings and accept only a complete, uniquely valid 1,024-channel spectrum. Correct absolute uint32 and wrapping-delta decoding in compressed spectra.
- **Delayed HA readings** — publish DATA_BUF radiation readings before optional identity, temperature, settings, health and spectrum requests. One managed maintenance task handles those requests and is cancelled on disconnect, unload and shutdown.
- **Stale or mismatched measurements** — keep dose and count from the same latest valid record, accept genuine zero readings, and expire cached radiation after three poll intervals (at least 15 seconds) without an advancing measurement. Optional results cannot mark a stale or failed primary poll successful.
- **Manual spectrum action** — successful current-spectrum action results update the Spectrum entity used by dashboard cards.

### Added
- **Transfer diagnostics** — bounded command histories with targets, sequences, link generations, byte/fragment counts, latency/gaps, error categories and disconnect reasons; measurement freshness/provenance, optional-operation status and spectrum attempt/success ages. Source identifiers are redacted in downloadable diagnostics.
- **Research notes** — device/library/proxy evidence and unresolved protocol questions in `docs/protocol-and-stability-research.md`.
- **Real HA regression coverage** — test publication and cancellation using Home Assistant 2026.9.4 and Python 3.14, alongside decoder, fake-transport and captured-record regression tests.

### Changed
- **HA requirement** — Home Assistant 2026.9.4 or newer. The managed background task lifecycle is validated against that runtime; HACS no longer advertises incompatible HA 2024.1 support.

### Validation limits
- Release candidate for RC-103G firmware 4.14 and Bluetooth-proxy validation. Missing notification packets remain a transport failure; incomplete histograms are rejected. Repeated complete spectra, a populated physical dashboard, responsive device/LCD readings, and prolonged connection stability must be verified before promoting this candidate to production.

---

## [2.0.0] — 2026-10-03

### Fixed
- **Spectrum format selection** — read the device configuration before the first spectrum and use the upstream format-0 default when `SpecFormatVersion` is absent. Treat unsupported encodings and malformed spectra as failures instead of publishing an empty or incomplete histogram. Covers a regression vector that previously produced `unsupported vlen=6`.
- **Spectrum dashboard example** — replace the time-based ApexCharts example with a Plotly card using a numeric energy axis. Copy-paste YAML is also provided in `examples/spectrum-card.yaml`.
- **Bluetooth response integrity** — require complete, correctly framed replies; release failed connections on timeout, cancellation, malformed replies or write failures. The command deadline includes writes, and callbacks from retired connections cannot corrupt a new session.
- **Spectrum update overhead** — cache totals and attributes per spectrum snapshot and skip repeated state writes between spectrum reads while preserving availability transitions.
- **HA device registry warning** — use a lookup scoped to the integration's config entry on HA 2026.8+, with compatibility for older HA versions.

### Changed
- **Lower device workload** — settings, device-health diagnostics and the temperature register are read at most once per minute during normal polling. HA setting writes still trigger an immediate settings refresh.
- **Spectrum recovery** — preserve the last complete histogram on failure and back off automatic retries from 5 minutes to 1 hour to avoid repeated heavy transfers. Spectrum polling can still be disabled with interval 0.
- **Diagnostics** — include spectrum format, last spectrum error, channel count and time until the next automatic read.

### Validation limits
- Regression tests cover protocol decoding, repeated BLE commands, failures/cancellation, coordinator scheduling and spectrum entity updates. A prolonged RC-103G FW 4.14 hardware test and confirmation of the reported device error remain outstanding; this release does not claim to diagnose that uncaptured error.

---

## [2.0.0b1] — 2026-07-05

First 2.0 beta: **gamma spectrum support**.

### Added
- **Spectrum sensor** — state is the total count across all channels; attributes carry the full 1024-channel histogram (`channels`), the channel→keV energy calibration (`calibration_a0/a1/a2`, E = a0 + a1·ch + a2·ch²), accumulation `duration_s`, and a `truncated` flag. The `channels` attribute is excluded from the recorder so the HA database is unaffected. See the README for a copy-paste ApexCharts card that renders the spectrum as an energy plot.
- **`radiacode.get_spectrum` action** — on-demand spectrum read with response data (current or accumulated via `accumulated: true`), for scripts, automations, and template charts.
- **Spectrum Reset button** — clears the current spectrum accumulation on the device.
- **Spectrum poll interval option** — default 60 s, configurable up to 3600 s; set to 0 to disable spectrum polling entirely. The spectrum is the largest BLE transfer the integration performs.
- Protocol: spectrum decoders for both wire formats (v0 raw uint32, v1 run-length/delta), the format version parsed from the device configuration text, `WR_VIRT_STRING` command for spectrum reset.

### Known limitations (beta)
- Through an ESPHome BT proxy the spectrum transfer may be truncated by the proxy's notification buffer. Truncated spectra decode cleanly up to the cut (leading channels, where most background counts live) and are flagged `truncated: true`. Direct Bluetooth adapters receive full spectra.

---

## [1.3.0] — 2026-07-05

Stable release of the 1.3.0 beta cycle, corrected against RC-103 FW 4.14 hardware results.

### Added
- **Device-health sensors** (batched VSFR read once per minute):
  - **SiPM Bias Voltage** (mV) — verified reading ~26,963 mV (~27 V); drift indicates SiPM aging
  - **MCU Temperature** (°C) — *disabled by default*; hardware-verified as centi-degrees, now correctly scaled (÷100 → e.g. 29.7 °C)
  - **MCU Vref** (mV) — *disabled by default*; verified ~2,093 mV
- **SFR register directory** — the device's self-describing register listing is read once after connect, logged, and included in the diagnostics download. Note: RC-103 FW 4.14 returns it empty over BLE; the field is null in that case.

### Fixed (vs. 1.3.0b1/b2)
- **MCU Temperature scaling** — raw register is centi-°C; was displayed unscaled (e.g. 2971 °C).
- **Accelerometer X/Y/Z removed** — FW rejects the ACC registers over BLE (always Unknown); the entities are removed and cleaned from the registry on upgrade.
- **Empty SFR directory** no longer logs a misleading "0 bytes, 0 entries" INFO line.

---

## [1.3.0b2] — 2026-07-05

### Added
- **SFR register directory** — the device self-describes every Special Function Register it supports (address, size, type, signedness) via the `SFR_FILE` virtual string. The integration now reads this once after connecting, logs a one-line summary at INFO (full listing at debug level), and includes it in the diagnostics download under `device.sfr_register_directory`. This is the authoritative per-firmware source for verifying the register formats used by the 1.3.0b1 device-health sensors. Through a BT proxy the listing may be truncated by the notification buffer limit — a partial listing is kept.

---

## [1.3.0b1] — 2026-07-05

### Added
- **Device-health sensors** — six new diagnostic sensors read from documented (but previously unexercised over BLE) VSFR registers, batched once per minute:
  - **SiPM Bias Voltage** (mV) — detector bias; drift indicates SiPM aging
  - **MCU Temperature** (°C) — *disabled by default*
  - **MCU Vref** (mV) — *disabled by default*
  - **Accelerometer X/Y/Z** (raw) — device orientation; *disabled by default*

  The uncertain entities start disabled because these registers have never been validated over BLE (scaling for MCU temp/Vref and accelerometer axes is undocumented) — enable them from the entity settings to help verify. Registers the firmware rejects show as Unknown; the health batch failing never affects the radiation sensors.
- Device-health readings included in the downloadable diagnostics dump.

---

## [1.2.0] — 2026-07-05

### Added
- **Hardness sensor** — the dimensionless spectral hardness coefficient shown by the Radiacode mobile app: dose rate (µR/h) ÷ count rate (cps). Characterises which energies dominate the spectrum independent of intensity; each isotope has a characteristic hardness, enabling pseudo-identification of sources from HA history graphs. Computed from the same (outlier-filtered) dose/count values exposed to HA, so all three sensors stay mutually consistent.

---

## [1.1.0] — 2026-07-05

Stable release — identical integration code to [1.1.0b1], promoted after validation on RC-103 hardware (FW 4.14).

### Added
- **Dose rate outlier suppression** — corrupt one-off readings from truncated BT-proxy transfers (e.g. 40,000 µSv/h at background) are rejected or held for one-poll confirmation; genuine sustained radiation events pass through with at most one poll of delay. Applies to count rate too.
- **Radiation Alarm is now a 3-state enum sensor** — **No Alarm / L1 Alarm / L2 Alarm** with state-dependent icons, replacing the Safe/Unsafe binary sensor. ⚠️ Automations referencing `binary_sensor.*_radiation_alarm` must switch to `sensor.*_radiation_alarm`.

### Fixed
- **Signal Strength intermittency** — last observed RSSI is held while the BLE connection is active (a connected peripheral cannot advertise) plus a 15-minute grace window when disconnected.
- **Graph gaps** — dose/count rate fall back to the last known value when a poll decodes no records.
- **Log spam** — routine BT-proxy truncation messages downgraded to debug.

---

## [1.1.0b1] — 2026-07-05

### Added
- **Dose rate outlier suppression** — Truncated BLE transfers through ESPHome BT proxies could occasionally produce a misparsed record with an absurd value (e.g. 40,000 µSv/h at background), ruining graph scaling. Two integrity-preserving layers now guard against this: records with non-finite/negative values are rejected at decode time, and a reading that jumps more than 50× above baseline is held back for **one poll** — if the next poll confirms it (genuine radiation events are sustained), it passes through. Real events are never hidden; worst case they appear one poll (~5 s) later. Suppressed outliers are logged as warnings. The same protection applies to count rate.
- **Radiation Alarm is now a 3-state enum sensor** — displays **No Alarm / L1 Alarm / L2 Alarm** instead of the previous Safe/Unsafe binary sensor, with a state-dependent icon. The orphaned binary_sensor registry entry is removed automatically on upgrade. Automations using the old `binary_sensor.*_radiation_alarm` entity must be updated to the new `sensor.*_radiation_alarm` states.

### Fixed
- **Signal Strength intermittency** — the sensor read "Unknown" whenever the HA scanner's advertisement history expired, which is the norm while the BLE connection is active (a connected BLE peripheral stops advertising). The sensor now also checks non-connectable scanner history and holds the last observed RSSI while the connection is active (plus a 15-minute grace window when disconnected).
- **Graph gaps on record-less polls** — dose rate and count rate now fall back to the last known value when a poll's transfer contained no decodable records (previously only zero values fell back, not missing ones).
- **Log spam** — the "Partial response … using partial data" and "VS data truncated" messages fired on a large share of polls through BT proxies (documented, expected behaviour) at WARNING level, flooding the HA log every few minutes. Both are now DEBUG.

---

## [1.0.0] — 2026-06-10

First stable 1.0 release — identical integration code to [1.0.0b1], promoted after validation on RC-103 hardware (FW 4.8) through an ESPHome BT proxy: options flow reload, dose reset, radiation alarm sensor, and diagnostics download all confirmed working.

Highlights since 0.6.4 (full details under [1.0.0b1]):

### Added
- **Configurable poll interval** (5–300 s) via a new options flow.
- **Radiation Alarm binary sensor** driven by the device's L1/L2 dose rate thresholds, with `alarm_level` attribute for automations.
- **Diagnostics support** — downloadable dump from the device page (address/name redacted).
- **Protocol test suite** — 33 pytest unit tests, run in CI alongside hassfest and HACS validation.
- **Release workflow** — manually-dispatched GitHub Action that tags `v<version>` from `manifest.json` and publishes a release with the matching CHANGELOG section as notes; PEP 440 pre-release versions are automatically marked as GitHub pre-releases for HACS beta users.

### Fixed
- Dose Reset now zeroes the Accumulated Dose sensor immediately.
- Clean `ConnectionError` (instead of `AttributeError` crash) when a BLE write races a disconnect.
- BLE link released on HA shutdown and entry unload, freeing the device for the mobile app.
- Manual config flow validates and normalises Bluetooth addresses.
- Deprecated `asyncio.get_event_loop()` replaced; corrupt notification packets guarded; manifest now depends on `bluetooth_adapters`.

---

## [1.0.0b1] — 2026-06-10

First 1.0 beta. Focus: configurability, observability, and robustness.

### Added
- **Configurable poll interval** — New options flow (Settings → Devices & Services → Radiacode → Configure) lets you set the BLE poll interval from 5 to 300 seconds. Longer intervals reduce BT proxy load and device battery drain.
- **Radiation Alarm binary sensor** — Turns on when the dose rate reaches the device's L1 alarm threshold; the active alarm level (0/1/2) and both thresholds (µSv/h) are exposed as attributes for automations. Computed in HA from device thresholds, so it works even with device sound/vibration off.
- **Diagnostics support** — Download a diagnostics dump (connection stats, last sensor/settings snapshot, options) from the device page. Bluetooth address and device name are redacted.
- **Protocol test suite** — 33 pytest unit tests covering command framing, response parsing, VSFR batch decoding, data_buf decoding, unit conversion, and settings/identity decoders. Runs in CI alongside hassfest and HACS validation.
- **Manual entry address normalisation** — Bluetooth addresses entered with dashes, dots, or no separators are normalised to colon format; invalid addresses are rejected with a clear error instead of creating a broken entry.

### Fixed
- **Dose Reset latency** — Pressing Dose Reset now zeroes the Accumulated Dose sensor immediately. Previously the cached pre-reset value kept showing for up to a minute (until the next RareData record).
- **Crash race on disconnect during command** — A BLE write racing with a disconnect could raise `AttributeError` (`NoneType.write_gatt_char`); it now raises a clean `ConnectionError` that the coordinator's retry logic handles.
- **Deprecated event-loop API** — `asyncio.get_event_loop()` inside the command loop replaced with `get_running_loop()` (the former is deprecated in coroutines and slated for removal).
- **Corrupt notification guard** — A malformed first notification packet declaring a negative body length is now ignored instead of corrupting reassembly state.
- **BLE teardown on shutdown/unload** — The BLE connection is now released on Home Assistant shutdown and config entry unload, freeing the device for the mobile app while HA is down. Entry unload no longer reaches into the client through a private attribute.
- **Bluetooth dependency** — Manifest now depends on `bluetooth_adapters` (the HA-recommended dependency for BLE integrations) instead of `bluetooth`.
- **Discovery UX** — The discovered-device card now shows the device name, and the confirm dialog is a proper single-button confirmation.

### Changed
- **README** — Corrected alarm threshold ranges, documented all diagnostic/connection entities, the new options flow, and filled in the previously empty debug-logging section.

---

## [0.6.4] — 2026-04-27

### Fixed
- **Bleak compatibility (#9)** — Replace deprecated `BleakClient.set_disconnected_callback()` (removed in bleak 1.0) with the `disconnected_callback=` argument to `establish_connection()`. The deprecated call raised `AttributeError` on recent installs before the init handshake ever ran, leaving every entity except RSSI permanently unavailable.
- **Init-failure diagnostics (#9)** — Each post-connect step (`service_discovery`, `start_notify`, `set_exchange`, `set_time`, `device_time`) is now wrapped in a `RadiaCodeInitError` carrying the failing step name. The coordinator surfaces it on the BLE Connected sensor's `last_error` attribute, so users (especially early RC-101 owners on FW 4.14) can see exactly where init fails without enabling debug logging.
- **GATT service verification (#9)** — After the BLE connection is established the client checks that the expected RadiaCode service UUID is present and logs all discovered services if not, instead of timing out 10 s later on the first `SET_EXCHANGE` write.

---

## [0.4.0] — 2026-03-06

### Added
- **Device controls** — Switches, numbers, selects, and buttons for full Radiacode configuration from HA (sound, vibration, display, brightness, alarm thresholds, orientation, dose reset).
- **Integration icon** — Radiation trefoil icon, light + dark theme (1× and 2×).
- **Temperature sensor** — Internal device temperature via VSFR `TEMP_degC`.

### Fixed
- **Dose rate unit conversion** — Raw `data_buf` dose_rate is in R/h; multiplied by 10,000 to produce correct µSv/h values (~0.10–0.30 µSv/h at background).
- **Accumulated dose unit** — Same ×10,000 conversion applied to `RareData.dose` (R → µSv).
- **DoseRateDB and RawData decoding** — Previously skipped record types now decoded and used as dose rate sources.
- **Write Without Response** — BLE writes use `response=False`; ATT Write Requests stalled 10+ s through ESPHome BT proxies.
- **BLE device lookup** — `async_ble_device_from_address()` called only on new connections, not every poll.
- **Partial VSFR batch responses** — Sensor registers marked invalid by firmware are gracefully skipped.
- **BLE command serialisation** — Commands queued to prevent framing corruption through BT proxies.

### Changed
- **Polling** — `data_buf` is now the primary source for dose rate, count rate, accumulated dose, and battery; only `TEMP_degC` still uses a VSFR batch read.
- **Branding** — Renamed "RadiaCode" → "Radiacode" throughout.

---

## [0.4.0b6] — 2026-03-06

### Changed
- **Branding** — Rename "RadiaCode" → "Radiacode" throughout (manifest, hacs.json, strings, translations, README).
- **Documentation** — Add Device Controls section to README covering all switch/number/select/button entities; remove now-resolved dose rate known limitation; full CHANGELOG history for all versions.
- **Icon** — README header now displays the integration icon so it renders correctly in HACS and GitHub.

---

## [0.4.0b5] — 2026-03-06

### Fixed
- **Dose rate unit conversion** — Dose rate was displaying `0.0000 µSv/h` because the raw `data_buf` float is in **R/h (Roentgen per hour)**, not µSv/h. Multiplying by 10,000 (= ×1,000,000 for µR/h, ÷100 for µSv/h) gives the correct value (e.g. ~0.10–0.30 µSv/h at background). Confirmed via cdump reference examples (`narodmon.py`: `1e6 * dose_rate` → µR/h; `webserver.py`: `1e4 * dose_rate` → µSv/h).
- **Accumulated dose unit** — Same ×10,000 conversion applied to `RareData.dose` (R → µSv).

---

## [0.4.0b4] — 2026-03-06

### Added
- **Diagnostic logging** — `decode_data_buf` now logs raw hex prefix, gid distribution, and per-record dose rate in scientific notation to aid unit investigation.

### Fixed
- **DoseRateDB and RawData decoding** — `data_buf` records of type DoseRateDB (gid=2) and RawData (gid=1) were previously skipped; they are now decoded and contribute to the dose rate reading.

### Changed
- **Simplified polling** — Removed broken individual VSFR reads (`RD_VIRT_SFR`, CMD 0x0824) for `DR_uR_h` and `DS_uR`; device firmware rejects these over BLE. Only `TEMP_degC` is still read via VSFR batch; all other values come from `data_buf`.

---

## [0.4.0b3] — 2026-03-06

### Fixed
- **Individual VSFR reads** — Added `CMD.RD_VIRT_SFR` (0x0824) as fallback for dose rate and accumulated dose when batch reads mark those registers invalid. (Superseded by b4 — device also rejects individual reads over BLE.)

---

## [0.4.0b2] — 2026-03-05

### Added
- **Device controls** — Exposes Radiacode configuration as writable HA entities:
  - **Switches**: Sound on/off, Vibration on/off, Display on/off, Display Backlight on/off
  - **Numbers**: Display Brightness (0–9), Dose Rate alarm thresholds L1/L2 (µSv/h), Count Rate alarm thresholds L1/L2 (cps), Accumulated Dose alarm thresholds L1/L2 (µSv)
  - **Selects**: Display Auto-Off time (5/10/15/30 s), Display Orientation (Auto/Right/Left)
  - **Button**: Reset Accumulated Dose

### Fixed
- **Partial VSFR batch responses** — The device marks sensor registers (DR_uR_h, DS_uR) as invalid in batch reads; these are now gracefully skipped rather than raising an error.
- **BLE command serialisation** — Concurrent BLE writes through ESPHome proxies could corrupt framing; commands are now queued and sent sequentially.

---

## [0.3.0] — 2026-03-05

### Added
- **Integration icon** — Radiation trefoil icon (light + dark theme, 1× and 2×) for HACS and the HA integrations page.
- **Temperature sensor** — Internal device temperature via VSFR `TEMP_degC` register.

### Fixed
- **Write Without Response** — BLE writes now use `response=False` (Write Without Response). ATT Write Requests (`response=True`) would stall 10+ seconds through ESPHome BT proxies.
- **BLE device lookup** — `async_ble_device_from_address()` is now called only when establishing a new connection, not on every poll. The previous behaviour caused false "not found" errors when the scanner was busy, killing healthy connections.

---

## [0.2.0] — 2026-03-02

### Fixed
- **Battery level** — was reporting 10,000% instead of 0–100%. The raw device value was being double-scaled.
- **Post-reconnect zero readings** — dose rate and count rate briefly showed 0.0 after reconnection. The coordinator now caches the last known good values and substitutes them until the device resumes streaming.
- **Disconnect timeout** — added 5-second timeout on `stop_notify()` and `disconnect()` to prevent hanging on dead BLE links.

### Changed
- **Poll interval** — reduced from 15 seconds to 5 seconds for faster updates.

---

## [0.1.0] — 2026-03-02

Initial public release.

### Added
- BLE integration for Radiacode RC-102, RC-103, and RC-110 devices
- **Dose Rate** sensor (µSv/h)
- **Count Rate** sensor (cps)
- **Accumulated Dose** sensor (µSv)
- **Battery** sensor (%)
- Auto-discovery via Home Assistant Bluetooth integration
- Manual MAC address entry for BT proxy environments
- Config flow with Bluetooth confirmation dialog
- Persistent BLE connection between polls
- Stall-based timeout detection for ESPHome BT proxy notification buffer limits
- Automatic retry on stale connection detection (same poll cycle recovery)
- GitHub Actions CI: hassfest + HACS validation

[Unreleased]: https://github.com/303Bryan/ha-radiacode/compare/v2.0.2rc1...HEAD
[2.0.2rc1]: https://github.com/303Bryan/ha-radiacode/releases/tag/v2.0.2rc1
[2.0.1]: https://github.com/303Bryan/ha-radiacode/releases/tag/v2.0.1
[2.0.0]: https://github.com/303Bryan/ha-radiacode/releases/tag/v2.0.0
[2.0.0b1]: https://github.com/303Bryan/ha-radiacode/releases/tag/v2.0.0b1
[1.3.0]: https://github.com/303Bryan/ha-radiacode/releases/tag/v1.3.0
[1.3.0b2]: https://github.com/303Bryan/ha-radiacode/releases/tag/v1.3.0b2
[1.3.0b1]: https://github.com/303Bryan/ha-radiacode/releases/tag/v1.3.0b1
[1.2.0]: https://github.com/303Bryan/ha-radiacode/releases/tag/v1.2.0
[1.1.0]: https://github.com/303Bryan/ha-radiacode/releases/tag/v1.1.0
[1.1.0b1]: https://github.com/303Bryan/ha-radiacode/releases/tag/v1.1.0b1
[1.0.0]: https://github.com/303Bryan/ha-radiacode/releases/tag/v1.0.0
[1.0.0b1]: https://github.com/303Bryan/ha-radiacode/releases/tag/v1.0.0b1
[0.6.4]: https://github.com/303Bryan/ha-radiacode/releases/tag/v0.6.4
[0.4.0]: https://github.com/303Bryan/ha-radiacode/releases/tag/v0.4.0
[0.4.0b6]: https://github.com/303Bryan/ha-radiacode/releases/tag/v0.4.0b6
[0.4.0b5]: https://github.com/303Bryan/ha-radiacode/releases/tag/v0.4.0b5
[0.4.0b4]: https://github.com/303Bryan/ha-radiacode/releases/tag/v0.4.0b4
[0.4.0b3]: https://github.com/303Bryan/ha-radiacode/releases/tag/v0.4.0b3
[0.4.0b2]: https://github.com/303Bryan/ha-radiacode/releases/tag/v0.4.0b2
[0.3.0]: https://github.com/303Bryan/ha-radiacode/releases/tag/v0.3.0
[0.2.0]: https://github.com/303Bryan/ha-radiacode/releases/tag/v0.2.0
[0.1.0]: https://github.com/303Bryan/ha-radiacode/releases/tag/v0.1.0

[2026.11.1]: https://github.com/303Bryan/ha-radiacode/releases/tag/v2026.11.1
