"""fda_device_clearances: see ``README.md``."""

from components.fda_device_clearances.component_signature import (
    Device,
    FdaDeviceClearancesInput,
    FdaDeviceClearancesOutput,
)
from components.fda_device_clearances.fda_device_clearances import fda_device_clearances

# Exactly one function (the entry point), plus Pydantic models and exceptions.
__all__ = [
    "Device",
    "FdaDeviceClearancesInput",
    "FdaDeviceClearancesOutput",
    "fda_device_clearances",
]
