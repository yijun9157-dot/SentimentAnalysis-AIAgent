"""
小红书采集器 — MediaCrawler 子进程方式
绕过 MediaCrawler 的依赖问题，直接调用其 Python 环境
"""
import asyncio, json, hashlib, subprocess, sys, os
from datetime import datetime
from pathlib import Path
from services.scraper import Article

MC_PATH = Path(__file__).parent.parent.parent / "MediaCrawler"


async def _run_mc_crawler(platform: str, keyword: str, limit: int = 15) -> list[dict]:
    """运行 MediaCrawler 子进程并解析输出"""
    cmd = [
        sys.executable, "-m", "media_platform." + platform + ".core",
        "--keyword", keyword, "--limit", str(limit),
    ]

    # 尝试用 main.py 入口
    main_cmd = [
        sys.executable, "main.py",
        "--platform", platform,
        "--type", "search",
        "--keywords", keyword,
    ]

    env = {**os.environ, "PYTHONPATH": str(MC_PATH)}

    try:
        proc = await asyncio.create_subprocess_exec(
            *main_cmd,
            cwd=str(MC_PATH),
            env=env,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=60)
        output = stdout.decode("utf-8", errors="ignore")

        # 尝试从输出提取 JSON
        results = []
        for line in output.split("\n"):
            line = line.strip()
            if line.startswith("{") and "title" in line:
                try:
                    results.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
        return results
    except Exception as e:
        print(f"  ⚠️ MediaCrawler 子进程失败: {e}")
        return []


async def xhs_search(keyword: str, limit: int = 15) -> list[Article]:
    """小红书搜索 — MediaCrawler 优先，失败回退自有签名"""
    # 方案1: 尝试自有签名算法
    try:
        from services.mc_bridge import xhs_search_mc
        articles = await xhs_search_mc(keyword, limit)
        if articles:
            print(f"  ✅ 小红书(自有签名): {len(articles)} 条")
            return articles
    except Exception as e:
        print(f"  ⚠️ 自有签名: {e}")

    # 方案2: MediaCrawler 子进程
    try:
        results = await _run_mc_crawler("xhs", keyword, limit)
        if results:
            articles = [
                Article(
                    source="xhs", source_id=f"xhs_{r.get('note_id', r.get('id', ''))}",
                    title=r.get("title", r.get("display_title", ""))[:80],
                    content=r.get("desc", r.get("content", "")),
                    author=r.get("user", {}).get("nickname", r.get("author", "")),
                    url=r.get("url", f"https://www.xiaohongshu.com/explore/{r.get('note_id', '')}"),
                )
                for r in results if r.get("title") or r.get("display_title")
            ][:limit]
            print(f"  ✅ 小红书(MediaCrawler): {len(articles)} 条")
            return articles
    except Exception as e:
        print(f"  ⚠️ MediaCrawler: {e}")

    print(f"  ❌ 小红书: 所有方案失败")
    return []


# ═══════════════════════════════════════════
# 测试
# ═══════════════════════════════════════════
async def _test():
    items = await xhs_search("科技", 3)
    for a in items:
        print(f"  [{a.source}] {a.title[:50]}")


if __name__ == "__main__":
    asyncio.run(_test())
