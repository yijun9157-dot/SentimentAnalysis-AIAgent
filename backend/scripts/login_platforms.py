"""
登录脚本 v2 — 文件信号方式
运行: python scripts/login_platforms.py
扫码完成后创建完成文件: echo done > ~/.hermes/browser_state/xhs_ready
"""
import asyncio, json, os
from pathlib import Path
from playwright.async_api import async_playwright

STATE_DIR = Path.home() / ".hermes" / "browser_state"
STATE_DIR.mkdir(parents=True, exist_ok=True)

PLATFORMS = {
    "xhs": {
        "url": "https://www.xiaohongshu.com/explore",
        "state": STATE_DIR / "xhs_state.json",
        "ready": STATE_DIR / "xhs_ready",
        "check": "web_session",
    },
    "zhihu": {
        "url": "https://www.zhihu.com",
        "state": STATE_DIR / "zhihu_state.json",
        "ready": STATE_DIR / "zhihu_ready",
        "check": "z_c0",
    },
}


async def login_platform(name: str, c: dict):
    print(f"\n  [{name.upper()}] 打开浏览器...")
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(viewport={"width": 1280, "height": 800})
        page = await context.new_page()

        # 加载已有 cookie
        if c["state"].exists():
            with open(c["state"]) as f:
                await context.add_cookies(json.load(f))

        await page.goto(c["url"], timeout=30000)
        await page.wait_for_timeout(3000)

        logged_in = await page.evaluate(f"() => document.cookie.includes('{c['check']}')")
        if logged_in:
            print(f"  ✅ 已有登录态，跳过")
        else:
            # 清除旧的就绪标记
            c["ready"].unlink(missing_ok=True)
            print(f"  📱 请扫码登录 {name}")
            print(f"  扫码完成后，执行: echo done > {c['ready']}")
            print(f"  等待中...")

            # 等 120 秒或就绪文件出现
            for _ in range(120):
                if c["ready"].exists():
                    break
                await asyncio.sleep(1)
            else:
                print(f"  ⚠️ 超时，跳过")
                await browser.close()
                return

            await page.wait_for_timeout(2000)

        cookies = await context.cookies()
        with open(c["state"], "w") as f:
            json.dump(cookies, f, ensure_ascii=False)
        print(f"  💾 保存 {len(cookies)} 条 cookie → {c['state']}")

        await browser.close()


async def main():
    for name, c in PLATFORMS.items():
        await login_platform(name, c)
    print(f"\n✅ 登录脚本完成")


if __name__ == "__main__":
    asyncio.run(main())
