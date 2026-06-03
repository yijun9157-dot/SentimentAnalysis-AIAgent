"""事件聚合引擎 — 跨平台同话题聚类（已验证版）"""
import json, asyncio
from services.deepseek_client import chat
from db.database import async_session
from sqlalchemy import text


async def cluster_events(hours: int = 6) -> dict:
    async with async_session() as s:
        rows = (await s.execute(text(
            "SELECT r.id, r.source, r.title, r.content, "
            "COALESCE(a.summary_zh, r.title) as summary, a.domain "
            "FROM raw_articles r JOIN analysis_results a ON r.id=a.article_id "
            f"WHERE a.analyzed_at > now() - interval '{hours} hours' "
            "ORDER BY r.publish_time DESC LIMIT 50"
        ))).fetchall()

    if len(rows) < 4:
        return {"events": [], "total_articles": len(rows)}

    text_block = "\n".join(f"[{i}][{r[1]}] {r[2][:60]}" for i, r in enumerate(rows))
    prompt = f"""将以下文章按事件/话题聚类。只有真正同话题的才归一组（至少2篇）。返回JSON: {{"events":[{{"title":"事件简称","article_indices":[0,3],"domain":"类别","severity":"high|medium|low"}}]}}
{text_block}"""
    result = await chat(prompt, temperature=0)
    try:
        data = json.loads(result)
    except json.JSONDecodeError:
        return {"events": [], "total_articles": len(rows), "message": "解析失败"}

    events = data.get("events", [])

    async with async_session() as s:
        for evt in events:
            idxs = evt.get("article_indices", [])
            if len(idxs) < 2:
                continue
            aids = [rows[i][0] for i in idxs if i < len(rows)]
            event_id = (await s.execute(text("SELECT gen_random_uuid()"))).scalar()
            await s.execute(text(
                "INSERT INTO events (id,title,summary,article_count,domain,status) "
                "VALUES (:id,:t,:s,:c,:d,'active')"
            ), {"id": event_id, "t": evt["title"], "s": evt.get("summary",""),
                "c": len(aids), "d": evt.get("domain","other")})
            for aid in aids:
                await s.execute(text(
                    "UPDATE analysis_results SET event_id=:eid WHERE article_id=:aid"
                ), {"eid": event_id, "aid": aid})
        await s.commit()

    return {
        "total_articles": len(rows),
        "events": [{"title": e["title"], "count": len(e.get("article_indices",[])),
                     "domain": e.get("domain",""), "severity": e.get("severity","")}
                    for e in events],
    }


async def get_events(limit: int = 10) -> list[dict]:
    async with async_session() as s:
        rows = (await s.execute(text(
            "SELECT e.title,e.summary,e.article_count,e.domain,e.first_seen "
            "FROM events e WHERE e.status='active' "
            "ORDER BY e.first_seen DESC LIMIT :l"
        ), {"l": limit})).fetchall()
    return [{"title": r[0], "summary": r[1], "articles": r[2],
             "domain": r[3], "time": str(r[4])} for r in rows]
