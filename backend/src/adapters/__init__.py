"""Hospital integration adapters."""

from .base import HospitalAdapter
from .demo import DemoHospitalAdapter

__all__ = ["DemoHospitalAdapter", "HospitalAdapter"]
