"""Stable boundary for hospital-specific booking integrations."""

from typing import Protocol

from sqlalchemy.orm import Session

from ..models import AppointmentSlot, AppointmentTask


class HospitalAdapter(Protocol):
    """Implements the operations that vary between hospital integrations."""

    def find_available_slot(self, db: Session, task: AppointmentTask) -> AppointmentSlot | None:
        """Return one suitable currently available slot, if any."""

    def reserve_slot(self, db: Session, task: AppointmentTask, slot: AppointmentSlot) -> bool:
        """Atomically reserve a slot. Return false if another worker took it first."""
