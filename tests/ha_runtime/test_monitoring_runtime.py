"""Real Home Assistant scheduler and state writes with controlled BLE input."""

import asyncio
from dataclasses import replace
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

pytest.importorskip("homeassistant")
pytest_asyncio = pytest.importorskip("pytest_asyncio")

from homeassistant.components import bluetooth
from custom_components.radiacode import sensor
from test_coordinator_runtime import runtime  # noqa: F401


@pytest_asyncio.fixture
async def monitoring(runtime):
    hass, coordinator, client, dose, _ = runtime
    coordinator._schedule_maintenance = lambda: None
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
    status = entities["monitoring_status"].entity_id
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
    for _ in range(20):
        callback(info, bluetooth.BluetoothChange.ADVERTISEMENT)
    await asyncio.wait_for(c._discovery_task, timeout=1)
    client.connect.assert_awaited_once_with(lookup.return_value)
    client.get_data.assert_awaited_once()
    assert not c.last_update_success
    assert hass.states.get(status).state == "waiting_for_measurement"
    client.get_data.return_value = sample
    await c.async_refresh()
    assert hass.states.get(status).state == "live"
    last_sample = hass.states.get(status).attributes["last_sample_at"]
    assert last_sample.endswith("+00:00")
    completed = c._discovery_task
    callback(info, bluetooth.BluetoothChange.ADVERTISEMENT)
    assert c._discovery_task is completed
    await c.async_refresh()
    assert hass.states.get(status).state == "cached"
    assert hass.states.get(status).attributes["last_sample_at"] == last_sample
    c._last_fresh_monotonic -= c._freshness_grace
    c._cancel_measurement_expiry()
    c._expire_measurement()
    assert hass.states.get(status).state == "stale"
    assert hass.states.get(status).attributes["measurement_available"] is False
    await c.async_user_disconnect()
    assert hass.states.get(status).state == "disabled"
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
