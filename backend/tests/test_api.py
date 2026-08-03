from datetime import date, datetime, time, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import delete, select

from src.database import SessionLocal
from src.main import app
from src.models import AppointmentSlot, Booking
from src.services.task_runner import TaskRunner


def test_hospital_catalog_and_task_lifecycle():
    with TestClient(app) as client:
        assert client.get("/api/v1/health").json() == {"status": "ok"}
        hospitals = client.get("/api/v1/hospitals").json()
        assert hospitals
        hospital = hospitals[0]
        departments = client.get(f"/api/v1/hospitals/{hospital['id']}/departments").json()
        doctors = client.get(f"/api/v1/departments/{departments[0]['id']}/doctors").json()
        slots = client.get(f"/api/v1/doctors/{doctors[0]['id']}/slots").json()
        assert slots

        response = client.post("/api/v1/tasks", json={
            "task_type": "snatch", "hospital_id": hospital["id"],
            "department_id": departments[0]["id"], "doctor_id": doctors[0]["id"],
            "target_date": slots[0]["start_at"][:10],
        })
        assert response.status_code == 201
        task = response.json()
        detail = client.get(f"/api/v1/tasks/{task['id']}").json()
        assert detail["runs"][0]["status"] == "pending"
        assert client.post(f"/api/v1/tasks/{task['id']}/cancel").json()["status"] == "cancelled"


def test_demo_task_runner_creates_booking():
    with TestClient(app) as client:
        hospital = client.get("/api/v1/hospitals").json()[0]
        department = client.get(f"/api/v1/hospitals/{hospital['id']}/departments").json()[0]
        doctor = client.get(f"/api/v1/departments/{department['id']}/doctors").json()[0]
        appointment_at = datetime.combine(date.today() + timedelta(days=7), time(16, 0))
        with SessionLocal() as db:
            slot = AppointmentSlot(doctor_id=doctor["id"], start_at=appointment_at)
            db.add(slot)
            db.commit()
            db.refresh(slot)
            slot_id = slot.id
        response = client.post("/api/v1/tasks", json={
            "task_type": "appointment", "hospital_id": hospital["id"],
            "department_id": department["id"], "doctor_id": doctor["id"],
            "target_date": appointment_at.date().isoformat(),
        })
        assert response.status_code == 201
        task_id = response.json()["id"]
        TaskRunner(SessionLocal).run_task(task_id)
        task = client.get(f"/api/v1/tasks/{task_id}").json()
        assert task["status"] == "completed"
        assert task["runs"][-1]["status"] == "completed"
        with SessionLocal() as db:
            booking = db.scalar(select(Booking).where(Booking.task_id == task_id))
            assert booking and booking.doctor_id == doctor["id"]
            db.execute(delete(Booking).where(Booking.id == booking.id))
            db.execute(
                AppointmentSlot.__table__.update()
                .where(AppointmentSlot.id == slot_id)
                .values(status="available")
            )
            db.execute(delete(AppointmentSlot).where(AppointmentSlot.id == slot_id))
            db.commit()
