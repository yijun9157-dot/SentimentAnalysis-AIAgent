"""
基于 Playwright 持久化登录的采集器 — 小红书 + 知乎
首次运行需手动扫码 → cookie 保存到 ~/.hermes/browser_state/
之后全自动
"""
import asyncio, json, hashlib, os, shutil
from pathlib import Path
from datetime import datetime
from services.scraper import Article

STATE_DIR = Path.home() / ".hermes" / "browser_state"
STATE_DIR.mkdir(parents=True, exist_ok=True)

XHS_STATE = STATE_DIR / "xhs_state.json"
ZHIHU_STATE = STATE_DIR / "zhihu_state.json"


def _browser_args():
    return [
        "--disable-blink-features=AutomationControlled",
        "--disable-features=IsolateOrigins,site-per-process",
    ]


# ═══════════════════════════════════════════
# 小红书
# ═══════════════════════════════════════════

async def _xhs_login_if_needed(context, page) -> bool:
    """检查登录状态，未登录则提示用户扫码"""
    await page.goto("https://www.xiaohongshu.com", timeout=30000, wait_until="domcontentloaded")
    await page.wait_for_timeout(3000)

    logged_in = await page.evaluate("""() => {
        const cookies = document.cookie;
        return cookies.includes('web_session') || cookies.includes('a1');
    }""")

    if logged_in:
        return True

    # 需要登录
    await page.goto("https://www.xiaohongshu.com/explore", timeout=30000, wait_until="domcontentloaded")
    print("\n📱 请在浏览器中扫码登录小红书，完成后按 Enter...")
    input()
    await page.wait_for_timeout(2000)
    return True


async def xhs_search(keyword: str, limit: int = 15) -> list[Article]:
    """小红书搜索 — Playwright 持久化登录"""
    from playwright.async_api import async_playwright

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False, args=_browser_args())
        context = await browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        )
        page = await context.new_page()
        await page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
            delete navigator.__proto__.webdriver;
        """)

        # 尝试加载保存的登录态
        if XHS_STATE.exists():
            try:
                with open(XHS_STATE) as f:
                    cookies = json.load(f)
                await context.add_cookies(cookies)
            except: pass

        # 检查登录状态 — 用页面元素判断
        logged_in = await page.evaluate("""() => {
            return !!document.querySelector('[class*="user"], .login-btn-hidden, .side-bar-user');
        }""")

        if not logged_in:
            logged_in = any(c["name"] == "web_session" for c in cookies) if cookies else False

        if not logged_in:
            print("  ⚠️ 小红书未登录，请先运行: python scripts/login_platforms.py")
            await browser.close()
            return []

        # 保存登录态
        cookies = await context.cookies()
        with open(XHS_STATE, "w") as f:
            json.dump(cookies, f)

        # 搜索
        url = f"https://www.xiaohongshu.com/search_result?keyword={keyword}&source=web_search_result_notes"
        await page.goto(url, timeout=30000, wait_until="domcontentloaded")
        await page.wait_for_timeout(4000)

        # 滚动加载更多
        for _ in range(3):
            await page.evaluate("window.scrollBy(0, 800)")
            await page.wait_for_timeout(1500)

        items = await page.evaluate(f"""() => {{
            const cards = document.querySelectorAll('section.note-item, [class*="noteItem"], a[href*="/explore/"]');
            const results = [];
            cards.forEach(card => {{
                const titleEl = card.querySelector('.title, [class*="title"], span');
                const authorEl = card.querySelector('.author .name, [class*="author"] [class*="name"]');
                const link = card.href || card.querySelector('a[href*="/explore/"]')?.href;
                const title = titleEl?.textContent?.trim();
                if (title && title.length > 2 && title.length < 200 && !results.find(r => r.title === title)) {{
                    results.push({{ title, author: authorEl?.textContent?.trim() || '', url: link || '' }});
                }}
            }});
            return results.slice(0, {limit});
        }}""")

        await browser.close()

        return [
            Article(source="xhs", source_id=f"xhs_{hashlib.md5(i['title'].encode()).hexdigest()[:12]}",
                    title=i["title"][:80], author=i.get("author", ""), url=i.get("url", ""))
            for i in items
        ]


# ═══════════════════════════════════════════
# 知乎
# ═══════════════════════════════════════════

async def zhihu_hot(limit: int = 15) -> list[Article]:
    """知乎热榜 — Playwright 持久化登录"""
    from playwright.async_api import async_playwright

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False, args=_browser_args())
        context = await browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        )
        page = await context.new_page()

        # 加载保存的登录态
        if ZHIHU_STATE.exists():
            try:
                with open(ZHIHU_STATE) as f:
                    cookies = json.load(f)
                await context.add_cookies(cookies)
            except: pass

        await page.goto("https://www.zhihu.com/hot", timeout=30000, wait_until="domcontentloaded")
        await page.wait_for_timeout(4000)

        # 检查是否需要登录
        # 检查是否需要登录
        need_login = await page.evaluate("""() => {
            return !document.querySelector('.HotList-item, [class*="HotList"]');
        }""")
        if need_login:
            print("  ⚠️ 知乎未登录，请先运行: python scripts/login_platforms.py")
            await browser.close()
            return []

        # 保存登录态
        cookies = await context.cookies()
        with open(ZHIHU_STATE, "w") as f:
            json.dump(cookies, f)

        # 提取热榜
        items = await page.evaluate(f"""() => {{
            const items = document.querySelectorAll('.HotList-item, [class*="HotList-item"]');
            const results = [];
            items.forEach(item => {{
                const titleEl = item.querySelector('h2, [class*="title"]');
                const linkEl = item.querySelector('a');
                const title = titleEl?.textContent?.trim();
                if (title && title.length > 2) {{
                    results.push({{ title, url: linkEl?.href || '' }});
                }}
            }});
            return results.slice(0, {limit});
        }}""")

        await browser.close()

        return [
            Article(source="zhihu", source_id=f"zh_{i}",
                    title=item["title"][:80], url=item.get("url", ""))
            for i, item in enumerate(items)
        ]
