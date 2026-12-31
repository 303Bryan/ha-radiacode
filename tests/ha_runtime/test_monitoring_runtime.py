"""Real Home Assistant scheduler and state writes with controlled BLE input."""

import asyncio
import logging
from dataclasses import replace
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

pytest.importorskip("homeassistant")
pytest_asyncio = pytest.importorskip("pytest_asyncio")

from homeassistant.components import bluetooth
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.entity_platform import EntityPlatform

from custom_components.radiacode import binary_sensor, sensor
from custom_components.radiacode.const import build_device_info
from test_coordinator_runtime import runtime  # noqa: F401


@pytest_asyncio.fixture
async def monitoring(runtime):
    hass, coordinator, client, dose, _ = runtime
    coordinator._schedule_maintenance = lambda: None
    client.connection_route = {}
    hass.data["radiacode"] = {coordinator.config_entry.entry_id: coordinator}
    created = []
    await sensor.async_setup_entry(hass, coordinator.config_entry, created.extend)
    entities = {}
    try:
        for entity in created:
            key = entity.unique_id.removeprefix(coordinator.address + "-")
            if key not in {"monitoring_status", "accumulated_dose_urem", "dose_rate_urem_h", "count_rate_cpm"}:
                continue
            entity.entity_id = "sensor.test_" + key
            entity.add_to_platform_start(hass, dose.platform, None)
            await entity.add_to_platform_finish()
            entities[key] = entity
        assert len(entities) == 4
        yield hass, coordinator, client, entities
    finally:
        for entity in entities.values():
            await entity.async_remove(force_remove=True)


@pytest.mark.parametrize("name, expected", [
    ("RC-101", "Radiacode 101"),
    ("RC-102-000123", "Radiacode 102"),
    ("RadiaCode-103#RC-103-000123", "Radiacode 103"),
    ("RadiaCode-103G#RC-103G-000123", "Radiacode 103G"),
    ("RC-103G-000123", "Radiacode 103G"),
    ("Radiacode-103g", "Radiacode 103G"),
    ("Radiacode 110", "Radiacode 110"),
])
def test_public_model_label_keeps_device_name_and_identity(name, expected):
    address = "AA:BB:CC:DD:EE:FF"
    info = build_device_info(address, name)
    fields = info.as_dict() if hasattr(info, "as_dict") else info
    assert fields["model"] == expected
    assert fields["manufacturer"] == "Radiacode"
    assert fields["name"] == name
    assert fields["identifiers"] == {("radiacode", address)}
    assert fields["connections"] == {(dr.CONNECTION_BLUETOOTH, address)}


@pytest.mark.parametrize("name", ["RC-103X", "RC-1030-123", "Office 103", "AA:BB:CC:DD:EE:FF"])
def test_unrecognized_names_do_not_supply_a_model(name):
    info = build_device_info("AA:BB:CC:DD:EE:FF", name)
    fields = info.as_dict() if hasattr(info, "as_dict") else info
    assert "model" not in fields


@pytest.mark.asyncio
@pytest.mark.parametrize("serial, expected", [
    ("RC-103-000123", "Radiacode 103"),
    ("RC-103G-000123", "Radiacode 103G"),
    ("RC-103X-000123", "RadiaCode"),
])
async def test_upgrade_updates_only_known_models_in_place(runtime, monkeypatch, serial, expected):
    hass, coordinator, client, _, _ = runtime
    entry = coordinator.config_entry
    monkeypatch.setattr(
        hass.config_entries, "async_get_entry",
        lambda entry_id: entry if entry_id == entry.entry_id else None,
    )
    devices = dr.async_get(hass)
    identifiers = {("radiacode", coordinator.address)}
    connections = {(dr.CONNECTION_BLUETOOTH, coordinator.address)}
    before = devices.async_get_or_create(
        config_entry_id=entry.entry_id, identifiers=identifiers, connections=connections,
        name="Office", manufacturer="Radiacode", model="RadiaCode",
    )
    devices.async_update_device(before.id, name_by_user="My detector")
    coordinator._serial_number = None
    client.get_serial_number.return_value = serial
    client.get_firmware_version.return_value = "5.0"
    await coordinator._fetch_device_identity()
    # A second platform may register the same manually named detector later.
    info = build_device_info(coordinator.address, "Office")
    fields = info.as_dict() if hasattr(info, "as_dict") else info
    device = devices.async_get_or_create(config_entry_id=entry.entry_id, **fields)
    assert device.id == before.id
    assert device.model == expected
    assert device.manufacturer == "Radiacode"
    assert device.name == "Office" and device.name_by_user == "My detector"
    assert device.serial_number == serial and device.sw_version == "5.0"
    assert device.identifiers == identifiers and device.connections == connections


@pytest.mark.asyncio
@pytest.mark.parametrize("previous", ["new", "enabled", "disabled"])
async def test_ble_connected_registry_defaults_and_upgrades(runtime, monkeypatch, previous):
    """Let HA register the legacy sensor, including with a user-assigned entity ID."""
    hass, c, client, _, _ = runtime
    entry = c.config_entry
    hass.data["radiacode"] = {entry.entry_id: c}
    client.connection_route = {}
    # Resolve the fixture's config entry without starting or saving an integration.
    monkeypatch.setattr(
        hass.config_entries, "async_get_entry",
        lambda entry_id: entry if entry_id == entry.entry_id else None,
    )
    registry = er.async_get(hass)
    devices = dr.async_get(hass)
    uid = f"{c.address}-connectivity"
    disabled_by = er.RegistryEntryDisabler
    if previous != "new":
        old_device = devices.async_get_or_create(
            config_entry_id=entry.entry_id,
            identifiers={("radiacode", c.address)},
            connections={(dr.CONNECTION_BLUETOOTH, c.address)},
            manufacturer="303Bryan",
        )
        registry.async_get_or_create(
            "binary_sensor", "radiacode", uid, config_entry=entry,
            device_id=old_device.id,
            suggested_object_id="custom_link",
            disabled_by=disabled_by.USER if previous == "disabled" else None,
        )

    platform = EntityPlatform(
        hass=hass, logger=logging.getLogger(__name__), domain="binary_sensor",
        platform_name="radiacode", platform=None,
        scan_interval=timedelta(seconds=30), entity_namespace=None,
    )
    platform.config_entry = entry
    created = []
    await binary_sensor.async_setup_entry(hass, entry, created.extend)
    try:
        await platform.async_add_entities(created)
        entity_id = registry.async_get_entity_id("binary_sensor", "radiacode", uid)
        assert entity_id is not None
        device = devices.async_get(registry.async_get(entity_id).device_id)
        assert device.manufacturer == "Radiacode"
        if previous != "new":
            assert device.id == old_device.id
            assert entity_id == "binary_sensor.custom_link"
        expected = {"new": disabled_by.INTEGRATION, "enabled": None, "disabled": disabled_by.USER}
        assert registry.async_get(entity_id).disabled_by == expected[previous]
        if previous == "enabled":
            assert hass.states.get(entity_id).state == "on"
            client.is_connected = False
            c.async_update_listeners()
            assert hass.states.get(entity_id).state == "off"
        else:
            assert hass.states.get(entity_id) is None
    finally:
        await platform.async_reset()


@pytest.mark.asyncio
async def test_discovery_is_optional_and_unregisters_once(runtime, monkeypatch):
    _, c, client, _, _ = runtime
    registration = Mock(side_effect=RuntimeError("BluetoothManager has not been set"))
    monkeypatch.setattr(bluetooth, "async_register_callback", registration)
    c.async_start_discovery()
    assert c._cancel_discovery is None
    c._schedule_maintenance = lambda: None
    await c.async_refresh()
    client.get_data.assert_awaited_once()
    registration.side_effect = None
    c.async_start_discovery()
    c.async_start_discovery()
    assert registration.call_count == 2
    await c.async_shutdown()
    await c.async_shutdown()
    registration.return_value.assert_called_once_with()


@pytest.mark.asyncio
async def test_advertisement_recovers_while_waiting_for_first_sample(monitoring, monkeypatch):
    hass, c, client, entities = monitoring
    assert entities["monitoring_status"].entity_registry_enabled_default
    status = entities["monitoring_status"].entity_id
    assert "last_poll_duration" not in hass.states.get(status).attributes
    assert "last_error" not in hass.states.get(status).attributes
    client.is_connected = False
    lookup = Mock(return_value=None)
    monkeypatch.setattr(bluetooth, "async_ble_device_from_address", lookup)
    registration = Mock()
    monkeypatch.setattr(bluetooth, "async_register_callback", registration)
    c.async_start_discovery()
    _, callback, matcher, mode = registration.call_args.args
    assert matcher == {"address": c.address, "connectable": True}
    assert mode == bluetooth.BluetoothScanningMode.PASSIVE
    await c.async_refresh()
    assert hass.states.get(status).state == "waiting_for_advertisement"
    assert hass.states.get(status).attributes["last_sample_at"] is None
    assert hass.states.get(status).attributes["ble_connected"] is False
    assert hass.states.get(status).attributes["last_error"] == c.last_error
    assert hass.states.get(status).attributes["connection_count"] == 0
    for address, connectable in [("other", True), (c.address, False)]:
        callback(SimpleNamespace(address=address, connectable=connectable), None)
    assert c._discovery_task is None

    async def connect(device):
        client.is_connected = True

    lookup.return_value = object()
    client.connect.side_effect = connect
    sample = client.get_data.return_value
    client.get_data.return_value = replace(sample, dose_rate=None, count_rate=None)
    info = SimpleNamespace(address=c.address, connectable=True)
    # A consecutive failure must publish the newly completed poll's duration.
    c._last_poll_duration = 1234.0
    for _ in range(20):
        callback(info, bluetooth.BluetoothChange.ADVERTISEMENT)
    await asyncio.wait_for(c._discovery_task, timeout=1)
    client.connect.assert_awaited_once_with(lookup.return_value)
    client.get_data.assert_awaited_once()
    assert not c.last_update_success
    assert hass.states.get(status).state == "waiting_for_measurement"
    attrs = hass.states.get(status).attributes
    assert attrs["ble_connected"] is True
    assert attrs["measurement_available"] is False
    assert attrs["connection_count"] == 1
    assert attrs["last_error"] == "Waiting for a fresh radiation measurement"
    assert attrs["last_poll_duration"] == round(c.last_poll_duration, 3)
    # HA skips consecutive failures, including a new route in the same state.
    client.connection_route = {"active_connection_source_name": "New proxy"}
    await c.async_refresh()
    assert hass.states.get(status).attributes["active_connection_source_name"] == "New proxy"
    client.get_data.return_value = sample
    await c.async_refresh()
    assert hass.states.get(status).state == "live"
    assert "last_error" not in hass.states.get(status).attributes
    last_sample = hass.states.get(status).attributes["last_sample_at"]
    assert last_sample.endswith("+00:00")
    completed = c._discovery_task
    callback(info, bluetooth.BluetoothChange.ADVERTISEMENT)
    assert c._discovery_task is completed
    await c.async_refresh()
    assert hass.states.get(status).state == "cached"
    assert hass.states.get(status).attributes["ble_connected"] is True
    assert hass.states.get(status).attributes["measurement_available"] is True
    assert hass.states.get(status).attributes["last_sample_at"] == last_sample
    c._last_fresh_monotonic -= c._freshness_grace
    c._cancel_measurement_expiry()
    c._expire_measurement()
    assert hass.states.get(status).state == "stale"
    assert hass.states.get(status).attributes["ble_connected"] is True
    assert hass.states.get(status).attributes["measurement_available"] is False

    async def disconnect():
        client.is_connected = False
        client.connection_route = {"active_connection_source_name": None}

    client.disconnect.side_effect = disconnect
    await c.async_user_disconnect()
    assert hass.states.get(status).state == "disabled"
    assert hass.states.get(status).attributes["ble_connected"] is False
    assert hass.states.get(status).attributes["active_connection_source_name"] is None
    assert hass.states.get(status).attributes["last_sample_at"] == last_sample


@pytest.mark.asyncio
async def test_optional_units_use_same_evidence_and_expire_with_sources(monitoring):
    hass, c, client, entities = monitoring
    sample = client.get_data.return_value
    sample = replace(sample, dose_rate_error_percent=31, count_rate_error_percent=51)
    client.get_data.return_value = sample

    def state(key):
        return hass.states.get(entities[key].entity_id)

    expected = {
        "count_rate_cpm": (720, "cpm", "measurement"),
        "dose_rate_urem_h": (12, "µrem/h", "measurement"),
        "accumulated_dose_urem": (125, "µrem", "total_increasing"),
    }
    await c.async_refresh()
    assert state("accumulated_dose_urem").state == "unavailable"
    client.get_data.return_value = replace(
        sample, accumulated_dose=1.25, accumulated_dose_time=sample.measurement_time,
        measurement_time=sample.measurement_time + timedelta(seconds=5),
    )
    await c.async_refresh()
    for key, (value, unit, kind) in expected.items():
        assert not entities[key].entity_registry_enabled_default
        assert float(state(key).state) == value
        assert state(key).attributes["unit_of_measurement"] == unit
        assert state(key).attributes["state_class"] == kind
    assert state("count_rate_cpm").attributes["uncertainty_percent"] == 51
    assert state("dose_rate_urem_h").attributes["uncertainty_percent"] == 31
    assert hass.states.get("sensor.test_detector_dose_rate").state == "0.12"
    client.get_data.return_value = replace(client.get_data.return_value, dose_rate=0, count_rate=0)
    await c.async_refresh()
    assert float(state("dose_rate_urem_h").state) == 12
    assert state("count_rate_cpm").attributes["using_cached_measurement"]
    # Age both observations together, as they arrived in the same poll.
    c._dose_observed -= c._freshness_grace
    c._last_fresh_monotonic -= c._freshness_grace
    c._cancel_measurement_expiry()
    c._expire_measurement()
    for key in expected:
        assert state(key).state == "unavailable"
    client.get_data.return_value = replace(
        sample, count_rate=0, dose_rate=0,
        measurement_time=sample.measurement_time + timedelta(seconds=70),
    )
    await c.async_refresh()
    assert float(state("count_rate_cpm").state) == 0
    assert float(state("dose_rate_urem_h").state) == 0
    assert state("accumulated_dose_urem").state == "unavailable"
