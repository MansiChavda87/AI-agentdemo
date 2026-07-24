import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.demo import router as demo_router
from app.api.health import router as health_router
from app.api.models import router as models_router
from app.api.search import router as search_router
from app.api.tasks import router as tasks_router
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.logging import configure_logging
from app.database.base import Base
from app.database.seed import seed_volume_one_demo, seed_volume_two_demo
from app.database.session import SessionLocal, engine


configure_logging()
logger = logging.getLogger(__name__)
settings = get_settings()

app = FastAPI(title=settings.app_name, debug=settings.debug)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    Base.metadata.create_all(bind=engine)
    settings.workspace_root_path.mkdir(parents=True, exist_ok=True)
    db = SessionLocal()
    try:
        seed_volume_one_demo(db, settings.workspace_root_path)
        seed_volume_two_demo(db, settings.workspace_root_path)
    finally:
        db.close()


@app.exception_handler(AppError)
async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"error": {"code": exc.code, "message": exc.message}})


@app.exception_handler(Exception)
async def unexpected_error_handler(_: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"error": {"code": "INTERNAL_ERROR", "message": "Something went wrong. Please try again."}},
    )


app.include_router(health_router)
app.include_router(models_router)
app.include_router(tasks_router)
app.include_router(search_router)
app.include_router(demo_router)
