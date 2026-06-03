"""
品牌/竞品专项监控 API
"""
from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import text
from db.database import async_session

router = APIRouter()

# 预设监控品牌列表
DEFAULT_BRANDS = ["华为", "小米", "苹果", "特斯拉", "比亚迪", "腾讯", "阿里", "字节", "OpenAI", "谷歌"]


class BrandRequest(BaseModel):
    brand: str
    hours: int = 24


@router.get("/monitor/brands")
async def list_brands():
    """预设品牌列表"""
    return {"brands": DEFAULT_BRANDS}


@router.post("/monitor/check")
async def check_brand(req: BrandRequest):
    """检查某个品牌近N小时的舆情"""
    async with async_session() as s:
        rows = (await s.execute(text(f"""
            SELECT r.title, r.source, a.sentiment, a.sentiment_score,
                   a.primary_emotion, a.intensity, a.domain, r.publish_time
            FROM raw_articles r
            JOIN analysis_results a ON r.id = a.article_id
            WHERE (r.title ILIKE '%{req.brand}%' OR r.content ILIKE '%{req.brand}%')
              AND a.analyzed_at > now() - interval '{req.hours} hours'
            ORDER BY r.publish_time DESC
            LIMIT 30
        """))).fetchall()

        # 统计
        stats = (await s.execute(text(f"""
            SELECT
                count(*) as total,
                count(*) filter (where a.sentiment = 'negative') as neg_cnt,
                count(*) filter (where a.sentiment = 'positive') as pos_cnt,
                round(avg(a.sentiment_score)::numeric, 2) as avg_score,
                round(avg(a.intensity)::numeric, 1) as avg_intensity
            FROM raw_articles r
            JOIN analysis_results a ON r.id = a.article_id
            WHERE (r.title ILIKE '%{req.brand}%' OR r.content ILIKE '%{req.brand}%')
              AND a.analyzed_at > now() - interval '{req.hours} hours'
        """))).fetchone()

    items = [
        {"title": r[0][:80], "source": r[1], "sentiment": r[2],
         "score": float(r[3] or 0), "emotion": r[4], "intensity": r[5],
         "domain": r[6], "time": str(r[7])}
        for r in rows
    ]

    return {
        "brand": req.brand,
        "stats": {
            "total": stats[0] or 0,
            "negative": stats[1] or 0,
            "positive": stats[2] or 0,
            "avg_score": float(stats[3] or 0),
            "avg_intensity": float(stats[4] or 0),
        },
        "risk_level": "high" if (stats[1] or 0) > 5 else "medium" if (stats[1] or 0) > 2 else "low",
        "items": items,
    }


@router.get("/monitor/all")
async def monitor_all(hours: int = 24):
    """所有预设品牌批量监控"""
    results = []
    for brand in DEFAULT_BRANDS:
        r = await check_brand(BrandRequest(brand=brand, hours=hours))
        if r["stats"]["total"] > 0:
            results.append({
                "brand": brand,
                "total": r["stats"]["total"],
                "negative": r["stats"]["negative"],
                "risk_level": r["risk_level"],
                "avg_score": r["stats"]["avg_score"],
            })
    return {"brands": sorted(results, key=lambda x: x["negative"], reverse=True)}
