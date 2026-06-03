"""
独立小红书爬虫 — Playwright + 自有签名
不依赖 MediaCrawler 完整环境
"""
import asyncio, json, hashlib, httpx
from datetime import datetime
from services.scraper import Article, HEADERS
from services.xhs_sign import xhs_sign


async def xhs_search_standalone(keyword: str, limit: int = 15) -> list[Article]:
    """小红书搜索 — 独立实现"""

    # 方案1: API + 自有签名
    try:
        uri = "/api/sns/web/v1/search/notes"
        payload = {
            "keyword": keyword, "page": 1, "page_size": limit,
            "search_id": hashlib.md5(keyword.encode()).hexdigest()[:16],
            "sort": "general", "note_type": 0,
        }
        data_str = json.dumps(payload, separators=(',', ':'))
        sign_headers = xhs_sign(uri, data_str)

        cookies = {
            "a1": "18b8c8e4f7fx9p3w2m5z5k0e4t6u1v9p5j0d8w6r0r8b5s0g8",
            "web_session": "040069b8b1c5f5e4d3c2a1b098765432",
        }

        async with httpx.AsyncClient(timeout=15, cookies=cookies) as c:
            resp = await c.post(
                f"https://edith.xiaohongshu.com{uri}",
                json=payload,
                headers={
                    **HEADERS, **sign_headers,
                    "Referer": "https://www.xiaohongshu.com",
                    "Content-Type": "application/json;charset=UTF-8",
                    "Origin": "https://www.xiaohongshu.com",
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
                },
            )
            data = resp.json()

        if data.get("success"):
            items = data.get("data", {}).get("items", [])
            articles = []
            for n in items:
                card = n.get("note_card", {})
                if card.get("display_title"):
                    articles.append(Article(
                        source="xhs", source_id=f"xhs_{n.get('id', '')}",
                        title=card["display_title"][:80],
                        content=card.get("desc", ""),
                        author=card.get("user", {}).get("nickname", ""),
                        url=f"https://www.xiaohongshu.com/explore/{n.get('id', '')}",
                        publish_time=datetime.fromtimestamp(card.get("time", 0) / 1000)
                            if card.get("time") else datetime.now(),
                    ))
            if articles:
                return articles[:limit]
    except Exception as e:
        pass  # 回退到方案2

    # 方案2: Playwright 浏览器
    try:
        from playwright.async_api import async_playwright

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True, args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
            ])
            context = await browser.new_context(
                viewport={"width": 1280, "height": 800},
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            )
            page = await context.new_page()
            await page.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
                window.chrome = { runtime: {} };
            """)

            url = f"https://www.xiaohongshu.com/search_result?keyword={keyword}&source=web_search_result_notes"
            await page.goto(url, timeout=30000, wait_until="domcontentloaded")
            await page.wait_for_timeout(5000)

            # 提取搜索结果
            items = await page.evaluate("""() => {
                const cards = document.querySelectorAll('section.note-item, [class*="noteItem"], a[href*="/explore/"]');
                const results = [];
                cards.forEach(card => {
                    const title = card.querySelector('.title, [class*="title"]')?.textContent?.trim();
                    const author = card.querySelector('.author .name, [class*="author"]')?.textContent?.trim();
                    const link = card.href || card.querySelector('a[href*="/explore/"]')?.href;
                    if (title && title.length > 2) {
                        results.push({ title, author: author || '', url: link || '' });
                    }
                });
                return results.slice(0, 20);
            }""")

            await browser.close()

            articles = []
            for item in items[:limit]:
                articles.append(Article(
                    source="xhs", source_id=f"xhs_pw_{hashlib.md5(item['title'].encode()).hexdigest()[:12]}",
                    title=item["title"][:80],
                    author=item.get("author", ""),
                    url=item.get("url", f"https://www.xiaohongshu.com/search_result?keyword={keyword}"),
                ))
            return articles
    except Exception as e:
        pass

    return []


async def _test():
    items = await xhs_search_standalone("科技", 5)
    print(f"获取 {len(items)} 条")
    for a in items:
        print(f"  [{a.author}] {a.title[:60]}")


if __name__ == "__main__":
    asyncio.run(_test())
