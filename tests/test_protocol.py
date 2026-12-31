"""Unit tests for the RadiaCode BLE protocol layer (pure data, no I/O)."""

import datetime
import hashlib
import struct
from pathlib import Path

import pytest

BASE_TIME = datetime.datetime(2026, 1, 1, 12, 0, 0)


def test_installed_component_includes_project_license():
    """Keep the installed MIT notice in sync with the repository license."""
    root = Path(__file__).resolve().parents[1]
    installed = root / "custom_components" / "radiacode" / "LICENSE"
    assert installed.read_bytes() == (root / "LICENSE").read_bytes()


def test_installed_protocol_includes_upstream_license(protocol):
    """Keep the complete notice beside the decoder even in component-only installs."""
    # cdump/radiacode LICENSE at 2b217916f49f5eedddf8f0d9116fcfd3c6b8832e.
    notice = Path(protocol.__file__).with_name("LICENSE.cdump.txt").read_text(encoding="utf-8")
    assert hashlib.sha256(notice.encode()).hexdigest() == (
        "c876e0d03dac87d37dee794d1e77ea4edb828513ac8b34114a55e17ccfe42fa3"
    )


# ── Command builder ───────────────────────────────────────────────────────────


def test_build_command_no_args(protocol):
    packet = protocol.build_command(0x0A04, 3)
    # [len=4] [cmd_lo cmd_hi] [0x00] [0x80+seq]
    assert packet == bytes.fromhex("04000000") + bytes([0x04, 0x0A, 0x00, 0x83])


def test_build_command_with_args(protocol):
    packet = protocol.build_command(0x0007, 0, b"\x01\xff\x12\xff")
    assert packet == bytes.fromhex("08000000") + bytes(
        [0x07, 0x00, 0x00, 0x80, 0x01, 0xFF, 0x12, 0xFF]
    )


def test_build_command_seq_wraps_at_32(protocol):
    packet = protocol.build_command(0x0007, 33)
    assert packet[7] == 0x80 + 1


# ── Response echo header ──────────────────────────────────────────────────────


def test_parse_response_body_valid(protocol):
    body = bytes([0x07, 0x00, 0x00, 0x85]) + b"payload"
    assert protocol.parse_response_body(body, 0x0007, 5) == b"payload"


def test_parse_response_body_cmd_mismatch(protocol):
    body = bytes([0x08, 0x00, 0x00, 0x85]) + b"payload"
    with pytest.raises(ValueError, match="echo header mismatch"):
        protocol.parse_response_body(body, 0x0007, 5)


def test_parse_response_body_seq_mismatch(protocol):
    body = bytes([0x07, 0x00, 0x00, 0x86]) + b"payload"
    with pytest.raises(ValueError, match="echo header mismatch"):
        protocol.parse_response_body(body, 0x0007, 5)


def test_parse_response_body_reserved_byte_mismatch(protocol):
    body = bytes([0x07, 0x00, 0x01, 0x85]) + b"payload"
    with pytest.raises(ValueError, match="echo header mismatch.*reserved=0x01"):
        protocol.parse_response_body(body, 0x0007, 5)


def test_parse_response_body_too_short(protocol):
    with pytest.raises(ValueError, match="too short"):
        protocol.parse_response_body(b"\x07\x00", 0x0007, 0)


# ── VS (virtual string) responses ─────────────────────────────────────────────


def test_parse_vs_response_valid(protocol):
    payload = struct.pack("<II", 1, 5) + b"hello"
    assert protocol.parse_vs_response(payload) == b"hello"


def test_parse_vs_response_strips_trailing_null(protocol):
    # Firmware bug: stray trailing null byte after declared length
    payload = struct.pack("<II", 1, 5) + b"hello\x00"
    assert protocol.parse_vs_response(payload) == b"hello"


def test_parse_vs_response_bad_retcode(protocol):
    payload = struct.pack("<II", 0, 5) + b"hello"
    with pytest.raises(ValueError, match="retcode"):
        protocol.parse_vs_response(payload)


def test_parse_vs_response_truncated_raises(protocol):
    # A complete outer frame must contain all bytes of its declared VS value.
    # Accepting this could silently remove SpecFormatVersion from configuration.
    payload = struct.pack("<II", 1, 100) + b"part"
    with pytest.raises(ValueError, match="length mismatch"):
        protocol.parse_vs_response(payload)


def test_parse_vs_response_empty_is_valid(protocol):
    assert protocol.parse_vs_response(struct.pack("<II", 1, 0)) == b""
    assert protocol.parse_vs_response(struct.pack("<II", 1, 0) + b"\x00") == b""


@pytest.mark.parametrize("extra", [b"\x01", b"\x00\x00"])
def test_parse_vs_response_padding_workaround_only_allows_single_null(protocol, extra):
    with pytest.raises(ValueError, match="length mismatch"):
        protocol.parse_vs_response(struct.pack("<II", 1, 5) + b"hello" + extra)


def test_parse_vs_response_keeps_null_within_declared_length(protocol):
    payload = struct.pack("<II", 1, 6) + b"hello\x00"
    assert protocol.parse_vs_response(payload) == b"hello\x00"


def test_parse_vs_response_overlong_raises(protocol):
    payload = struct.pack("<II", 1, 2) + b"toolong"
    with pytest.raises(ValueError, match="length mismatch"):
        protocol.parse_vs_response(payload)


# ── VSFR responses ────────────────────────────────────────────────────────────


def test_parse_vsfr_batch_single_float(protocol):
    payload = struct.pack("<I", 0b1) + struct.pack("<f", 25.5)
    values = protocol.parse_vsfr_batch_response(payload, [protocol.VSFR.TEMP_degC])
    assert values == [25.5]


def test_parse_vsfr_batch_invalid_register_is_none(protocol):
    payload = struct.pack("<I", 0)
    values = protocol.parse_vsfr_batch_response(payload, [protocol.VSFR.TEMP_degC])
    assert values == [None]


def test_parse_vsfr_batch_mixed_validity(protocol):
    ids = [protocol.VSFR.SOUND_ON, protocol.VSFR.VIBRO_ON, protocol.VSFR.DISP_BRT]
    # Registers 0 and 2 valid; register 1 omitted from payload entirely
    payload = struct.pack("<III", 0b101, 1, 7)
    values = protocol.parse_vsfr_batch_response(payload, ids)
    assert values == [1, None, 7]


def test_parse_vsfr_batch_too_short_raises(protocol):
    payload = struct.pack("<I", 0b11) + struct.pack("<I", 1)  # claims 2, has 1
    with pytest.raises(ValueError, match="too short"):
        protocol.parse_vsfr_batch_response(
            payload, [protocol.VSFR.SOUND_ON, protocol.VSFR.VIBRO_ON]
        )


def test_parse_write_response(protocol):
    assert protocol.parse_write_response(struct.pack("<I", 1)) is True
    assert protocol.parse_write_response(struct.pack("<I", 0)) is False
    with pytest.raises(ValueError):
        protocol.parse_write_response(b"\x01")


def test_parse_vsfr_read_response(protocol):
    payload = struct.pack("<I", 1) + struct.pack("<f", -3.25)
    assert protocol.parse_vsfr_read_response(payload, protocol.VSFR.TEMP_degC) == -3.25

    payload = struct.pack("<II", 1, 42)
    assert protocol.parse_vsfr_read_response(payload, protocol.VSFR.CPS) == 42

    with pytest.raises(ValueError, match="retcode"):
        protocol.parse_vsfr_read_response(struct.pack("<II", 0, 0), protocol.VSFR.CPS)


# ── data_buf decoding ─────────────────────────────────────────────────────────


def _real_time_record(seq, ts_offset=0, count_rate=10.5, dose_rate=1.23e-4):
    header = struct.pack("<BBBi", seq, 0, 0, ts_offset)
    body = struct.pack("<ffHHHB", count_rate, dose_rate, 15, 20, 0, 0)
    return header + body


def _rare_data_record(seq, ts_offset=0, dose=0.001, temp_c=25.5, charge_pct=87.0):
    header = struct.pack("<BBBi", seq, 0, 3, ts_offset)
    body = struct.pack(
        "<IfHHH", 600, dose, int(temp_c * 100 + 2000), int(charge_pct * 100), 0
    )
    return header + body


def test_decode_real_time_data(protocol):
    records = protocol.decode_data_buf(_real_time_record(0), BASE_TIME)
    assert len(records) == 1
    rec = records[0]
    assert isinstance(rec, protocol.RealTimeData)
    assert rec.count_rate == pytest.approx(10.5)
    assert rec.dose_rate == pytest.approx(1.23e-4)
    assert rec.count_rate_err == pytest.approx(1.5)
    assert rec.dose_rate_err == pytest.approx(2.0)
    assert rec.dt == BASE_TIME


@pytest.mark.parametrize(
    "wire_hex,offset,flags,count_rate,dose_rate,count_err,dose_err",
    [
        (
            "fd000078dfffff8fb83b41e56989372b009600400000",
            -8328, 0x0040, 11.732558250427246, 1.6380983652197756e-5, 4.3, 15.0,
        ),
        (
            "0b00007dfeffff6666464144dd8737b2009902404000",
            -387, 0x4040, 12.399999618530273, 1.619628892512992e-5, 17.8, 66.5,
        ),
        (
            "780000e74800007ae838413f918e372a009600404000",
            18663, 0x4040, 11.556756973266602, 1.6995354599202983e-5, 4.2, 15.0,
        ),
    ],
)
def test_captured_real_time_records_preserve_offsets_flags_and_rates(
    protocol, wire_hex, offset, flags, count_rate, dose_rate, count_err, dose_err
):
    # Exact 22-byte records from a 103G/FW 4.14 diagnostic capture. Only
    # measurement wire fields are retained; the time anchor below is synthetic.
    wire = bytes.fromhex(wire_hex)
    assert len(wire) == 22
    records = protocol.decode_data_buf(wire, BASE_TIME)
    assert len(records) == 1
    record = records[0]
    assert isinstance(record, protocol.RealTimeData)
    assert record.dt == BASE_TIME + datetime.timedelta(milliseconds=offset * 10)
    assert record.flags == flags
    assert record.real_time_flags == 0
    assert record.count_rate == pytest.approx(count_rate)
    assert record.dose_rate == pytest.approx(dose_rate)
    assert record.count_rate_err == pytest.approx(count_err)
    assert record.dose_rate_err == pytest.approx(dose_err)

    data = protocol.extract_sensor_values(records)
    assert data.count_rate == pytest.approx(count_rate)
    assert data.dose_rate == pytest.approx(dose_rate * 10000)
    assert data.measurement_time == record.dt
    assert data.measurement_type == "RealTimeData"
    assert data.measurement_flags == flags


def test_decode_rare_data(protocol):
    records = protocol.decode_data_buf(_rare_data_record(0, ts_offset=100), BASE_TIME)
    assert len(records) == 1
    rec = records[0]
    assert isinstance(rec, protocol.RareData)
    assert rec.dose == pytest.approx(0.001)
    assert rec.temperature == pytest.approx(25.5)
    assert rec.charge_level == pytest.approx(87.0)
    # ts_offset is in 10 ms units
    assert rec.dt == BASE_TIME + datetime.timedelta(seconds=1)


def test_decode_multiple_records_sequential(protocol):
    data = _real_time_record(7) + _rare_data_record(8)
    records = protocol.decode_data_buf(data, BASE_TIME)
    assert len(records) == 2


def test_captured_count_alarm_event_preserves_following_record(protocol, caplog):
    # Exact 17-byte Event from the 103G/FW 4.14 RC1 capture. The following
    # 22-byte RTD is synthetic; its sequence tests the captured boundary.
    event = bytes.fromhex("5d00077b0c0000140340110b67a0413100")
    assert len(event) == 17
    seq, eid, gid, offset, code, mask, flags, reading, error = struct.unpack(
        "<BBBiBBHfH", event
    )
    assert (seq, eid, gid, offset, code, mask, flags) == (
        93, 0, 7, 3195, 20, 3, 0x1140,
    )
    assert reading == pytest.approx(20.05, abs=0.001)
    assert error == 49

    following = _real_time_record(94, ts_offset=3200, count_rate=12.5, dose_rate=2e-5)
    with caplog.at_level("DEBUG", logger=protocol.__name__):
        records = protocol.decode_data_buf(event + following, BASE_TIME)
    assert len(records) == 1
    assert isinstance(records[0], protocol.RealTimeData)
    assert records[0].dt == BASE_TIME + datetime.timedelta(seconds=32)
    assert records[0].count_rate == pytest.approx(12.5)
    assert records[0].dose_rate == pytest.approx(2e-5)
    assert "code=20 mask=0x03 flags=0x1140 payload_bytes=10 record_bytes=17" in caplog.text
    assert "stop_reason=complete" in caplog.text


@pytest.mark.parametrize("code,mask", [(0, 0), (21, 3), (9, 12), (10, 12)])
def test_supported_event_masks_preserve_record_alignment(protocol, code, mask):
    fixed = struct.pack("<BBBiBBH", 1, 0, 7, 50, code, mask, 0x1242)
    body = b"" if mask == 0 else struct.pack("<fH", 0.0001, 103)
    records = protocol.decode_data_buf(
        _real_time_record(0) + fixed + body + _real_time_record(2, count_rate=17),
        BASE_TIME,
    )
    assert len(records) == 2
    assert all(isinstance(record, protocol.RealTimeData) for record in records)
    assert records[-1].count_rate == pytest.approx(17)


@pytest.mark.parametrize(
    "mask,body_length",
    [(mask,cut) for mask,size in ((0,4),(3,10),(12,10)) for cut in range(size)],
)
def test_truncated_event_body_retains_only_prior_records(protocol, caplog, mask, body_length):
    header = struct.pack("<BBBi", 1, 0, 7, 50)
    body = struct.pack("<BBH", 20, mask, 0x1140)
    if mask:
        body += struct.pack("<fH", 20.05, 49)
    with caplog.at_level("DEBUG", logger=protocol.__name__):
        records = protocol.decode_data_buf(
            _real_time_record(0) + header + body[:body_length], BASE_TIME
        )
    assert len(records) == 1
    assert records[0].count_rate == pytest.approx(10.5)
    assert "incomplete_record(eid=0,gid=7" in caplog.text


@pytest.mark.parametrize("mask", [1, 2, 4, 8, 15, 16, 255])
def test_unknown_event_mask_stops_before_apparent_following_record(protocol, caplog, mask):
    # A plausible next header cannot make an unverified Event length safe.
    event = struct.pack("<BBBiBBH", 1, 0, 7, 50, 20, mask, 0x1140)
    with caplog.at_level("DEBUG", logger=protocol.__name__):
        records = protocol.decode_data_buf(
            _real_time_record(0) + event + _real_time_record(2, count_rate=17),
            BASE_TIME,
        )
    assert len(records) == 1
    assert records[0].count_rate == pytest.approx(10.5)
    assert "unsupported_event_mask(event=20" in caplog.text
    assert "payload_bytes=unknown outcome=unsupported_mask" in caplog.text


def test_decode_stops_on_sequence_jump(protocol):
    data = _real_time_record(0) + _rare_data_record(5)  # expected seq 1, got 5
    records = protocol.decode_data_buf(data, BASE_TIME)
    assert len(records) == 1


def test_decode_stops_on_unknown_record_type(protocol):
    unknown = struct.pack("<BBBi", 0, 0, 99, 0) + b"\x00" * 16
    records = protocol.decode_data_buf(unknown, BASE_TIME)
    assert records == []


def test_decode_truncated_record_stops_cleanly(protocol):
    data = _real_time_record(0) + _real_time_record(1)[:10]
    records = protocol.decode_data_buf(data, BASE_TIME)
    assert len(records) == 1


def test_decode_empty_buffer(protocol):
    assert protocol.decode_data_buf(b"", BASE_TIME) == []


# ── Sensor value extraction ───────────────────────────────────────────────────


def test_extract_sensor_values_converts_units(protocol):
    records = protocol.decode_data_buf(
        _real_time_record(0) + _rare_data_record(1), BASE_TIME
    )
    data = protocol.extract_sensor_values(records)
    # R/h → µSv/h and R → µSv are both ×10 000
    assert data.dose_rate == pytest.approx(1.23, rel=1e-4)
    assert data.count_rate == pytest.approx(10.5)
    assert data.accumulated_dose == pytest.approx(10.0)
    assert data.battery == pytest.approx(87.0)
    assert data.temperature == pytest.approx(25.5)


def test_extract_sensor_values_empty(protocol):
    data = protocol.extract_sensor_values([])
    assert data.dose_rate is None
    assert data.count_rate is None
    assert data.accumulated_dose is None
    assert data.battery is None
    assert data.temperature is None
    assert data.measurement_time is None
    assert data.measurement_type is None
    assert data.measurement_flags is None


def test_extract_sensor_values_uses_most_recent(protocol):
    records = protocol.decode_data_buf(
        _real_time_record(0, dose_rate=1e-4) + _real_time_record(1, dose_rate=2e-4),
        BASE_TIME,
    )
    data = protocol.extract_sensor_values(records)
    assert data.dose_rate == pytest.approx(2.0, rel=1e-4)


def test_extract_pairs_rates_from_newest_timestamp_not_arrival_order(protocol):
    # A buffered DB record can follow a newer live reading in the same response.
    # Mixing its dose with the live count would also corrupt derived hardness.
    live = protocol.RealTimeData(
        dt=BASE_TIME + datetime.timedelta(seconds=10),
        count_rate=12, count_rate_err=1, dose_rate=0.0002, dose_rate_err=1,
        flags=0x4000,
    )
    history = protocol.DoseRateDB(
        dt=BASE_TIME, count=60, count_rate=6, dose_rate=0.0001, dose_rate_err=1,
        flags=0x2000,
    )
    data = protocol.extract_sensor_values([live, history])
    assert data.count_rate == 12
    assert data.dose_rate == 2
    assert data.measurement_time == live.dt
    assert data.measurement_type == "RealTimeData"
    assert data.measurement_flags == 0x4000


@pytest.mark.parametrize("kind", ["RawData", "DoseRateDB", "RealTimeData"])
def test_extract_valid_zero_replaces_previous_rates(protocol, kind):
    previous = protocol.RawData(BASE_TIME, count_rate=12, dose_rate=0.0002)
    common = dict(dt=BASE_TIME + datetime.timedelta(seconds=1), count_rate=0, dose_rate=0)
    if kind == "RealTimeData":
        latest = protocol.RealTimeData(**common, count_rate_err=0, dose_rate_err=0)
    elif kind == "DoseRateDB":
        latest = protocol.DoseRateDB(**common, count=0, dose_rate_err=0)
    else:
        latest = protocol.RawData(**common)
    data = protocol.extract_sensor_values([previous, latest])
    assert data.dose_rate == 0
    assert data.count_rate == 0
    assert data.measurement_time == latest.dt
    assert data.measurement_type == kind


def test_extract_live_pair_wins_equal_timestamp_in_either_arrival_order(protocol):
    raw = protocol.RawData(BASE_TIME, count_rate=6, dose_rate=0.0001)
    live = protocol.RealTimeData(BASE_TIME, 12, 1, 0.0002, 1)
    for records in ([raw, live], [live, raw]):
        data = protocol.extract_sensor_values(records)
        assert data.count_rate == 12
        assert data.dose_rate == 2
        assert data.measurement_type == "RealTimeData"


def test_extract_rejects_invalid_latest_pair_without_changing_provenance(protocol):
    valid = protocol.RawData(BASE_TIME, count_rate=6, dose_rate=0.0001)
    invalid = protocol.RawData(BASE_TIME + datetime.timedelta(seconds=1), 20, float("nan"))
    data = protocol.extract_sensor_values([valid, invalid])
    assert data.count_rate == 6
    assert data.dose_rate == 1
    assert data.measurement_time == valid.dt
    assert data.measurement_type == "RawData"


# ── Settings decoding ─────────────────────────────────────────────────────────


def test_decode_settings_full(protocol):
    values = [1, 0, 1, 0, 7, 2, 1, 100, 1000, 50000, 100000, 300, 1200]
    settings = protocol.decode_settings(values)
    assert settings.sound_on is True
    assert settings.vibro_on is False
    assert settings.display_on is True
    assert settings.display_backlight_on is False
    assert settings.display_brightness == 7
    assert settings.display_off_time == 2
    assert settings.display_direction == 1
    assert settings.dr_alarm_level1 == 100
    assert settings.dr_alarm_level2 == 1000
    assert settings.ds_alarm_level1 == 50000
    assert settings.ds_alarm_level2 == 100000
    assert settings.cr_alarm_level1 == 300
    assert settings.cr_alarm_level2 == 1200


def test_decode_settings_with_invalid_registers(protocol):
    settings = protocol.decode_settings([None] * 13)
    assert settings.sound_on is None
    assert settings.dr_alarm_level1 is None


# ── Identity decoders ─────────────────────────────────────────────────────────


def test_decode_serial_number(protocol):
    assert protocol.decode_serial_number(b"RC-103-012345\x00") == "RC-103-012345"


def test_parse_firmware_version(protocol):
    data = (
        struct.pack("<HH", 1, 4)        # boot 4.1
        + bytes([3]) + b"abc"           # boot date
        + struct.pack("<HH", 8, 4)      # target 4.8
        + bytes([3]) + b"def"           # target date
    )
    assert protocol.parse_firmware_version(data) == "4.8"


def test_parse_firmware_version_truncated(protocol):
    assert protocol.parse_firmware_version(b"") == "unknown"
    assert protocol.parse_firmware_version(struct.pack("<HH", 1, 4)) == "unknown"


# ── Record validation (corrupt-data rejection) ────────────────────────────────


def test_extract_skips_nonfinite_dose_rate(protocol):
    good = _real_time_record(0, dose_rate=1e-4)
    bad = struct.pack("<BBBi", 1, 0, 0, 0) + struct.pack(
        "<ffHHHB", 10.5, float("nan"), 15, 20, 0, 0
    )
    data = protocol.extract_sensor_values(protocol.decode_data_buf(good + bad, BASE_TIME))
    # The corrupt record must not overwrite the good reading
    assert data.dose_rate == pytest.approx(1.0, rel=1e-4)


def test_extract_skips_negative_dose_rate(protocol):
    bad = struct.pack("<BBBi", 0, 0, 0, 0) + struct.pack(
        "<ffHHHB", 10.5, -5.0, 15, 20, 0, 0
    )
    data = protocol.extract_sensor_values(protocol.decode_data_buf(bad, BASE_TIME))
    assert data.dose_rate is None


def test_extract_skips_implausible_rare_data(protocol):
    # charge_level far above 100% → record rejected entirely
    header = struct.pack("<BBBi", 0, 0, 3, 0)
    body = struct.pack("<IfHHH", 600, 0.001, 4550, 65000, 0)  # charge=650%
    data = protocol.extract_sensor_values(
        protocol.decode_data_buf(header + body, BASE_TIME)
    )
    assert data.battery is None
    assert data.accumulated_dose is None


# ── SpikeFilter ───────────────────────────────────────────────────────────────


def test_spike_filter_passes_normal_values(protocol):
    f = protocol.SpikeFilter(factor=50.0, pass_below=5.0)
    assert f.filter(0.15) == 0.15
    assert f.filter(0.18) == 0.18
    assert f.filter(0.12) == 0.12
    assert f.last_suppressed is None


def test_spike_filter_passes_small_absolute_values(protocol):
    f = protocol.SpikeFilter(factor=50.0, pass_below=5.0)
    assert f.filter(0.01) == 0.01
    # 400× jump but still ≤ pass_below → passes
    assert f.filter(4.0) == 4.0


def test_spike_filter_suppresses_single_outlier(protocol):
    f = protocol.SpikeFilter(factor=50.0, pass_below=5.0)
    assert f.filter(0.15) == 0.15
    assert f.filter(40000.0) is None          # corrupt spike held back
    assert f.last_suppressed == 40000.0
    assert f.filter(0.16) == 0.16             # back to normal → spike discarded
    assert f.last_suppressed is None


def test_spike_filter_confirms_sustained_event(protocol):
    f = protocol.SpikeFilter(factor=50.0, pass_below=5.0)
    assert f.filter(0.15) == 0.15
    assert f.filter(500.0) is None            # first high sample held
    assert f.filter(520.0) == 520.0           # consistent second sample → real
    assert f.filter(510.0) == 510.0           # subsequent samples flow through


def test_spike_filter_rejects_inconsistent_spikes(protocol):
    f = protocol.SpikeFilter(factor=50.0, pass_below=5.0)
    assert f.filter(0.15) == 0.15
    assert f.filter(40000.0) is None          # garbage
    assert f.filter(3e9) is None              # different garbage — not confirmation
    assert f.filter(0.15) == 0.15


def test_spike_filter_rejects_nonfinite(protocol):
    f = protocol.SpikeFilter()
    assert f.filter(float("nan")) is None
    assert f.filter(float("inf")) is None
    assert f.filter(-1.0) is None
    assert f.filter(0.2) == 0.2


def test_spike_filter_none_passthrough(protocol):
    f = protocol.SpikeFilter()
    assert f.filter(None) is None
    assert f.last_suppressed is None


def test_spike_filter_first_reading_accepted(protocol):
    # No baseline yet — first reading is always accepted (whatever it is)
    f = protocol.SpikeFilter(factor=50.0, pass_below=5.0)
    assert f.filter(120.0) == 120.0


# ── Hardness ──────────────────────────────────────────────────────────────────


def test_compute_hardness_matches_app_formula(protocol):
    # 0.15 µSv/h = 15 µR/h at 10 cps → hardness 1.5
    assert protocol.compute_hardness(0.15, 10.0) == pytest.approx(1.5)


def test_compute_hardness_undefined_without_counts(protocol):
    assert protocol.compute_hardness(0.15, 0.0) is None
    assert protocol.compute_hardness(0.15, None) is None
    assert protocol.compute_hardness(None, 10.0) is None


def test_compute_hardness_zero_dose_rate(protocol):
    assert protocol.compute_hardness(0.0, 10.0) == 0.0


# ── Device-health diagnostics ─────────────────────────────────────────────────


def test_diagnostic_batch_decodes_hardware_values(protocol):
    # Values observed on RC-103 FW 4.14: VBIAS 26963 mV, MCU temp raw 2971
    # (centi-°C → 29.71 °C), Vref 2093 mV.
    payload = struct.pack("<IIII", 0b111, 26963, 2971, 2093)
    values = protocol.parse_vsfr_batch_response(payload, protocol.DIAGNOSTIC_VSFR_IDS)
    diag = protocol.decode_diagnostics(values)
    assert diag.sipm_bias_mv == 26963
    assert diag.mcu_temperature == pytest.approx(29.71)
    assert diag.mcu_vref_mv == 2093


def test_diagnostic_batch_rejected_registers_are_none(protocol):
    # Device rejects everything except VBIAS (bit 0)
    payload = struct.pack("<II", 0b001, 26963)
    values = protocol.parse_vsfr_batch_response(payload, protocol.DIAGNOSTIC_VSFR_IDS)
    diag = protocol.decode_diagnostics(values)
    assert diag.sipm_bias_mv == 26963
    assert diag.mcu_temperature is None
    assert diag.mcu_vref_mv is None


def test_signed_int16_register_format(protocol):
    # ACC registers (excluded from the health batch — firmware rejects them
    # over BLE) keep their signed-int16 format in the table: -512 must
    # decode as -512, not 65024.
    raw = struct.unpack("<I", struct.pack("<hxx", -512))[0]
    payload = struct.pack("<II", 0b1, raw)
    values = protocol.parse_vsfr_batch_response(payload, [protocol.VSFR.ACC_X])
    assert values == [-512]


# ── SFR directory decoder ─────────────────────────────────────────────────────


def test_decode_sfr_file_plain_ascii(protocol):
    data = b"0x0500 1 int unsigned DEVICE_CTRL\n0x8024 4 float TEMP_degC\x00\x00"
    text = protocol.decode_sfr_file(data)
    assert text.splitlines() == [
        "0x0500 1 int unsigned DEVICE_CTRL",
        "0x8024 4 float TEMP_degC",
    ]


def test_decode_sfr_file_tolerates_truncated_bytes(protocol):
    # BT-proxy truncation can cut mid-character; non-ASCII bytes must not raise
    data = b"0x0500 1 int unsigned DEVICE\xff"
    text = protocol.decode_sfr_file(data)
    assert text.startswith("0x0500 1 int unsigned DEVICE")


def test_decode_sfr_file_empty(protocol):
    assert protocol.decode_sfr_file(b"") == ""
    assert protocol.decode_sfr_file(b"\x00\x00") == ""


# ── Gamma spectrum ────────────────────────────────────────────────────────────


def _spectrum_header(duration=600, a0=-5.0, a1=2.5, a2=0.001):
    return struct.pack("<Ifff", duration, a0, a1, a2)


def test_decode_spectrum_v0(protocol):
    counts = [102, 20, 0, 5] + [0] * 1019 + [73]
    data = _spectrum_header() + struct.pack("<1024I", *counts)
    s = protocol.decode_spectrum(data, 0)
    assert s.duration_s == 600
    assert s.a0 == pytest.approx(-5.0)
    assert s.a1 == pytest.approx(2.5)
    assert s.a2 == pytest.approx(0.001)
    assert s.counts == counts
    assert s.truncated is False


# Manually encoded wire vector, independent of decoder implementation. The
# maintained decoder at Am6er/BecqMoni commit 11c4235f060873b910d7e5f36275e933f21939da
# defines vlen=5 as absolute uint32 in BecquerelMonitor/RadiaCodeIn.cs. This is a synthetic
# complete 1024-channel payload, not a claimed hardware capture:
#   2 zeros; absolute 200; deltas +5, -10, +1000, +65536; absolute 0; 1016 zeros.
_SPECTRUM_V1_BODY = bytes.fromhex(
    "20 00 11 00 c8 22 00 05 f6 13 00 e8 03 "
    "14 00 00 00 01 15 00 00 00 00 00 80 3f"
)
_SPECTRUM_V1_COUNTS = [0, 0, 200, 205, 195, 1195, 66731, 0] + [0] * 1016


def test_decode_spectrum_v1_all_encodings(protocol):
    data = _spectrum_header() + _SPECTRUM_V1_BODY
    s = protocol.decode_spectrum(data, 1)
    assert s.counts == _SPECTRUM_V1_COUNTS
    assert s.truncated is False


@pytest.mark.parametrize("vlen", range(6))
@pytest.mark.parametrize("position", ["leading", "interspersed", "trailing"])
def test_decode_spectrum_zero_count_groups_are_noops(protocol, vlen, position):
    # A no-op between an absolute reading and a delta must retain its base.
    groups = [bytes.fromhex("11 00 2a"), bytes.fromhex("12 00 01"), bytes.fromhex("e0 3f")]
    noop = struct.pack("<H", vlen)  # zero count, supported value encoding
    index = {"leading": 0, "interspersed": 1, "trailing": 3}[position]
    groups.insert(index, noop)
    data = _spectrum_header() + b"".join(groups)
    version, spectrum = protocol.detect_spectrum_format(data)
    assert version == 1
    assert spectrum.counts == [42, 43] + [0] * 1022
    assert not spectrum.truncated


def test_decode_spectrum_only_zero_count_groups_is_incomplete(protocol):
    # All six supported no-op headers consume bytes but produce no channels.
    data = _spectrum_header() + struct.pack("<6H", *range(6))
    spectrum = protocol.decode_spectrum(data, 1)
    assert spectrum.counts == []
    assert spectrum.truncated
    with pytest.raises(ValueError, match="No complete supported spectrum encoding"):
        protocol.detect_spectrum_format(data)


@pytest.mark.parametrize("vlen", range(6, 16))
@pytest.mark.parametrize("position", ["leading", "trailing"])
def test_zero_count_group_still_rejects_unknown_encoding(protocol, vlen, position):
    unknown = struct.pack("<H", vlen)
    body = unknown + _SPECTRUM_V1_BODY if position == "leading" else _SPECTRUM_V1_BODY + unknown
    with pytest.raises(ValueError, match=f"vlen={vlen}"):
        protocol.decode_spectrum(_spectrum_header() + body, 1)


def test_zero_count_groups_do_not_hide_extra_channels(protocol):
    body = bytes.fromhex("00 00 00 40 05 00 11 00 2a")
    with pytest.raises(ValueError, match="more than 1024"):
        protocol.decode_spectrum(_spectrum_header() + body, 1)


def test_partial_zero_count_group_header_is_incomplete(protocol):
    data = _spectrum_header() + bytes.fromhex("11 00 2a 00")
    spectrum = protocol.decode_spectrum(data, 1)
    assert spectrum.counts == [42]
    assert spectrum.truncated
    with pytest.raises(ValueError, match="No complete supported spectrum encoding"):
        protocol.detect_spectrum_format(data)


def test_captured_spectrum_prefix_with_synthetic_remainder(protocol):
    # Exact first 32 payload bytes from a fully framed 103G/FW 4.14 transfer.
    # The full captured payload was not logged. Everything appended below is
    # synthetic, completing the partial delta group and adding zero channels.
    prefix = bytes.fromhex(
        "74190000a6958d40db03184034f5b43900000000510011081e7df44201464108"
    )
    assert len(prefix) == 32
    leading_counts = [17, 8, 30, 125, 244, 314, 379, 387]
    partial = protocol.decode_spectrum(prefix, 1)
    assert partial.counts == leading_counts
    assert partial.truncated

    remainder = b"\x00" * 17 + struct.pack("<H", 999 << 4)
    version, spectrum = protocol.detect_spectrum_format(prefix + remainder)
    assert version == 1
    assert spectrum.duration_s == 6516
    assert spectrum.a0 == pytest.approx(4.424517631530762)
    assert spectrum.a1 == pytest.approx(2.3752353191375732)
    assert spectrum.a2 == pytest.approx(0.0003451496595516801)
    assert spectrum.counts == leading_counts + [387] * 17 + [0] * 999
    assert not spectrum.truncated


def test_absent_format_uses_uncompressed_1024_channel_payload(protocol):
    # A perfectly valid raw count of 102 has low nibble 6. Guessing compressed
    # format 1 interprets that as the unsupported vlen=6 reported in issue #21.
    counts = [102] + [0] * 1023
    data = _spectrum_header() + struct.pack("<1024I", *counts)
    version = protocol.parse_spec_format_version("SerialNumber=RC-103G-000001")
    s = protocol.decode_spectrum(data, version)
    assert s.counts == counts
    assert not s.truncated
    with pytest.raises(ValueError, match="vlen=6"):
        protocol.decode_spectrum(data, 1)


def test_decode_spectrum_v1_truncated_keeps_leading_channels(protocol):
    g_u8 = struct.pack("<H", (1 << 4) | 1) + struct.pack("<B", 42)
    # Second group claims 3 int16 deltas but only 1 is present
    g_cut = struct.pack("<H", (3 << 4) | 3) + struct.pack("<h", 7)
    s = protocol.decode_spectrum(_spectrum_header() + g_u8 + g_cut, 1)
    assert s.counts == [42, 49]
    assert s.truncated is True


@pytest.mark.parametrize("format_version", [0, 1])
def test_decode_spectrum_every_byte_cut_is_flagged(protocol, format_version):
    if format_version == 0:
        expected = [102, 20, 0, 5] + [0] * 1019 + [73]
        data = _spectrum_header() + struct.pack("<1024I", *expected)
    else:
        expected = _SPECTRUM_V1_COUNTS
        data = _spectrum_header() + _SPECTRUM_V1_BODY
    # Includes cuts at complete channel/group boundaries, which have no leftover
    # bytes but are still incomplete spectra. A partial value is never appended.
    for cut in range(16, len(data)):
        s = protocol.decode_spectrum(data[:cut], format_version)
        assert s.truncated, f"unflagged truncation at byte {cut}"
        assert s.counts == expected[:len(s.counts)]


def test_decode_spectrum_signed_deltas_and_uint32_limit(protocol):
    # Signed 24-bit extrema, zeros resetting the delta base, absolute uint8
    # values, and large absolute uint32 values that must not be treated as deltas.
    body = bytes.fromhex(
        "13 00 ff 7f 24 00 ff ff 7f 00 00 80 20 00 "
        "11 00 ff 12 00 80 13 00 81 ff 25 00 ff ff ff 7f fe ff ff ff "
        "12 00 01 50 3f"
    )
    expected = [32767, 8421374, 32766, 0, 0, 255, 127, 0,
                2147483647, 4294967294, 4294967295] + [0] * 1013
    s = protocol.decode_spectrum(_spectrum_header() + body, 1)
    assert s.counts == expected
    assert not s.truncated


@pytest.mark.parametrize("vlen,value_bytes", [
    (2, bytes.fromhex("01 ff")),
    (3, bytes.fromhex("01 00 ff ff")),
    (4, bytes.fromhex("01 00 00 ff ff ff")),
])
def test_decode_spectrum_signed_delta_wrap_matches_uint32(protocol, vlen, value_bytes):
    # Start at UINT32_MAX, +1 wraps to 0; -1 wraps back. The next group must
    # start immediately after the vlen4 values, without a padding skip.
    body = bytes.fromhex("15 00 ff ff ff ff")
    body += struct.pack("<H", (2 << 4) | vlen) + value_bytes
    body += bytes.fromhex("d0 3f")  # 1021 zero channels
    spectrum = protocol.decode_spectrum(_spectrum_header() + body, 1)
    assert spectrum.counts == [0xFFFFFFFF, 0, 0xFFFFFFFF] + [0] * 1021
    assert not spectrum.truncated


def test_decode_spectrum_vlen5_is_absolute_after_nonzero_count(protocol):
    body = bytes.fromhex("11 00 64 15 00 ff ff ff ff e0 3f")
    spectrum = protocol.decode_spectrum(_spectrum_header() + body, 1)
    assert spectrum.counts == [100, 0xFFFFFFFF] + [0] * 1022
    assert not spectrum.truncated


@pytest.mark.parametrize("vlen", range(6, 16))
def test_decode_spectrum_unknown_encoding_raises(protocol, vlen):
    # Leading valid channels must not turn a malformed payload into success.
    body = bytes.fromhex("11 00 2a") + bytes([0x10 | vlen, 0])
    with pytest.raises(ValueError, match=f"vlen={vlen}"):
        protocol.decode_spectrum(_spectrum_header() + body, 1)


@pytest.mark.parametrize("body,message", [
    (bytes.fromhex("10 40"), "more than 1024"),
    (bytes.fromhex("00 20 10 20"), "more than 1024"),
    (bytes.fromhex("00 40 01"), "trailing data"),
])
def test_decode_spectrum_malformed_compressed_payload_raises(protocol, body, message):
    with pytest.raises(ValueError, match=message):
        protocol.decode_spectrum(_spectrum_header() + body, 1)


def test_decode_spectrum_too_many_raw_channels_raises(protocol):
    with pytest.raises(ValueError, match="more than 1024"):
        protocol.decode_spectrum(_spectrum_header() + b"\x00" * 4100, 0)


@pytest.mark.parametrize("format_version", [-1, 2, 99])
def test_decode_spectrum_unknown_format_raises(protocol, format_version):
    with pytest.raises(ValueError, match="format version"):
        protocol.decode_spectrum(_spectrum_header() + _SPECTRUM_V1_BODY, format_version)


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_decode_spectrum_nonfinite_calibration_raises(protocol, value):
    with pytest.raises(ValueError, match="must be finite"):
        protocol.decode_spectrum(_spectrum_header(a1=value) + _SPECTRUM_V1_BODY, 1)


def test_decode_spectrum_header_too_short_raises(protocol):
    with pytest.raises(ValueError):
        protocol.decode_spectrum(b"\x00\x01", 1)


def test_detect_spectrum_uncompressed_without_configuration(protocol):
    counts = [102] + [0] * 1023
    data = _spectrum_header() + struct.pack("<1024I", *counts)
    version, spectrum = protocol.detect_spectrum_format(data)
    assert version == 0
    assert spectrum.counts == counts
    assert not spectrum.truncated


def test_detect_spectrum_compressed_without_configuration(protocol):
    version, spectrum = protocol.detect_spectrum_format(_spectrum_header() + _SPECTRUM_V1_BODY)
    assert version == 1
    assert spectrum.counts == _SPECTRUM_V1_COUNTS
    assert not spectrum.truncated


def test_detect_spectrum_rejects_ambiguous_raw_length(protocol):
    # A compressed spectrum can be exactly the raw payload size: 1023 uint32
    # values plus one zero channel. Both decoders consume all 4096 body bytes
    # and produce 1024 channels, so choosing by length silently guesses.
    body = bytes.fromhex("f5 3f") + struct.pack("<1023I", *([100] * 1023))
    body += bytes.fromhex("10 00")
    assert len(body) == 4096
    assert not protocol.decode_spectrum(_spectrum_header() + body, 0).truncated
    assert not protocol.decode_spectrum(_spectrum_header() + body, 1).truncated
    with pytest.raises(ValueError, match="Ambiguous spectrum encoding"):
        protocol.detect_spectrum_format(_spectrum_header() + body)


def test_detect_spectrum_every_byte_cut_rejects_incomplete_payload(protocol):
    data = _spectrum_header() + _SPECTRUM_V1_BODY
    for cut in range(len(data)):
        with pytest.raises(ValueError, match="No complete supported spectrum encoding"):
            protocol.detect_spectrum_format(data[:cut])


@pytest.mark.parametrize("data", [
    _spectrum_header() + bytes.fromhex("00 40 ff"),  # complete channels, trailing byte
    _spectrum_header() + bytes.fromhex("00 00"),  # legal no-op, no channels supplied
    _spectrum_header() + bytes.fromhex("16 00"),  # unsupported encoding
    _spectrum_header(a1=float("nan")) + _SPECTRUM_V1_BODY,
])
def test_detect_spectrum_rejects_incomplete_or_invalid_payload(protocol, data):
    with pytest.raises(ValueError, match="No complete supported spectrum encoding"):
        protocol.detect_spectrum_format(data)


def test_channel_to_kev(protocol):
    # E(ch) = a0 + a1*ch + a2*ch^2
    assert protocol.channel_to_kev(0, -5.0, 2.5, 0.001) == pytest.approx(-5.0)
    assert protocol.channel_to_kev(100, -5.0, 2.5, 0.001) == pytest.approx(255.0)


def test_parse_spec_format_version(protocol):
    assert protocol.parse_spec_format_version("Foo=1\nSpecFormatVersion=1\nBar=2") == 1
    assert protocol.parse_spec_format_version("SpecFormatVersion=0") == 0
    assert protocol.parse_spec_format_version(" SpecFormatVersion = 1\r\n") == 1
    # Absent or unparsable → upstream default 0; don't guess from firmware.
    assert protocol.parse_spec_format_version("NoSuchKey=5") == 0
    assert protocol.parse_spec_format_version("SpecFormatVersion=abc") == 0
    assert protocol.parse_spec_format_version("SpecFormatVersion=") == 0
    assert protocol.parse_spec_format_version("SpecFormatVersionHistory=1") == 0
    # Preserve an explicit unknown version so decode_spectrum rejects it clearly.
    assert protocol.parse_spec_format_version("SpecFormatVersion=2") == 2
