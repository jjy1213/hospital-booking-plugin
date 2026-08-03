"""Public API request and response schemas."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class APIModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class HospitalRead(APIModel):
    id: str
    name: str
    adapter_key: str
    enabled: bool


class DepartmentRead(APIModel):
    id: str
    hospital_id: str
    name: str


class DoctorRead(APIModel):
    id: str
    hospital_id: str
    department_id: str
    name: str
    title: str | None


class SlotRead(APIModel):
    id: str
    doctor_id: str
    start_at: datetime
    status: str


class TaskCreate(BaseModel):
    task_type: Literal["appointment", "snatch"]
    hospital_id: str
    target_date: date
    department_id: str | None = None
    doctor_id: str | None = None


class TaskRunRead(APIModel):
    id: str
    started_at: datetime
    finished_at: datetime | None
    status: str
    message: str


class TaskRead(APIModel):
    id: str
    task_type: str
    hospital_id: str
    department_id: str | None
    doctor_id: str | None
    target_date: date
    status: str
    created_at: datetime


class TaskDetail(TaskRead):
    runs: list[TaskRunRead] = Field(default_factory=list)


class BookingRead(APIModel):
    id: str
    task_id: str | None
    hospital_id: str
    doctor_id: str
    appointment_at: datetime
    status: str
