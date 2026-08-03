"""APScheduler wiring for durable task polling."""

from apscheduler.schedulers.background import BackgroundScheduler

from ..config import Settings
from ..database import SessionLocal
from ..services.task_runner import TaskRunner


def create_scheduler(settings: Settings) -> BackgroundScheduler:
    scheduler = BackgroundScheduler(timezone="Asia/Shanghai")
    runner = TaskRunner(SessionLocal)
    scheduler.add_job(runner.run_pending_tasks, trigger="interval", seconds=settings.scheduler_poll_seconds,
                      id="run-pending-appointment-tasks", replace_existing=True, max_instances=1, coalesce=True)
    return scheduler
