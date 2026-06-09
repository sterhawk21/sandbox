from hub.core.registry import ModuleRegistry

EXPECTED = {
    "serial_identify",
    "i2c_scanner",
    "spi_flash_reader",
    "instrument_reader",
    "can_reader",
}


def test_discovers_all_example_modules():
    registry = ModuleRegistry()
    registry.discover()
    ids = {meta.id for meta in registry.list_meta()}
    assert EXPECTED <= ids
    assert len(registry) == len(ids)


def test_every_module_declares_params_and_transports():
    registry = ModuleRegistry()
    registry.discover()
    for meta in registry.list_meta():
        assert meta.transports, f"{meta.id} declares no transport"
        for param in meta.params:
            assert param.name and param.label
