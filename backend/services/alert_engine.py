"""
舆情预警引擎 — 负面爆发检测 + 微信通知
"""
import asyncio
from datetime import datetime, timedelta
from services.deepseek_client import chat
from db.database import async_session
from sqlalchemy import text


async def check_alerts(hours: int = 1) -> dict:
    """检查是否需要触发预警"""
    async with async_session() as s:
        # 近N小时负面舆情统计
        stats = (await s.execute(text(f"""
            SELECT
                count(*) as total,
                count(*) filter (where sentiment = 'negative') as neg_cnt,
                count(*) filter (where is_hot = true) as hot_cnt,
                round(avg(intensity) filter (where sentiment = 'negative')) as neg_intensity,
                round(avg(sentiment_score)::numeric, 2) as avg_neg_score
            FROM analysis_results a
            JOIN raw_articles r ON r.id = a.article_id
            WHERE a.analyzed_at > now() - interval '{hours} hours'
        """))).fetchone()

        total = stats[0] or 0
        neg = stats[1] or 0
        hot = stats[2] or 0
        neg_intensity = stats[3] or 0

        if total == 0:
            return {"alert": False, "reason": "无数据"}

        neg_ratio = neg / total

        # 热点负面详情
        hot_neg = (await s.execute(text(f"""
            SELECT r.title, r.source, a.primary_emotion, a.intensity, a.domain
            FROM analysis_results a
            JOIN raw_articles r ON r.id = a.article_id
            WHERE a.sentiment = 'negative' AND a.is_hot = true
              AND a.analyzed_at > now() - interval '{hours} hours'
            ORDER BY a.intensity DESC
            LIMIT 8
        """))).fetchall()

    # 预警条件
    triggers = []
    level = "low"

    if neg_ratio >= 0.5:
        triggers.append(f"负面占比 {neg_ratio:.0%} (>50%)")
        level = "high"
    elif neg_ratio >= 0.35:
        triggers.append(f"负面占比 {neg_ratio:.0%} (>35%)")
        level = "medium"

    if neg_intensity >= 7:
        triggers.append(f"负面强度 {neg_intensity}/10 (≥7)")
        if level != "high":
            level = "medium"

    if hot > 5:
        triggers.append(f"热点负面 {hot} 条 (>5)")
        if level == "low":
            level = "medium"

    if not triggers:
        return {"alert": False, "neg_ratio": neg_ratio, "total": total, "neg": neg}

    # 生成预警消息
    hot_lines = "\n".join(
        f"  [{r[1]}] {r[0][:40]} | {r[2]}(I={r[3]})"
        for r in hot_neg[:5]
    )

    # AI 总结
    ai_summary = ""
    try:
        items_text = "\n".join(r[0][:60] for r in hot_neg[:8])
        ai_summary = await chat(
            f"以下负面舆情需要关注，请用1-2句话总结核心风险并给出行动建议：\n{items_text}",
            temperature=0.2,
        )
    except:
        ai_summary = "负面舆情增多，建议关注热点发展"

    alert_msg = f"""🚨 舆情预警 [{level.upper()}]

{' | '.join(triggers)}
近{hours}小时: {total}条 / 负面{neg}条({neg_ratio:.0%})

热点负面:
{hot_lines}

分析:
{ai_summary[:200]}
"""

    return {
        "alert": True,
        "level": level,
        "triggers": triggers,
        "neg_ratio": round(neg_ratio, 3),
        "total": total,
        "neg": neg,
        "message": alert_msg,
        "hot_items": [{"title": r[0], "source": r[1], "emotion": r[2], "intensity": r[3], "domain": r[4]} for r in hot_neg],
    }


async def _test():
    result = await check_alerts(6)
    if result["alert"]:
        print(f"预警 [{result['level']}] - {', '.join(result['triggers'])}")
        print(result["message"])
    else:
        print(f"无预警 — 负面率 {result.get('neg_ratio', 0):.0%}")


if __name__ == "__main__":
    asyncio.run(_test())
