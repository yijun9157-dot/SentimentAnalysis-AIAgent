"""
健康检查路由
"""
from fastapi import APIRouter
from config import get_settings

router = APIRouter()
settings = get_settings()


@router.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "app": settings.app_name,
        "version": "0.1.0",
    }


@router.get("/health/db")
async def health_db():
    """检查数据库连接"""
    from db.database import engine
    try:
        async with engine.connect() as conn:
            await conn.execute("SELECT 1")
        return {"status": "ok", "db": "connected"}
    except Exception as e:
        return {"status": "error", "detail": str(e)}


@router.get("/health/milvus")
async def health_milvus():
    """检查 Milvus 连接"""
    from services.milvus_client import get_client
    try:
        client = get_client()
        version = client.get_version()
        return {"status": "ok", "milvus_version": version}
    except Exception as e:
        return {"status": "error", "detail": str(e)}
