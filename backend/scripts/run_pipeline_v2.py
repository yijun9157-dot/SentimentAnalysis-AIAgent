"""
升级版管道: 深度采集 → 多维情绪分析 → 存储
用法: python scripts/run_pipeline_v2.py [bilibili|weibo|douyin|finance|all] [limit]
"""
import asyncio
import json
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))

from services.scraper import bilibili_hot, finance_news_cls, weibo_hot, douyin_hot, Article
from services.deep_scraper import collect_all
from services.mc_bridge import unified_collect, xhs_search_mc
from services.emotion_analyzer import analyze_emotion_deep
from db.database import async_session
from db.models import RawArticle, AnalysisResult
from sqlalchemy import select


async def fetch_articles(source: str, limit: int = 20) -> list[Article]:
    scrapers = {
        "bilibili": lambda: bilibili_hot(limit),
        "finance": lambda: finance_news_cls(limit),
        "weibo": lambda: weibo_hot(limit),
        "douyin": lambda: douyin_hot(limit),
        "all": lambda: unified_collect(limit),
    }
    if source not in scrapers:
        raise ValueError(f"未知: {source}")
    return await scrapers[source]()


async def run_pipeline_v2(source: str = "all", limit: int = 20):
    print(f"\n{'='*55}")
    print(f"管道 V2: {source} (limit={limit}) — 多维情绪分析")
    print(f"{'='*55}")

    # 1. 采集
    print(f"\n[1/4] 深度采集 {source}...")
    articles = await fetch_articles(source, limit)
    print(f"  ✅ 获取 {len(articles)} 条")
    if not articles:
        return []

    # 2. 多维分析
    print(f"\n[2/4] 多维情绪分析 ({len(articles)} 条)...")
    results = []
    for i, art in enumerate(articles, 1):
        try:
            text = f"{art.title}\n{art.content}" if art.content else art.title
            emotion = await analyze_emotion_deep(text)
            results.append({"article": art, "emotion": emotion})
            hot_icon = "🔥" if emotion.get("is_hot") else "  "
            print(f"  [{i:2d}/{len(articles)}] {hot_icon} {emotion.get('primary_emotion','?'):12s} "
                  f"I={emotion.get('intensity',0)} {emotion.get('domain','?'):12s} | {art.title[:30]}")
        except Exception as e:
            print(f"  [{i:2d}/{len(articles)}] ❌ {e}")

    # 3. 入库
    print(f"\n[3/4] 入库...")
    saved = 0
    async with async_session() as session:
        for item in results:
            art = item["article"]
            d = art.to_dict()
            e = item["emotion"]

            existing = await session.execute(
                select(RawArticle).where(
                    RawArticle.source == d["source"],
                    RawArticle.source_id == d["source_id"],
                )
            )
            if existing.scalar():
                continue

            row = RawArticle(
                source=d["source"], source_id=d["source_id"],
                url=d.get("url"), title=d["title"][:500],
                content=d.get("content", "")[:5000],
                author=d.get("author"),
                publish_time=datetime.fromisoformat(d["publish_time"]),
                content_hash=d["content_hash"],
            )
            session.add(row)
            await session.flush()

            session.add(AnalysisResult(
                article_id=row.id,
                sentiment=e.get("sentiment", "neutral"),
                sentiment_score=e.get("sentiment_score", 0),
                entities=[],
                primary_emotion=e.get("primary_emotion", "neutral"),
                intensity=e.get("intensity", 1),
                domain=e.get("domain", "other"),
                is_hot=e.get("is_hot", False),
                keywords=e.get("keywords", []),
                summary_zh=e.get("summary_zh", ""),
            ))
            saved += 1

        await session.commit()

    # 4. 统计
    print(f"\n[4/4] 统计")
    async with async_session() as session:
        from sqlalchemy import text
        emotion_stats = (await session.execute(text("""
            SELECT primary_emotion, count(*) as cnt
            FROM analysis_results WHERE analyzed_at > now() - interval '1 hour'
            GROUP BY primary_emotion ORDER BY cnt DESC
        """))).fetchall()
        domain_stats = (await session.execute(text("""
            SELECT domain, count(*) as cnt
            FROM analysis_results WHERE analyzed_at > now() - interval '1 hour'
            GROUP BY domain ORDER BY cnt DESC
        """))).fetchall()

        print("  近1小时情绪分布:")
        for r in emotion_stats:
            print(f"    {r[0]:12s} {r[1]:3d}")

        print("  近1小时领域分布:")
        for r in domain_stats:
            print(f"    {r[0]:12s} {r[1]:3d}")

    print(f"\n{'='*55}")
    print(f"完成: {saved}/{len(articles)} 条入库 | 总数据已有 {saved} 条新记录")
    print(f"{'='*55}\n")
    return results


if __name__ == "__main__":
    source = sys.argv[1] if len(sys.argv) > 1 else "all"
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 15
    asyncio.run(run_pipeline_v2(source, limit))
