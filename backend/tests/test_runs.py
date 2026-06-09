import pytest

from hub.core.runner import coerce_params, drive
from hub.core.module_base import ParamSpec, ParamType
from hub.modules.can_reader.module import CANReaderModule
from hub.modules.i2c_scanner.module import I2CScannerModule
from hub.transports.base import TransportConfig


async def _collect(module, params, transports):
    events = []
    async for ev in drive(module, params, transports):
        events.append(ev)
    return events


@pytest.mark.asyncio
async def test_i2c_scanner_finds_simulated_devices():
    module = I2CScannerModule()
    params = coerce_params(module.meta.params, {})  # defaults
    events = await _collect(module, params, {"primary": TransportConfig(kind="i2c")})
    results = [e for e in events if e.type == "result"]
    assert results, "module emitted no result"
    assert results[0].fields["count"] == 3
    assert "0x3C" in results[0].fields["addresses"]


@pytest.mark.asyncio
async def test_can_reader_bad_card_drops_a_function():
    module = CANReaderModule()
    params = coerce_params(module.meta.params, {})
    good = await _collect(module, params, {"primary": TransportConfig(kind="can")})
    bad = await _collect(
        module,
        params,
        {"primary": TransportConfig(kind="can", options={"dead_functions": ["aux_out_2"]})},
    )
    good_ids = [e for e in good if e.type == "result"][0].fields["arbitration_ids"]
    bad_ids = [e for e in bad if e.type == "result"][0].fields["arbitration_ids"]
    # 0x127 == aux_out_2 should be present on the good card, missing on the bad one
    assert "0x127" in good_ids
    assert "0x127" not in bad_ids


def test_coerce_params_validates_and_types():
    specs = [
        ParamSpec(name="n", label="n", type=ParamType.INT, default=5, min=1, max=10),
        ParamSpec(name="addr", label="addr", type=ParamType.HEX, default=0),
    ]
    out = coerce_params(specs, {"n": "7", "addr": "0x3c"})
    assert out["n"] == 7 and out["addr"] == 0x3C
    with pytest.raises(ValueError):
        coerce_params(specs, {"n": "99"})  # above max
