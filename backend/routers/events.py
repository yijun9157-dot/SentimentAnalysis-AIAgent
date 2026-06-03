"""事件聚合 API"""
from fastapi import APIRouter
from services.event_cluster import cluster_events, get_events

router = APIRouter()


@router.post("/events/cluster")
async def trigger_clustering(hours: int = 4):
    """触发事件聚类"""
    result = await cluster_events(hours)
    return result


@router.get("/events")
async def list_events(limit: int = 10):
    """活跃事件列表"""
    return await get_events(limit)
