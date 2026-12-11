"""Synthetic detector records and advertisement bursts, without a physical radio."""

import asyncio
from dataclasses import replace
from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from test_coordinator import (  # noqa: F401
    clock, coordinator_module, make_coordinator, readings, refresh_and_settle,
)
from test_sensor import sensor_module  # noqa: F401


def test_replayed_status_cannot_change_battery_or_starve_temperature(
    make_coordinator, clock, protocol, sensor_module,
):
    async def scenario():
        c = make_coordinator(spectrum_interval=0)
        sensors = {
            desc.key: sensor_module.RadiaCodeSensor(c, c.config_entry, desc)
            for desc in sensor_module.SENSOR_DESCRIPTIONS
        }
        stamp = datetime(2026, 1, 1)
        client = c._client
        client.temperature_observed_monotonic = clock.now
        sample = readings(
            protocol, dose_rate=0.1, count_rate=4, measurement_time=stamp,
            temperature=22.0, temperature_time=stamp, battery=82.0,
            accumulated_dose=2.0, accumulated_dose_time=stamp,
        )
        client.get_data.side_effect = None
        client.get_data.return_value = sample
        try:
            await refresh_and_settle(c)
            assert sensors["battery"].native_value == 82
            assert sensors["temperature"].native_value == 22
            for elapsed, offset in [(30, 0), (60, -5)]:
                clock.now = 1000 + elapsed
                old = stamp + timedelta(seconds=offset)
                client.get_data.return_value = replace(
                    sample, measurement_time=stamp + timedelta(seconds=elapsed),
                    temperature=-20, temperature_time=old, battery=0,
                    accumulated_dose_time=old, accumulated_dose=0,
                )
                await refresh_and_settle(c)
                assert sensors["battery"].native_value == 82
                assert sensors["battery"].extra_state_attributes["battery_age_seconds"] == elapsed
                assert sensors["temperature"].native_value == 22
                assert sensors["temperature"].extra_state_attributes["temperature_age_seconds"] == elapsed
                assert c._last_accumulated_dose == 2
            client.get_temperature.assert_awaited_once()
            # A later invalid percentage cannot erase the last real reading.
            clock.now += 5
            later = stamp + timedelta(seconds=65)
            client.get_data.return_value = replace(
                sample, measurement_time=later, accumulated_dose_time=later,
                temperature_time=later, battery=110,
            )
            await refresh_and_settle(c)
            assert sensors["battery"].native_value == 82
            assert c.battery_age_seconds == 65
            # A new connection re-anchors device offsets. Zero is valid.
            clock.now += 5
            client.is_connected = False
            client.temperature_observed_monotonic = clock.now
            client.get_data.return_value = replace(sample, battery=0, temperature=0)
            await refresh_and_settle(c)
            assert sensors["battery"].native_value == 0
            assert sensors["temperature"].native_value == 0
            assert c.battery_age_seconds == 0
        finally:
            await c.async_shutdown()

    asyncio.run(scenario())


@pytest.mark.parametrize("abort", ["user_off", "shutdown", "scheduled_poll"])
def test_discovery_rechecks_state_before_refresh(make_coordinator, abort):
    async def scenario():
        c = make_coordinator()
        c._client.is_connected = False
        c.async_request_refresh = AsyncMock()
        event = SimpleNamespace(address=c.address, connectable=True)
        c._async_advertisement(event, None)
        task = c._discovery_task
        assert task is not None
        if abort == "user_off":
            await c.async_user_disconnect()
        elif abort == "shutdown":
            await c.async_shutdown()
        else:
            c._primary_idle.clear()
        await asyncio.gather(task, return_exceptions=True)
        c._async_advertisement(event, None)
        assert c._discovery_task is task
        c.async_request_refresh.assert_not_awaited()
        await c.async_shutdown()

    asyncio.run(scenario())


def test_discovery_does_not_bypass_failed_connection_cadence(
    make_coordinator, coordinator_module, monkeypatch,
):
    async def scenario():
        c = make_coordinator()
        c._client.is_connected = False
        c._client.connect.side_effect = TimeoutError("connection timeout")
        monkeypatch.setattr(coordinator_module, "_RETRY_DELAY", 0)
        event = SimpleNamespace(address=c.address, connectable=True)
        try:
            c._async_advertisement(event, None)
            await c._discovery_task
            assert c.monitoring_status == "reconnecting"
            assert c._client.connect.await_count == 2
            for _ in range(20):
                c._async_advertisement(event, None)
            await asyncio.sleep(0)
            assert c.refresh_count == 1
            coordinator_module.bluetooth.async_ble_device_from_address.return_value = None
            await c.async_refresh()
            assert c.monitoring_status == "waiting_for_advertisement"
            c._async_advertisement(event, None)
            await c._discovery_task
            assert c.refresh_count == 2
        finally:
            await c.async_shutdown()

    asyncio.run(scenario())
