"""
数据管道: 采集 → 分析 → 存储 → 入库
用法:
  python scripts/run_pipeline.py bilibili
  python scripts/run_pipeline.py finance
  python scripts/run_pipeline.py all
"""
import asyncio
import json
import sys
from datetime import datetime

sys.path.insert(0, "../..")

from services.scraper import bilibili_hot, finance_news_cls, weibo_hot, douyin_hot, xueqiu_hot, wallstreetcn_live, jin10_flash, concept_board_hot, billboard_top, stock_top_gainers, Article
from services.deepseek_client import analyze_sentiment, extract_entities
from db.database import async_session
from db.models import RawArticle, AnalysisResult
from sqlalchemy import select


async def fetch_articles(source: str, limit: int = 10) -> list[Article]:
    """数据采集层"""
    scrapers = {
        "bilibili": lambda: bilibili_hot(limit),
        "finance": lambda: finance_news_cls(limit),
        "weibo": lambda: weibo_hot(limit),
        "douyin": lambda: douyin_hot(limit),
        "xueqiu": lambda: xueqiu_hot(limit),
        "wallstreetcn": lambda: wallstreetcn_live(limit),
        "jin10": lambda: jin10_flash(limit),
        "concept": lambda: concept_board_hot(limit),
        "billboard": lambda: billboard_top(limit),
        "gainers": lambda: stock_top_gainers(limit),
    }
    if source not in scrapers:
        raise ValueError(f"未知数据源: {source}")
    return await scrapers[source]()


async def analyze_article(article: Article) -> dict:
    """单篇文章分析 — 情感 + 实体"""
    text = f"{article.title}\n{article.content}" if article.content else article.title
    sentiment, entities = await asyncio.gather(
        analyze_sentiment(text),
        extract_entities(text),
    )
    return {
        "sentiment": sentiment["sentiment"],
        "score": sentiment["score"],
        "entities": entities,
    }


async def run_pipeline(source: str = "bilibili", limit: int = 10):
    """
    主管道: 采集 → 分析 → 存储
    """
    print(f"\n{'='*50}")
    print(f"管道启动: {source} (limit={limit})")
    print(f"{'='*50}")

    # ── 1. 采集 ──
    print(f"\n[1/3] 采集 {source}...")
    articles = await fetch_articles(source, limit)
    print(f"  ✅ 获取 {len(articles)} 条")

    if not articles:
        return []

    # ── 2. 分析 ──
    print(f"\n[2/3] 分析 ({len(articles)} 条)...")
    results = []
    for i, art in enumerate(articles, 1):
        try:
            r = await analyze_article(art)
            results.append({"article": art, "analysis": r})
            print(f"  [{i}/{len(articles)}] {r['sentiment']:8s} ({r['score']:+.2f}) | {art.title[:35]}")
        except Exception as e:
            print(f"  [{i}/{len(articles)}] ❌ 失败: {e}")

    # ── 3. 存储 ──
    print(f"\n[3/3] 入库...")
    saved = 0
    async with async_session() as session:
        for item in results:
            art = item["article"]
            d = art.to_dict()

            # 检查去重
            existing = await session.execute(
                select(RawArticle).where(
                    RawArticle.source == d["source"],
                    RawArticle.source_id == d["source_id"],
                )
            )
            if existing.scalar():
                continue

            row = RawArticle(
                source=d["source"],
                source_id=d["source_id"],
                url=d.get("url"),
                title=d["title"][:500],
                content=d.get("content", "")[:5000],
                author=d.get("author"),
                publish_time=datetime.fromisoformat(d["publish_time"]),
                content_hash=d["content_hash"],
            )
            session.add(row)
            await session.flush()

            a = item["analysis"]
            session.add(AnalysisResult(
                article_id=row.id,
                sentiment=a["sentiment"],
                sentiment_score=a["score"],
                entities=a["entities"],
            ))
            saved += 1

        await session.commit()
    print(f"  ✅ 入库 {saved} 条 (跳过 {len(results)-saved} 条重复)")

    print(f"\n{'='*50}")
    print(f"管道完成: {saved}/{len(articles)} 条已入库")
    print(f"{'='*50}\n")
    return results


if __name__ == "__main__":
    source = sys.argv[1] if len(sys.argv) > 1 else "bilibili"
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    asyncio.run(run_pipeline(source, limit))
