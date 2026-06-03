"""
知识库路由
"""
from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


class SearchRequest(BaseModel):
    query: str
    top_k: int = 5


class IngestRequest(BaseModel):
    text: str
    metadata: dict = {}


@router.post("/knowledge/search")
async def search(req: SearchRequest):
    """语义检索 (简化版 — 无真实embedding时走关键词匹配)"""
    from services.deepseek_client import chat

    system = "你是知识检索助手，根据用户问题从知识库中找出最相关的信息。只返回JSON数组。"
    result = await chat(
        f"问题: {req.query}\n返回相关知识的JSON数组，每个元素包含 title 和 content。最多{req.top_k}条。",
        system=system,
    )
    import json
    return {"results": json.loads(result)}


@router.post("/knowledge/ingest")
async def ingest(req: IngestRequest):
    """文档摄取 (占位)"""
    return {"status": "received", "length": len(req.text)}
