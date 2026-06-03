"""
舆情分析路由
"""
from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


class AnalyzeRequest(BaseModel):
    text: str


class AnalyzeResponse(BaseModel):
    sentiment: str
    score: float
    entities: list[dict]


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze(req: AnalyzeRequest):
    """单条文本分析"""
    from services.deepseek_client import analyze_sentiment, extract_entities
    sentiment = await analyze_sentiment(req.text)
    entities = await extract_entities(req.text)
    return AnalyzeResponse(
        sentiment=sentiment["sentiment"],
        score=sentiment["score"],
        entities=entities,
    )


@router.post("/analyze/batch")
async def analyze_batch(texts: list[str]):
    """批量分析 (简单并发)"""
    import asyncio
    tasks = [analyze(AnalyzeRequest(text=t)) for t in texts]
    return await asyncio.gather(*tasks)
