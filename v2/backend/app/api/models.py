from fastapi import APIRouter

from app.schemas.task import ModelInfoResponse
from app.services.ollama_service import OllamaProvider


router = APIRouter(prefix="/api", tags=["models"])


@router.get("/models", response_model=ModelInfoResponse)
def get_models() -> ModelInfoResponse:
    provider = OllamaProvider()
    return ModelInfoResponse(model=provider.settings.ollama_model, provider="ollama", ollama_available=provider.is_available())
