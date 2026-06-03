"""
智舆通 — FastAPI 主入口
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import get_settings
from db.database import init_db
from routers import health, analysis, knowledge, dashboard, report, agent, events, auth, keywords, monitor


settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期"""
    # 启动时
    await init_db()
    yield
    # 关闭时 — 清理资源


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    lifespan=lifespan,
)

# CORS — 开发阶段全开
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(health.router, prefix=settings.api_prefix, tags=["健康检查"])
app.include_router(analysis.router, prefix=settings.api_prefix, tags=["舆情分析"])
app.include_router(knowledge.router, prefix=settings.api_prefix, tags=["知识库"])
app.include_router(dashboard.router, prefix=settings.api_prefix, tags=["仪表盘"])
app.include_router(report.router, prefix=settings.api_prefix, tags=["日报"])
app.include_router(agent.router, prefix=settings.api_prefix, tags=["智能体"])
app.include_router(events.router, prefix=settings.api_prefix, tags=["事件聚合"])
app.include_router(auth.router, prefix=settings.api_prefix, tags=["用户认证"])
app.include_router(keywords.router, prefix=settings.api_prefix, tags=["词云"])
app.include_router(monitor.router, prefix=settings.api_prefix, tags=["品牌监控"])


@app.get("/")
async def root():
    return {"app": settings.app_name, "version": "0.1.0", "status": "running"}
