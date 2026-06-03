"""
智能体 API — 前端对话接口
"""
from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


def _get_run_agent():
    from services.agent_graph import run as _run
    return _run


class AgentRequest(BaseModel):
    query: str


@router.post("/agent/ask")
async def agent_ask(req: AgentRequest):
    run_agent = _get_run_agent()
    result = await run_agent(req.query)
    return result


@router.post("/agent/quick")
async def agent_quick(req: AgentRequest):
    """快速模式 — 只返回答案"""
    run_agent = _get_run_agent()
    result = await run_agent(req.query)
    return {"answer": result["answer"]}
