"""
仪表盘数据 API — 供前端拉取
"""
from fastapi import APIRouter
from sqlalchemy import text, select, func
from db.database import async_session
from db.models import RawArticle, AnalysisResult

router = APIRouter()


@router.get("/dashboard/overview")
async def dashboard_overview():
    """总览: 各源文章数 + 情感分布"""
    async with async_session() as s:
        # 各源计数
        rows = (await s.execute(text("""
            SELECT source, count(*) as cnt,
                   sum(case when sentiment='positive' then 1 else 0 end) as pos,
                   sum(case when sentiment='negative' then 1 else 0 end) as neg,
                   sum(case when sentiment='neutral' then 1 else 0 end) as neu
            FROM raw_articles r JOIN analysis_results a ON r.id=a.article_id
            GROUP BY source ORDER BY cnt DESC
        """))).fetchall()

        src_stats = [
            {"source": r[0], "total": r[1], "positive": r[2] or 0, "negative": r[3] or 0, "neutral": r[4] or 0}
            for r in rows
        ]

        # 总数 + 情感占比
        total = (await s.execute(text("SELECT count(*) FROM analysis_results"))).scalar()
        pos = (await s.execute(text("SELECT count(*) FROM analysis_results WHERE sentiment='positive'"))).scalar()
        neg = (await s.execute(text("SELECT count(*) FROM analysis_results WHERE sentiment='negative'"))).scalar()
        neu = (await s.execute(text("SELECT count(*) FROM analysis_results WHERE sentiment='neutral'"))).scalar()

    return {
        "total": total or 0,
        "sentiment": {"positive": pos or 0, "negative": neg or 0, "neutral": neu or 0},
        "sources": src_stats,
    }


@router.get("/dashboard/articles")
async def dashboard_articles(limit: int = 20, offset: int = 0):
    """最新文章列表 (带分析结果)"""
    async with async_session() as s:
        rows = (await s.execute(text("""
            SELECT r.id, r.source, r.title, r.url, r.publish_time,
                   a.sentiment, a.sentiment_score, a.entities
            FROM raw_articles r JOIN analysis_results a ON r.id=a.article_id
            ORDER BY r.publish_time DESC LIMIT :limit OFFSET :offset
        """), {"limit": limit, "offset": offset})).fetchall()

    return {
        "articles": [
            {
                "id": r[0], "source": r[1], "title": r[2], "url": r[3],
                "time": str(r[4]), "sentiment": r[5], "score": r[6],
                "entities": r[7] or [],
            } for r in rows
        ],
        "total": len(rows),
    }
