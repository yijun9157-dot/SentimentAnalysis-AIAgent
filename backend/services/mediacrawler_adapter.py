"""
MediaCrawler 集成适配器 + 新数据源 (小红书/知乎)
"""
import asyncio
import hashlib
import httpx
from datetime import datetime
from services.scraper import Article, HEADERS


# ═══════════════════════════════════════════
# 小红书 — 搜索接口
# ═══════════════════════════════════════════

async def xiaohongshu_search(keyword: str, limit: int = 15) -> list[Article]:
    """小红书搜索 — 公开搜索API"""
    url = "https://edith.xiaohongshu.com/api/sns/web/v1/search/notes"
    payload = {
        "keyword": keyword, "page": 1, "page_size": limit,
        "search_id": hashlib.md5(keyword.encode()).hexdigest()[:16],
        "sort": "general", "note_type": 0,
    }
    headers = {
        **HEADERS,
        "Referer": "https://www.xiaohongshu.com",
        "Content-Type": "application/json;charset=UTF-8",
        "Origin": "https://www.xiaohongshu.com",
    }
    async with httpx.AsyncClient(headers=headers, timeout=15) as c:
        resp = await c.post(url, json=payload)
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


# ═══════════════════════════════════════════
# 知乎 — 热榜 API
# ═══════════════════════════════════════════

async def zhihu_hot(limit: int = 15) -> list[Article]:
    """知乎热榜 — 多API备选"""
    articles = []

    # 方案1: 主API (需cookie)
    try:
        from services.cookies_config import ZHIHU_READY, ZHIHU_COOKIES
        cookies = {}
        if ZHIHU_READY and ZHIHU_COOKIES:
            import json
            for c in json.loads(ZHIHU_COOKIES):
                cookies[c["name"]] = c["value"]

        url = "https://www.zhihu.com/api/v3/feed/topstory/hot-lists/total"
        async with httpx.AsyncClient(
            headers={**HEADERS, "Referer": "https://www.zhihu.com"},
            cookies=cookies, timeout=15
        ) as c:
            resp = await c.get(url, params={"limit": min(limit, 50), "desktop": "true"})
            data = resp.json()
        items = data.get("data", [])
        if items:
            for t in items[:limit]:
                if t.get("target", {}).get("title"):
                    articles.append(Article(
                        source="zhihu", source_id=f"zh_{t['target']['id']}",
                        title=t["target"]["title"][:80],
                        content=t.get("target", {}).get("excerpt", ""),
                        url=f"https://www.zhihu.com/question/{t['target']['id']}",
                    ))
            return articles
    except Exception:
        pass

    # 方案2: 热榜HTML解析 (无需cookie)
    try:
        import re
        async with httpx.AsyncClient(headers=HEADERS, timeout=15) as c:
            resp = await c.get("https://www.zhihu.com/hot")
            html = resp.text
        titles = re.findall(r'"titleArea"[^}]*"text":"([^"]+)"', html)
        urls = re.findall(r'"link"[^}]*"url":"([^"]+)"', html)
        for i, t in enumerate(titles[:limit]):
            articles.append(Article(
                source="zhihu", source_id=f"zh_html_{i}",
                title=t[:80],
                url=urls[i] if i < len(urls) else "https://www.zhihu.com/hot",
            ))
    except Exception:
        pass

    return articles[:limit]


# ═══════════════════════════════════════════
# 测试
# ═══════════════════════════════════════════

async def _test():
    print("=== 知乎热榜 ===")
    zh = await zhihu_hot(5)
    for a in zh:
        print(f"  {a.title[:50]}")

    print("\n=== 小红书搜索: 舆情 ===")
    xhs = await xiaohongshu_search("舆情分析", 5)
    for a in xhs:
        print(f"  [{a.author}] {a.title[:50]}")


if __name__ == "__main__":
    asyncio.run(_test())
