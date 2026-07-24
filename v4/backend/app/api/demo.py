from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.seed import seed_volume_one_demo
from app.database.session import get_db
from app.repositories.task_repository import get_task_or_404
from app.schemas.task import DemoSummaryResponse
from app.services.task_service import reset_demo_task


router = APIRouter(prefix="/api/demo", tags=["demo"])
settings = get_settings()


@router.get("/volume-1", response_model=DemoSummaryResponse)
def get_volume_one_demo(db: Session = Depends(get_db)) -> DemoSummaryResponse:
    task = seed_volume_one_demo(db, settings.workspace_root_path)
    return DemoSummaryResponse(task_id=task.id, title=task.title, status=task.status, current_stage=task.current_stage, request=task.request)


@router.post("/volume-1/reset", response_model=DemoSummaryResponse)
def reset_volume_one_demo(db: Session = Depends(get_db)) -> DemoSummaryResponse:
    task = reset_demo_task(db)
    task = get_task_or_404(db, task.id)
    return DemoSummaryResponse(task_id=task.id, title=task.title, status=task.status, current_stage=task.current_stage, request=task.request)
