"""FastAPI entry point for the hospital-booking local MVP."""

from contextlib import asynccontextmanager
from datetime import UTC, date, datetime, time, timedelta

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from .config import get_settings
from .database import Base, engine, get_db
from .models import AppointmentSlot, AppointmentTask, Department, Doctor, Hospital, TaskRun, Booking
from .schemas import (
    BookingRead, DepartmentRead, DoctorRead, HospitalRead, SlotRead, TaskCreate,
    TaskDetail, TaskRead,
)
from .scheduler.tasks import create_scheduler


def seed_demo_data(db: Session) -> None:
    """Add non-sensitive data so a fresh local install is immediately usable."""
    if db.scalar(select(Hospital.id).limit(1)):
        return
    hospital = Hospital(name="示例市第一医院", adapter_key="demo", enabled=True)
    cardiology = Department(name="心内科", external_id="demo-cardio", hospital=hospital)
    internal = Department(name="内科", external_id="demo-internal", hospital=hospital)
    db.add_all([hospital, cardiology, internal])
    db.flush()
    doctor_a = Doctor(name="张医生", title="主任医师", department=cardiology, hospital_id=hospital.id)
    doctor_b = Doctor(name="李医生", title="副主任医师", department=internal, hospital_id=hospital.id)
    db.add_all([doctor_a, doctor_b])
    db.flush()
    tomorrow = date.today() + timedelta(days=1)
    db.add_all([
        AppointmentSlot(doctor_id=doctor_a.id, start_at=datetime.combine(tomorrow, time(9, 0))),
        AppointmentSlot(doctor_id=doctor_a.id, start_at=datetime.combine(tomorrow, time(10, 0))),
        AppointmentSlot(doctor_id=doctor_b.id, start_at=datetime.combine(tomorrow, time(14, 0))),
    ])
    db.commit()


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    with Session(engine) as db:
        seed_demo_data(db)
    settings = get_settings()
    scheduler = create_scheduler(settings) if settings.scheduler_enabled else None
    if scheduler:
        scheduler.start()
    try:
        yield
    finally:
        if scheduler:
            scheduler.shutdown(wait=False)


app = FastAPI(title="Hospital Booking API", version="0.1.0", lifespan=lifespan)
API_PREFIX = "/api/v1"

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


def require_hospital(db: Session, hospital_id: str) -> Hospital:
    hospital = db.get(Hospital, hospital_id)
    if not hospital:
        raise HTTPException(status_code=404, detail="Hospital not found")
    return hospital


@app.get(f"{API_PREFIX}/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get(f"{API_PREFIX}/hospitals", response_model=list[HospitalRead])
def list_hospitals(db: Session = Depends(get_db)):
    return db.scalars(select(Hospital).where(Hospital.enabled.is_(True)).order_by(Hospital.name)).all()


@app.get(f"{API_PREFIX}/hospitals/{{hospital_id}}/departments", response_model=list[DepartmentRead])
def list_departments(hospital_id: str, db: Session = Depends(get_db)):
    require_hospital(db, hospital_id)
    return db.scalars(select(Department).where(Department.hospital_id == hospital_id).order_by(Department.name)).all()


@app.get(f"{API_PREFIX}/departments/{{department_id}}/doctors", response_model=list[DoctorRead])
def list_doctors(department_id: str, db: Session = Depends(get_db)):
    if not db.get(Department, department_id):
        raise HTTPException(status_code=404, detail="Department not found")
    return db.scalars(select(Doctor).where(Doctor.department_id == department_id).order_by(Doctor.name)).all()


@app.get(f"{API_PREFIX}/doctors/{{doctor_id}}/slots", response_model=list[SlotRead])
def list_slots(doctor_id: str, target_date: date | None = None, db: Session = Depends(get_db)):
    if not db.get(Doctor, doctor_id):
        raise HTTPException(status_code=404, detail="Doctor not found")
    query = select(AppointmentSlot).where(AppointmentSlot.doctor_id == doctor_id)
    if target_date:
        query = query.where(AppointmentSlot.start_at >= datetime.combine(target_date, time.min), AppointmentSlot.start_at < datetime.combine(target_date + timedelta(days=1), time.min))
    return db.scalars(query.order_by(AppointmentSlot.start_at)).all()


@app.post(f"{API_PREFIX}/tasks", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
def create_task(payload: TaskCreate, db: Session = Depends(get_db)):
    require_hospital(db, payload.hospital_id)
    if payload.department_id:
        department = db.get(Department, payload.department_id)
        if not department or department.hospital_id != payload.hospital_id:
            raise HTTPException(status_code=422, detail="Department does not belong to hospital")
    if payload.doctor_id:
        doctor = db.get(Doctor, payload.doctor_id)
        if not doctor or doctor.hospital_id != payload.hospital_id:
            raise HTTPException(status_code=422, detail="Doctor does not belong to hospital")
        if payload.department_id and doctor.department_id != payload.department_id:
            raise HTTPException(status_code=422, detail="Doctor does not belong to department")
    task = AppointmentTask(**payload.model_dump())
    db.add(task)
    db.flush()
    db.add(TaskRun(task_id=task.id, status="pending", message="任务已创建，等待调度执行"))
    db.commit()
    db.refresh(task)
    return task


@app.get(f"{API_PREFIX}/tasks", response_model=list[TaskRead])
def list_tasks(task_status: str | None = None, db: Session = Depends(get_db)):
    query = select(AppointmentTask).order_by(AppointmentTask.created_at.desc())
    if task_status:
        query = query.where(AppointmentTask.status == task_status)
    return db.scalars(query).all()


@app.get(f"{API_PREFIX}/tasks/{{task_id}}", response_model=TaskDetail)
def get_task(task_id: str, db: Session = Depends(get_db)):
    task = db.scalar(select(AppointmentTask).options(selectinload(AppointmentTask.runs)).where(AppointmentTask.id == task_id))
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@app.post(f"{API_PREFIX}/tasks/{{task_id}}/cancel", response_model=TaskRead)
def cancel_task(task_id: str, db: Session = Depends(get_db)):
    task = db.get(AppointmentTask, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    if task.status != "pending":
        raise HTTPException(status_code=409, detail=f"Task is already {task.status}")
    task.status = "cancelled"
    db.add(TaskRun(task_id=task.id, status="cancelled", message="任务已取消", finished_at=datetime.now(UTC).replace(tzinfo=None)))
    db.commit()
    db.refresh(task)
    return task


@app.get(f"{API_PREFIX}/bookings", response_model=list[BookingRead])
def list_bookings(db: Session = Depends(get_db)):
    return db.scalars(select(Booking).order_by(Booking.appointment_at.desc())).all()
