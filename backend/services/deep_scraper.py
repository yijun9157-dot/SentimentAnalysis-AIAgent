"""
全源深度采集 — 10个数据源一键采集
"""
import asyncio, hashlib
from services.scraper import (
    Article, weibo_hot, bilibili_hot, douyin_hot, finance_news_cls,
    xueqiu_hot, wallstreetcn_live, jin10_flash,
    concept_board_hot, stock_top_gainers, github_trending,
)


async def collect_all(limit: int = 10) -> list[Article]:
    """全源采集 — 10个数据源并行"""
    tasks = [
        ("weibo", weibo_hot(limit)),
        ("bilibili", bilibili_hot(limit)),
        ("douyin", douyin_hot(limit)),
        ("finance", finance_news_cls(limit)),
        ("xueqiu", xueqiu_hot(limit)),
        ("wallstreetcn", wallstreetcn_live(limit)),
        ("jin10", jin10_flash(limit)),
        ("concept", concept_board_hot(limit)),
        ("gainers", stock_top_gainers(limit)),
        ("github", github_trending(limit=limit)),
    ]

    results = await asyncio.gather(
        *[t[1] for t in tasks], return_exceptions=True
    )

    all_articles = []
    for i, (name, _) in enumerate(tasks):
        r = results[i]
        if isinstance(r, Exception):
            print(f"  ⚠️ {name}: {r}")
            continue
        all_articles.extend(r)
        print(f"  ✅ {name}: {len(r)} 条")

    # 去重
    seen = set()
    unique = []
    for a in all_articles:
        h = hashlib.md5(a.title.encode()).hexdigest()
        if h not in seen:
            seen.add(h)
            unique.append(a)

    print(f"  📊 去重后: {len(unique)} 条")
    return unique
