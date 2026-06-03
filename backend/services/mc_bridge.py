"""
MediaCrawler 集成桥 — 优先使用 MediaCrawler，失败则回退自有采集器
"""
import sys, asyncio, hashlib, httpx, json
from datetime import datetime

from services.scraper import Article, HEADERS

# ═══════════════════════════════════════════
# 小红书 — MediaCrawler 签名 + 搜索
# ═══════════════════════════════════════════

async def xhs_search_mc(keyword: str, limit: int = 15) -> list[Article]:
    """小红书搜索 — 使用本地签名算法"""
    try:
        from services.xhs_sign import xhs_sign

        uri = "/api/sns/web/v1/search/notes"
        payload = {
            "keyword": keyword, "page": 1, "page_size": limit,
            "search_id": hashlib.md5(keyword.encode()).hexdigest()[:16],
            "sort": "general", "note_type": 0,
        }
        import json
        data_str = json.dumps(payload, separators=(',', ':'))
        headers_sign = xhs_sign(uri, data_str)

        async with httpx.AsyncClient(timeout=15) as c:
            resp = await c.post(
                f"https://edith.xiaohongshu.com{uri}",
                json=payload,
                headers={
                    **HEADERS, **headers_sign,
                    "Referer": "https://www.xiaohongshu.com",
                    "Content-Type": "application/json;charset=UTF-8",
                },
            )
            data = resp.json()
        items = data.get("data", {}).get("items", [])

        return [
            Article(
                source="xhs", source_id=f"xhs_{n.get('id', '')}",
                title=n.get("note_card", {}).get("display_title", "")[:80],
                content=n.get("note_card", {}).get("desc", ""),
                author=n.get("note_card", {}).get("user", {}).get("nickname", ""),
                url=f"https://www.xiaohongshu.com/explore/{n.get('id', '')}",
                publish_time=datetime.fromtimestamp(n.get("note_card", {}).get("time", 0) / 1000)
                    if n.get("note_card", {}).get("time") else datetime.now(),
            )
            for n in items if n.get("note_card", {}).get("display_title")
        ][:limit]
    except Exception as e:
        print(f"  ⚠️ MediaCrawler XHS 失败: {e}, 回退统一采集器")
        from services.mediacrawler_adapter import xiaohongshu_search
        return await xiaohongshu_search(keyword, limit)


# ═══════════════════════════════════════════
# 全源统一采集 — MediaCrawler优先
# ═══════════════════════════════════════════

async def unified_collect(limit: int = 10, include_xhs: bool = True) -> list[Article]:
    """全源采集 — MediaCrawler 支持的平台优先使用，否则用自有采集器"""
    from services.scraper import (
        weibo_hot, bilibili_hot, douyin_hot, finance_news_cls,
        xueqiu_hot, wallstreetcn_live, jin10_flash,
        concept_board_hot, stock_top_gainers, github_trending,
    )
    from services.mediacrawler_adapter import zhihu_hot as zhihu_hot_api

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

    if include_xhs:
        try:
            from services.browser_auth_collect import xhs_search
            tasks.append(("xhs", xhs_search("热点", limit)))
        except:
            from services.mediacrawler_adapter import xiaohongshu_search
            tasks.append(("xhs", xiaohongshu_search("热点", limit)))
    # 知乎: 轻量API优先（Docker兼容）
    from services.mediacrawler_adapter import zhihu_hot as zhihu_hot_api
    tasks.append(("zhihu", zhihu_hot_api(limit)))

    results = await asyncio.gather(*[t[1] for t in tasks], return_exceptions=True)

    all_articles = []
    for i, (name, _) in enumerate(tasks):
        r = results[i]
        if isinstance(r, Exception):
            print(f"  ⚠️ {name}: {r}")
            continue
        all_articles.extend(r)
        print(f"  ✅ {name}: {len(r)} 条")

    # 去重
    seen, unique = set(), []
    for a in all_articles:
        h = hashlib.md5(a.title.encode()).hexdigest()
        if h not in seen:
            seen.add(h); unique.append(a)

    print(f"  📊 去重后: {len(unique)} 条")
    return unique


# ═══════════════════════════════════════════
# 测试
# ═══════════════════════════════════════════
async def _test():
    print("=== 小红书 MediaCrawler 签名测试 ===")
    items = await xhs_search_mc("科技", 3)
    for a in items:
        print(f"  [{a.author}] {a.title[:50]}")
    print(f"  共 {len(items)} 条")


if __name__ == "__main__":
    asyncio.run(_test())
