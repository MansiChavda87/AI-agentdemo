import os
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

TEST_ROOT = Path(__file__).resolve().parent
WORKSPACE_ROOT = TEST_ROOT / "tmp_workspaces"
WORKSPACE_ROOT.mkdir(parents=True, exist_ok=True)

os.environ["DATABASE_URL"] = "sqlite:///./test_nightmule.db"
os.environ["WORKSPACE_ROOT"] = str(WORKSPACE_ROOT)
os.environ["TESTING"] = "true"

from app.database.base import Base
from app.database.seed import seed_volume_one_demo, seed_volume_two_demo
from app.database.session import get_db
from app.main import app


engine = create_engine("sqlite:///./test_nightmule.db", connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(autouse=True)
def setup_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    app.dependency_overrides[get_db] = override_get_db
    db = TestingSessionLocal()
    try:
        seed_volume_one_demo(db, WORKSPACE_ROOT)
        seed_volume_two_demo(db, WORKSPACE_ROOT)
    finally:
        db.close()
    yield
    app.dependency_overrides.clear()


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def wait_for_status():
    def _wait(client: TestClient, task_id: int, statuses: set[str], timeout: float = 3.0):
        deadline = time.time() + timeout
        while time.time() < deadline:
            data = client.get(f"/api/tasks/{task_id}").json()
            if data["status"] in statuses:
                return data
            time.sleep(0.05)
        return client.get(f"/api/tasks/{task_id}").json()

    return _wait
