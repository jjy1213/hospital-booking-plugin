"""Local-only adapter backed by the demo catalogue in SQLite."""

from datetime import datetime, time, timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from ..models import AppointmentSlot, AppointmentTask, Doctor


class DemoHospitalAdapter:
    """A safe development implementation, not a real hospital integration."""

    def find_available_slot(self, db: Session, task: AppointmentTask) -> AppointmentSlot | None:
        day_start = datetime.combine(task.target_date, time.min)
        day_end = day_start + timedelta(days=1)
        query = (
            select(AppointmentSlot)
            .join(Doctor)
            .where(
                Doctor.hospital_id == task.hospital_id,
                AppointmentSlot.status == "available",
                AppointmentSlot.start_at >= day_start,
                AppointmentSlot.start_at < day_end,
            )
            .order_by(AppointmentSlot.start_at)
        )
        if task.department_id:
            query = query.where(Doctor.department_id == task.department_id)
        if task.doctor_id:
            query = query.where(AppointmentSlot.doctor_id == task.doctor_id)
        return db.scalar(query)

    def reserve_slot(self, db: Session, task: AppointmentTask, slot: AppointmentSlot) -> bool:
        result = db.execute(
            update(AppointmentSlot)
            .where(AppointmentSlot.id == slot.id, AppointmentSlot.status == "available")
            .values(status="booked")
        )
        return result.rowcount == 1
