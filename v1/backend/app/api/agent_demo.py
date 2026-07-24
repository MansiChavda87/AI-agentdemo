from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.services.agent_demo_service import stream_agent_demo


router = APIRouter(prefix="/api/agent-demo", tags=["agent-demo"])


@router.get("/stream")
async def agent_demo_stream() -> StreamingResponse:
    return StreamingResponse(stream_agent_demo(), media_type="text/event-stream")
