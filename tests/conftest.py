"""Test fixtures for the radiacode_ble protocol layer.

protocol.py is pure stdlib, but importing it through the package would
pull in ``custom_components.radiacode.__init__`` (homeassistant) and
``radiacode_ble.__init__`` (bleak).  Loading the module directly from
its file path keeps the test environment dependency-free.
"""

import importlib.util
import sys
from pathlib import Path

import pytest

_PROTOCOL_PATH = (
    Path(__file__).resolve().parent.parent
    / "custom_components"
    / "radiacode"
    / "radiacode_ble"
    / "protocol.py"
)


@pytest.fixture(scope="session")
def protocol():
    """Load and return the protocol module."""
    spec = importlib.util.spec_from_file_location("radiacode_protocol", _PROTOCOL_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules["radiacode_protocol"] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="session")
def synthetic_415():
    """Build a test-only 4.15 declaration independently of the runtime profiles."""
    # Each row specifies channel ID, name, wire type, representation and units.
    count = (3, "CountRate", 1, 1, "cps")
    rate = (4, "DoseRate", 1, 1, '" rem/h|example"')
    count_error = (16, "CountRateErr", 4, 1, "%")
    rate_error = (5, "DoseRateErr", 4, 1, "%")
    flags = (0, "Flags", 4, 8, "")
    health = [
        (6, "Duration", 8, 8, "s"), (7, "Dose", 1, 1, "rem"),
        (8, "Temperature", 5, 1, "°C"), (9, "ChargeLevel", 4, 1, "%"),
    ]
    measurements = [count, rate, count_error, rate_error]
    groups = [
        (0, "RealTimeData", [*measurements, flags, (17, "RealTimeFlags", 4, 8, "")]),
        (1, "RawData", [count, rate]),
        (2, "DoseRateDB", [(2, "Count", 8, 8, ""), count, rate, rate_error, flags]),
        (3, "RareData", [*health, flags]),
        (4, "DoseCounter", [(22, "DoseCounter", 8, 8, "urem"), flags]),
        (5, "MeasData", [
            *measurements, (23, "MeasTime", 4, 4, "s"), (24, "MeasSID", 2, 2, ""),
            (25, "MeasCount", 2, 2, ""), (26, "MeasFlags", 2, 2, ""), flags,
        ]),
        (7, "Event", [
            (14, "Event", 2, 2, ""), (15, "EventChnMsk", 2, 8, ""), flags,
            count, count_error, rate, rate_error, *health,
        ]),
    ]
    scales = {16: (.1, 0), 5: (.1, 0), 8: (.01, -20), 9: (.01, 0), 15: (8, 7)}
    lines = ["; Synthetic 4.15 test", "[DeviceParams]", "SpecFormatVersion=1", "[DataStructure]"]
    for gid, group, fields in groups:
        lines.extend((f"[[GRP_{group}]]", f"Id={gid}"))
        for cid, name, dtype, rtype, unit in fields:
            lines.extend((f"[[[CHN_{name}]]]", f"Id={cid}", f"DType={dtype}", f"RType={rtype}"))
            if unit:
                lines.append(f"Unit={unit}")
            if cid in scales:
                factor, offset = scales[cid]
                lines.extend(("Expr=1", f"P1={factor}", f"P2={offset}"))
    return "\n".join(lines) + "\n"
