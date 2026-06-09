"""Real hardware drivers go here.

Each wraps a blocking library (pyserial, smbus2, spidev, python-can, pyvisa) behind the async
per-kind transport interface, using ``asyncio.to_thread`` for the blocking calls. Register them in
``hub/transports/registry.py`` keyed by ``(kind, simulated=False)``. Empty for now — the scaffold
runs entirely on simulated transports.
"""
