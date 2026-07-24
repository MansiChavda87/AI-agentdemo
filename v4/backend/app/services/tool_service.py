from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import ensure_workspace_path
from app.models.agent_models import Task, TaskFile, Workspace


class ToolService:
    def __init__(self) -> None:
        self.settings = get_settings()

    def _workspace_root(self) -> Path:
        root = self.settings.workspace_root_path
        root.mkdir(parents=True, exist_ok=True)
        return root

    def _workspace_path(self, workspace: Workspace) -> Path:
        return ensure_workspace_path(self._workspace_root(), Path(workspace.path))

    def list_files(self, workspace: Workspace) -> list[str]:
        base = self._workspace_path(workspace)
        files = [path for path in base.rglob("*") if path.is_file()]
        return sorted(str(path.relative_to(base)) for path in files)

    def read_file(self, workspace: Workspace, relative_path: str) -> str:
        base = self._workspace_path(workspace)
        target = ensure_workspace_path(base, base / relative_path)
        return target.read_text(encoding="utf-8")

    def write_generated_file(self, db: Session, task: Task, workspace: Workspace, relative_path: str, content: str, attempt: int) -> None:
        base = self._workspace_path(workspace)
        target = ensure_workspace_path(base, base / relative_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        previous = target.read_text(encoding="utf-8") if target.exists() else None
        target.write_text(content, encoding="utf-8")
        db.add(
            TaskFile(
                task_id=task.id,
                file_path=relative_path,
                action="changed" if previous is not None else "created",
                content_before=previous,
                content_after=content,
                attempt_number=attempt,
            )
        )
        db.commit()

    def write_workspace_file(self, workspace: Workspace, relative_path: str, content: str) -> None:
        base = self._workspace_path(workspace)
        target = ensure_workspace_path(base, base / relative_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    def file_exists(self, workspace: Workspace, relative_path: str) -> bool:
        base = self._workspace_path(workspace)
        target = ensure_workspace_path(base, base / relative_path)
        return target.exists()

    def write_task_file(self, db: Session, task: Task, workspace: Workspace, relative_path: str, content: str) -> str:
        base = self._workspace_path(workspace)
        target = ensure_workspace_path(base, base / relative_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        previous = target.read_text(encoding="utf-8") if target.exists() else None
        target.write_text(content, encoding="utf-8")
        action = "changed" if previous is not None else "created"
        db.add(
            TaskFile(
                task_id=task.id,
                file_path=relative_path,
                action=action,
                content_before=previous,
                content_after=content,
                attempt_number=task.current_attempt,
            )
        )
        db.commit()
        return action
