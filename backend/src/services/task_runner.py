"""Application service that executes persisted appointment tasks."""

from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.orm import Session, sessionmaker

from ..adapters.base import HospitalAdapter
from ..adapters.demo import DemoHospitalAdapter
from ..models import AppointmentTask, Booking, Hospital, TaskRun


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class TaskRunner:
    """Runs pending tasks without exposing automation details to the API layer."""

    def __init__(self, session_factory: sessionmaker[Session], adapters: dict[str, HospitalAdapter] | None = None):
        self.session_factory = session_factory
        self.adapters = adapters or {"demo": DemoHospitalAdapter()}

    def run_pending_tasks(self) -> None:
        with self.session_factory() as db:
            task_ids = db.scalars(select(AppointmentTask.id).where(AppointmentTask.status == "pending")).all()
        for task_id in task_ids:
            self.run_task(task_id)

    def run_task(self, task_id: str) -> None:
        with self.session_factory() as db:
            claim = db.execute(
                update(AppointmentTask)
                .where(AppointmentTask.id == task_id, AppointmentTask.status == "pending")
                .values(status="running")
            )
            if claim.rowcount != 1:
                return
            db.commit()
            task = db.get(AppointmentTask, task_id)
            run = TaskRun(task_id=task.id, status="running", message="正在查询可用号源")
            db.add(run)
            db.flush()

            hospital = db.get(Hospital, task.hospital_id)
            adapter = self.adapters.get(hospital.adapter_key) if hospital else None
            if not adapter:
                self._finish(db, task, run, "failed", "未找到医院适配器")
                return
            slot = adapter.find_available_slot(db, task)
            if not slot:
                if task.task_type == "snatch":
                    self._finish(db, task, run, "pending", "暂时没有可用号源，等待下次查询")
                else:
                    self._finish(db, task, run, "failed", "没有符合条件的可用号源")
                return
            if not adapter.reserve_slot(db, task, slot):
                self._finish(db, task, run, "pending", "号源刚被占用，等待下次查询")
                return
            db.add(Booking(task_id=task.id, hospital_id=task.hospital_id, doctor_id=slot.doctor_id, appointment_at=slot.start_at, status="confirmed"))
            self._finish(db, task, run, "completed", f"已预约 {slot.start_at.isoformat()}")

    @staticmethod
    def _finish(db: Session, task: AppointmentTask, run: TaskRun, task_status: str, message: str) -> None:
        task.status = task_status
        run.status = task_status
        run.message = message
        run.finished_at = utcnow()
        db.commit()
