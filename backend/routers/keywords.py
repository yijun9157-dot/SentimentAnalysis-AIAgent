"""词云数据 API"""
from fastapi import APIRouter
from sqlalchemy import text
from db.database import async_session

router = APIRouter()


@router.get("/dashboard/keywords")
async def keyword_stats(hours: int = 24):
    """各领域热门关键词 + 词频"""
    async with async_session() as s:
        rows = (await s.execute(text(f"""
            SELECT domain, jsonb_array_elements_text(keywords) as kw, count(*) as cnt
            FROM analysis_results
            WHERE keywords IS NOT NULL AND analyzed_at > now() - interval '{hours} hours'
            GROUP BY domain, kw
            ORDER BY cnt DESC
            LIMIT 80
        """))).fetchall()

    domains: dict[str, list] = {}
    for r in rows:
        d = r[0] or "other"
        if d not in domains:
            domains[d] = []
        domains[d].append({"name": r[1], "value": r[2]})

    return {"domains": {k: v for k, v in sorted(domains.items(), key=lambda x: sum(w["value"] for w in x[1]), reverse=True)}}
