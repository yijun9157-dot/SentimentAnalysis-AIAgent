"""
每日领域情绪报告 API
"""
from fastapi import APIRouter
from sqlalchemy import text
from db.database import async_session

router = APIRouter()


@router.get("/report/daily")
async def daily_report():
    """今日各领域情绪总览"""
    async with async_session() as s:
        # 领域 × 情绪交叉统计
        rows = (await s.execute(text("""
            SELECT domain, primary_emotion, count(*) as cnt,
                   round(avg(intensity)::numeric, 1) as avg_intensity,
                   round(avg(sentiment_score)::numeric, 2) as avg_sentiment,
                   count(*) filter (where is_hot) as hot_count
            FROM analysis_results
            WHERE analyzed_at > current_date
            GROUP BY domain, primary_emotion
            ORDER BY domain, cnt DESC
        """))).fetchall()

        # 热点舆情
        hotspots = (await s.execute(text("""
            SELECT r.title, r.source, a.domain, a.primary_emotion,
                   a.intensity, a.summary_zh, r.url
            FROM analysis_results a
            JOIN raw_articles r ON r.id = a.article_id
            WHERE a.is_hot = true AND a.analyzed_at > current_date
            ORDER BY a.intensity DESC
            LIMIT 15
        """))).fetchall()

        # 今日总览
        overview = (await s.execute(text("""
            SELECT
                count(*) as total,
                count(*) filter (where is_hot) as hot_total,
                round(avg(intensity)::numeric, 1) as avg_intensity,
                round(avg(sentiment_score)::numeric, 2) as avg_sentiment
            FROM analysis_results
            WHERE analyzed_at > current_date
        """))).fetchone()

    # 组织领域数据
    domains = {}
    for r in rows:
        d = r[0]
        if d not in domains:
            domains[d] = {"domain": d, "emotions": [], "total": 0, "hot_count": 0}
        domains[d]["emotions"].append({
            "emotion": r[1], "count": r[2],
            "avg_intensity": float(r[3] or 0),
            "avg_sentiment": float(r[4] or 0),
        })
        domains[d]["total"] += r[2]
        domains[d]["hot_count"] += r[5]

    return {
        "date": str(overview[0]) if overview else "",
        "overview": {
            "total": overview[0] or 0,
            "hot_total": overview[1] or 0,
            "avg_intensity": float(overview[2] or 0),
            "avg_sentiment": float(overview[3] or 0),
        },
        "domains": sorted(domains.values(), key=lambda x: x["total"], reverse=True),
        "hotspots": [
            {
                "title": h[0], "source": h[1], "domain": h[2],
                "emotion": h[3], "intensity": h[4],
                "summary": h[5], "url": h[6],
            } for h in hotspots
        ],
    }
