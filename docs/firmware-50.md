# RC-103 firmware 5.0

The first 2027.01.1 beta recognizes the **RC-103** with application version **5.0** and build **Dec 28 2026 10:59:07**. It reads the detector identity after each connection. An exact match lets Home Assistant use a small built-in layout without requesting the full configuration over Bluetooth. A complete device declaration takes precedence. A different build or model cannot select this profile by version alone.

## What changed

| Field | Previous 4.15 profiles | Verified RC-103 5.0 |
| --- | --- | --- |
| Real-time flags (channel 17) | 16 bits | 8 bits |
| Measurement session ID (channel 24) | 8 bits | 32 bits |
| Live record body | 16 bytes | 15 bytes |
| Measurement session body | 19 bytes | 22 bytes |

Both boundaries matter. If either one is wrong, the decoder can lose the records that follow. Session records do not refresh live rates. The separate dose counter, battery and dose records, event fields, units and scaling match the existing 4.15 declarations. The detector declares spectrum format 1. A complete histogram must still pass all normal checks.

Other builds can declare their own supported fields. The session ID accepts the matching unsigned 8-bit or 32-bit wire and representation types. A contradictory pair blocks decoding of that group. The integration keeps the five previous 4.15 profiles. Radiacode ZERO remains unsupported.

## Accumulated Dose

On the RC-103 build above, the detector’s register directory lists the dose thresholds and reset control but omits the old since-reset total at `0x8022`. With `2027.01.1b1`, three direct reads failed and the integration logged a final return code of 0. Periodic group 3 records (`RareData`, channel 7) continued to supply the total. Group 4 reports a separate counter.

For this exact model, version and application build, the integration now skips the optional register read. This decision also applies when the record layout comes from the detector or private storage. The update frequency still depends on the detector. Other builds keep the bounded register checks. An empty or partial register directory alone cannot disable them.

## Evidence and limits

On December 31, 2026 UTC, four USB reads from one RC-103 returned the same 4,299-byte configuration. The reduced profile matched the structural descriptions of all seven groups and the declared spectrum format. The updated parser also accepted the full device configuration privately. The published layout contains only the protocol fields needed for decoding. The repository excludes the full capture, device identifiers and firmware images.

The Apple 2.0.1 and Windows 1.17.01 applications supplied identical RC-103 update packages. The profile uses the application build returned by the detector. Package timestamps and message lengths do not identify an installed build.

The preceding beta received live rates and spectra on this detector. It also experienced incomplete Bluetooth transfers, including a 4,311-byte configuration response with bytes missing. The new profile avoids that particular transfer. Spectrum and register directory transfers still depend on Bluetooth reliability.

Automated tests use synthetic messages, including the two common observed message lengths, a large session ID followed by live and slower readings, and a full event mask. The Home Assistant runtime tests simulate an upgrade, a changed build and private storage. These checks do not establish on-device performance of the new beta or support for every model.

## Before stable promotion

1. Update the existing installation and restart Home Assistant. Confirm one detector, the original entity IDs and saved options.
2. For the build above, check that diagnostics show `transport.configuration.source` as `firmware_profile` or a validated device or storage source. Look for supported groups 0, 1, 2, 3 and 5, an event schema and `dose_counter` for group 4.
3. Check paired rates against the detector, then wait for battery, temperature and each dose total. Verify that session records leave later readings intact. Do not reset accumulated dose to test this.
4. Compare complete 1,024-channel spectrum acquisitions, transfer failures, reconnects and reading gaps through a normal overnight run and a controlled reconnect. Record the connected proxy and software versions. Check [recovery guidance](troubleshooting.md#after-a-detector-firmware-update) if an expected value stays unavailable.
5. Under `runtime.accumulated_dose` in diagnostics, confirm `register_read_status` is `unsupported`, failures stay at zero and `register_read_paused` stays false. Wait for `measurement_source` to show `rare_data` and the observation age to drop again on a later report. Compare the since-reset total with the detector display in the same units.

The detector’s optional PIN protection remains in effect. Home Assistant never requests or stores a PIN. See [reset controls](usage.md#buttons).
