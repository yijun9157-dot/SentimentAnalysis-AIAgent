"""
数据采集器 — B站 / 财经新闻 / RSS
每个采集器返回统一结构: [{source, source_id, title, content, author, url, publish_time}]
"""
import asyncio
import hashlib
import httpx
from datetime import datetime, timedelta
from dataclasses import dataclass, field


@dataclass
class Article:
    source: str
    source_id: str
    title: str
    content: str = ""
    author: str = ""
    url: str = ""
    publish_time: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> dict:
        d = {k: v for k, v in self.__dict__.items() if v}
        d["content_hash"] = hashlib.sha256(self.content.encode()).hexdigest()
        d["publish_time"] = self.publish_time.isoformat()
        return d


HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}


# ═══════════════════════════════════════════
# B站采集器
# ═══════════════════════════════════════════

async def bilibili_hot(limit: int = 20) -> list[Article]:
    """B站热门视频"""
    url = f"https://api.bilibili.com/x/web-interface/popular?ps={limit}"
    async with httpx.AsyncClient(headers=HEADERS) as c:
        data = (await c.get(url)).json()["data"]["list"]

    return [
        Article(
            source="bilibili", source_id=f"bv_{v['bvid']}",
            title=v["title"], content=v.get("desc", ""),
            author=v["owner"]["name"],
            url=f"https://www.bilibili.com/video/{v['bvid']}",
            publish_time=datetime.fromtimestamp(v["pubdate"]),
        ) for v in data
    ]


async def bilibili_search(keyword: str, limit: int = 20) -> list[Article]:
    """B站搜索"""
    url = f"https://api.bilibili.com/x/web-interface/search/type?keyword={keyword}&search_type=video&page_size={limit}"
    async with httpx.AsyncClient(headers=HEADERS) as c:
        data = (await c.get(url)).json()["data"]["result"]

    return [
        Article(
            source="bilibili", source_id=f"bv_{v['bvid']}",
            title=v["title"].replace('<em class="keyword">', '').replace('</em>', ''),
            content=v.get("description", ""),
            author=v["author"],
            url=f"https://www.bilibili.com/video/{v['bvid']}",
            publish_time=datetime.fromtimestamp(v["pubdate"]),
        ) for v in data
    ]


# ═══════════════════════════════════════════
# 财经新闻采集器
# ═══════════════════════════════════════════
# 新浪财经 / 东方财富 / 财联社 — 统一接口

FINANCE_SOURCES = {
    "cls": {   # 财联社电报
        "name": "财联社",
        "url": "https://www.cls.cn/api/sw?app=CailianpressWeb&os=web&sv=8.4.6",
        "parser": "cls",
    },
    "eastmoney_news": {  # 东方财富快讯
        "name": "东方财富",
        "url": "https://push2.eastmoney.com/api/qt/ulist.np/get?fltt=2&secids=1.000001,0.399001&fields=f2,f3,f4,f12,f14",
        "parser": "eastmoney",
    },
}


async def finance_news(source: str = "cls", limit: int = 20) -> list[Article]:
    """财经快讯 — 默认财联社"""
    cfg = FINANCE_SOURCES.get(source, FINANCE_SOURCES["cls"])

    async with httpx.AsyncClient(headers=HEADERS) as c:
        resp = await c.get(cfg["url"])
        data = resp.json()

    if cfg["parser"] == "cls":
        items = data.get("data", {}).get("roll_data", [])[:limit]
        return [
            Article(
                source="finance_cls", source_id=f"cls_{i.get('id', '')}",
                title=i.get("title", ""), content=i.get("content", i.get("brief", "")),
                url=i.get("shareurl", ""),
                publish_time=datetime.fromtimestamp(i.get("ctime", 0)),
            ) for i in items if i.get("title")
        ]

    if cfg["parser"] == "eastmoney":
        items = data.get("data", {}).get("diff", [])[:limit]
        return [
            Article(
                source="finance_eastmoney", source_id=f"em_{i.get('f12', '')}",
                title=f"{i.get('f14', '')} 涨跌幅: {i.get('f3', 0)}%",
                content=f"最新价: {i.get('f2', '')}, 涨跌: {i.get('f4', '')}",
            ) for i in items
        ]

    return []


async def finance_news_cls(limit: int = 20) -> list[Article]:
    """财经新闻 — 新浪财经 RSS + 财联社双源"""
    articles = []

    # 源1: 新浪财经 RSS (稳定)
    try:
        import xml.etree.ElementTree as ET
        async with httpx.AsyncClient(headers=HEADERS, timeout=15) as c:
            resp = await c.get("https://feed.mix.sina.com.cn/api/roll/get?pageid=153&lid=2509&k=&num=20&r=0.5")
            data = resp.json().get("result", {}).get("data", [])
        articles += [
            Article(
                source="finance_sina", source_id=f"sina_{d.get('id', '')}",
                title=d.get("title", ""), content=d.get("intro", ""),
                url=d.get("url", ""),
                publish_time=datetime.fromtimestamp(int(d.get("ctime", 0))) if d.get("ctime") else datetime.now(),
            ) for d in data
        ]
    except Exception as e:
        print(f"  ⚠️ 新浪财经: {e}")

    # 源2: 财联社 (备用)
    if len(articles) < limit:
        try:
            async with httpx.AsyncClient(headers=HEADERS, timeout=15) as c:
                resp = await c.post(
                    "https://www.cls.cn/api/sw",
                    json={"app": "CailianpressWeb", "os": "web", "sv": "8.4.6"},
                )
                items = resp.json().get("data", {}).get("roll_data", [])
            for i in items[:limit - len(articles)]:
                ctime = i.get("ctime", 0)
                articles.append(Article(
                    source="finance_cls", source_id=f"cls_{i.get('id', '')}",
                    title=i.get("title", ""), content=i.get("content", ""),
                    url=i.get("shareurl", ""),
                    publish_time=datetime.fromtimestamp(ctime) if ctime else datetime.now(),
                ))
        except Exception as e:
            print(f"  ⚠️ 财联社: {e}")

    return articles[:limit]


# ═══════════════════════════════════════════
# 微博采集器
# ═══════════════════════════════════════════

async def weibo_hot(limit: int = 20) -> list[Article]:
    """微博热搜 — 公开API"""
    url = "https://weibo.com/ajax/side/hotSearch"
    async with httpx.AsyncClient(headers={**HEADERS, "Referer": "https://weibo.com"}, timeout=15) as c:
        data = (await c.get(url)).json().get("data", {}).get("realtime", [])

    return [
        Article(
            source="weibo", source_id=f"wb_{w.get('word_scheme', w.get('word', ''))}",
            title=w.get("word", ""), content=w.get("word_scheme", w.get("word", "")),
            url=f"https://s.weibo.com/weibo?q={w.get('word', '')}",
            publish_time=datetime.now(),
        ) for w in data[:limit] if w.get("word")
    ]


# ═══════════════════════════════════════════
# 抖音采集器 (Playwright 浏览器自动化)
# ═══════════════════════════════════════════

async def douyin_hot(limit: int = 10) -> list[Article]:
    """
    抖音热搜 — 内部API + Playwright备用
    """
    articles = []

    # 方案1: 内部API (快，但不一定稳定)
    try:
        async with httpx.AsyncClient(headers={
            **HEADERS,
            "Referer": "https://www.douyin.com/hot",
        }, timeout=15) as c:
            resp = await c.get(
                "https://www.douyin.com/aweme/v1/web/hot/search/list/",
                params={"detail_list": "1"}
            )
            data = resp.json()
            items = data.get("data", {}).get("word_list", [])
            if items:
                for w in items[:limit]:
                    word = w.get("word", "")
                    articles.append(Article(
                        source="douyin", source_id=f"dy_{w.get('sentence_id', hashlib.md5(word.encode()).hexdigest()[:12])}",
                        title=word, content=f"热度: {w.get('hot_value', '')}",
                        url=f"https://www.douyin.com/search/{word}",
                    ))
                return articles
    except Exception:
        pass

    # 方案2: Playwright 浏览器 (方案1失败时)
    try:
        from playwright.async_api import async_playwright
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            await page.goto("https://www.douyin.com/hot", timeout=30000)
            await page.wait_for_timeout(6000)
            titles = await page.evaluate("""() =>
                Array.from(document.querySelectorAll('span, p, div'))
                    .filter(el => el.textContent.length > 4 && el.textContent.length < 60)
                    .map(el => el.textContent.trim())
                    .filter((v, i, a) => a.indexOf(v) === i)
                    .slice(0, 30)
            """)
            for t in titles[:limit]:
                articles.append(Article(
                    source="douyin", source_id=f"dy_{hashlib.md5(t.encode()).hexdigest()[:12]}",
                    title=t,
                    url=f"https://www.douyin.com/search/{t}",
                ))
            await browser.close()
    except Exception:
        pass

    return articles[:limit]


# ═══════════════════════════════════════════
# 雪球热帖 (社交投资平台)
# ═══════════════════════════════════════════

async def xueqiu_hot(limit: int = 20) -> list[Article]:
    """雪球热门帖子 — 需先访问首页获取 cookie"""
    import re
    async with httpx.AsyncClient(headers=HEADERS, follow_redirects=True, timeout=20) as c:
        await c.get("https://xueqiu.com")  # 获取 cookie
        resp = await c.get(
            "https://xueqiu.com/statuses/hot/listV2.json",
            params={"since_id": -1, "max_id": -1, "size": min(limit, 30)},
        )
    items = resp.json().get("items", [])

    def _clean(html: str) -> str:
        return re.sub(r"<[^>]+>", "", html).strip()

    return [
        Article(
            source="xueqiu", source_id=f"xq_{os['id']}",
            title=_clean(os.get("description", ""))[:80],
            content=_clean(os.get("description", "")),
            author=os.get("user", {}).get("screen_name", ""),
            url=f"https://xueqiu.com{os.get('target', '')}",
            publish_time=datetime.fromtimestamp(os.get("created_at", 0) / 1000) if os.get("created_at") else datetime.now(),
        )
        for s in items[:limit]
        if (os := s.get("original_status", {})) and os.get("description")
    ]


# ═══════════════════════════════════════════
# 华尔街见闻 7x24 快讯
# ═══════════════════════════════════════════

async def wallstreetcn_live(limit: int = 20) -> list[Article]:
    """华尔街见闻 7x24 全球快讯"""
    url = "https://api-one.wallstcn.com/apiv1/content/lives"
    params = {"channel": "global-channel", "client": "pc", "limit": min(limit, 50), "first_page": "true"}
    async with httpx.AsyncClient(headers=HEADERS, timeout=15) as c:
        data = (await c.get(url, params=params)).json()
    items = data.get("data", {}).get("items", [])

    return [
        Article(
            source="wallstreetcn", source_id=f"wscn_{i['id']}",
            title=i.get("title") or i.get("content_text", "")[:60],
            content=i.get("content_text", ""),
            author=i.get("author", {}).get("display_name", ""),
            url=i.get("uri", "") or f"https://wallstreetcn.com/livenews/{i['id']}",
            publish_time=datetime.fromtimestamp(i["display_time"]) if i.get("display_time") else datetime.now(),
        )
        for i in items
        if i.get("content_text")
    ][:limit]


# ═══════════════════════════════════════════
# 同花顺 (10jqka) 社区热门
# ═══════════════════════════════════════════

async def tonghuashun_discuss(limit: int = 15) -> list[Article]:
    """东方财富热门股票 — A股市场热度"""
    url = "https://push2.eastmoney.com/api/qt/clist/get"
    params = {"pn": 1, "pz": limit, "po": 1, "np": 1, "fltt": 2, "invt": 2,
              "fid": "f3", "fs": "m:0+t:6,m:0+t:80,m:1+t:2,m:1+t:23",
              "fields": "f2,f3,f4,f12,f14,f62,f184"}
    async with httpx.AsyncClient(headers=_EM_HEADERS, timeout=12) as c:
        resp = await c.get(url, params=params)
        items = resp.json().get("data", {}).get("diff", [])
    return [
        Article(
            source="stock_guba", source_id=f"guba_{i['f12']}",
            title=f"{i['f14']}({i['f12']}) 涨跌:{i.get('f3',0):.2f}% 主力:{i.get('f62',0)/1e8:.1f}亿",
            content=f"最新价:{i.get('f2','')} 涨跌额:{i.get('f4','')}",
            url=f"https://quote.eastmoney.com/{i['f12']}.html",
        ) for i in items if i.get("f14")
    ][:limit]


# ═══════════════════════════════════════════
# GitHub Trending — 技术舆情
# ═══════════════════════════════════════════

async def github_trending(language: str = "", limit: int = 15) -> list[Article]:
    """GitHub Trending — 技术领域热度风向标"""
    q = "stars:>100" + (f"+language:{language}" if language else "")
    async with httpx.AsyncClient(headers={**HEADERS, "Accept": "application/vnd.github.v3+json"}, timeout=15) as c:
        resp = await c.get("https://api.github.com/search/repositories", params={
            "q": q, "sort": "stars", "order": "desc", "per_page": limit,
        })
        data = resp.json()
    items = data.get("items", [])
    return [
        Article(
            source="github", source_id=f"gh_{i['id']}",
            title=f"{i['full_name']} ⭐{i['stargazers_count']}",
            content=i.get("description", ""), author=i["owner"]["login"],
            url=i["html_url"],
        ) for i in items
    ][:limit]


# ═══════════════════════════════════════════
# 测试入口
# ═══════════════════════════════════════════

async def jin10_flash(limit: int = 20) -> list[Article]:
    """金十数据财经快讯"""
    import re
    url = "https://flash-api.jin10.com/get_flash_list"
    params = {"channel": "-8200", "contain_object": "1", "vip": "1"}
    headers = {**HEADERS, "Referer": "https://www.jin10.com", "x-app-id": "bVBF4FyRTn5NJF5n", "x-version": "1.0.0"}
    async with httpx.AsyncClient(headers=headers, timeout=15) as c:
        data = (await c.get(url, params=params)).json()

    def _clean(html: str) -> str:
        return re.sub(r"<[^>]+>", "", html).strip()

    items = data.get("data", [])
    return [
        Article(
            source="jin10", source_id=f"j10_{i['id']}",
            title=_clean(i.get("data", {}).get("content", ""))[:80],
            content=_clean(i.get("data", {}).get("content", "")),
            url=i.get("data", {}).get("link", ""),
            publish_time=_parse_time(i.get("time", "")),
        )
        for i in items[:limit]
        if i.get("data", {}).get("content")
    ]


def _parse_time(t) -> datetime:
    """解析时间: Unix时间戳(int) 或 datetime字符串"""
    if not t:
        return datetime.now()
    try:
        return datetime.fromtimestamp(int(t))
    except (ValueError, TypeError):
        from datetime import datetime as dt
        return dt.strptime(str(t), "%Y-%m-%d %H:%M:%S")


# ═══════════════════════════════════════════
# 股票舆情源: 概念板块 + 龙虎榜 + 涨幅榜
# ═══════════════════════════════════════════

_EM_BASE = "https://push2.eastmoney.com/api/qt/clist/get"
_EM_HEADERS = {**HEADERS, "Referer": "https://quote.eastmoney.com"}


async def _em_fetch(fs: str, fid: str, fields: str, limit: int, po: int = 1) -> list[dict]:
    """东方财富通用行情接口"""
    async with httpx.AsyncClient(headers=_EM_HEADERS, timeout=10) as c:
        resp = await c.get(_EM_BASE, params={
            "pn": 1, "pz": limit, "po": po, "np": 1, "fltt": 2, "invt": 2,
            "fid": fid, "fs": fs, "fields": fields,
        })
    return resp.json().get("data", {}).get("diff", [])


async def concept_board_hot(limit: int = 15) -> list[Article]:
    """概念板块热度 — 涨跌幅排序 + 资金流向"""
    items = await _em_fetch(
        fs="m:90+t:3", fid="f3", po=0,
        fields="f2,f3,f4,f12,f14,f62,f184",
        limit=limit,
    )
    return [
        Article(
            source="concept_board", source_id=f"cb_{i['f12']}",
            title=f"{i['f14']} 涨跌幅:{i.get('f3',0):.2f}% 主力净流入:{i.get('f62',0)/1e8:.2f}亿",
            content=f"板块指数:{i.get('f2','')} | 涨跌额:{i.get('f4','')} | 板块代码:{i['f12']}",
            url=f"https://quote.eastmoney.com/concept/{i['f12']}.html",
        )
        for i in items if i.get("f14")
    ]


async def billboard_top(limit: int = 15) -> list[Article]:
    """龙虎榜 — 机构/游资动向"""
    url = "https://datacenter.eastmoney.com/securities/api/data/v1/get"
    params = {
        "sortColumns": "TRADE_DATE",
        "sortTypes": -1,
        "pageSize": limit,
        "pageNumber": 1,
        "reportName": "RPT_DAILYBILLBOARD_DETAILS",
        "columns": "SECURITY_CODE,SECURITY_NAME_ABBR,TRADE_DATE,CLOSE_PRICE,CHANGE_RATE,TURNOVERRATE,EXPLAIN,BILLBOARD_NET_AMT",
        "filter": f"(TRADE_DATE>='{(datetime.now() - timedelta(days=3)).strftime('%Y-%m-%d')}')",
    }
    async with httpx.AsyncClient(headers=HEADERS, timeout=10) as c:
        resp = await c.get(url, params=params)
    items = resp.json().get("result", {}).get("data", [])

    return [
        Article(
            source="billboard", source_id=f"bb_{i['SECURITY_CODE']}_{i.get('TRADE_DATE','')}",
            title=f"{i['SECURITY_NAME_ABBR']}({i['SECURITY_CODE']}) 涨跌幅:{i.get('CHANGE_RATE',0):.2f}%",
            content=f"龙虎榜净买入:{(i.get('BILLBOARD_NET_AMT') or 0)/1e8:.2f}亿 | {i.get('EXPLAIN','')}",
            url=f"https://quote.eastmoney.com/{i['SECURITY_CODE']}.html",
            publish_time=datetime.strptime(str(i.get("TRADE_DATE", "")), "%Y-%m-%d %H:%M:%S") if i.get("TRADE_DATE") else datetime.now(),
        )
        for i in items if i.get("SECURITY_NAME_ABBR")
    ][:limit]


async def stock_top_gainers(limit: int = 15) -> list[Article]:
    """涨幅榜 + 主力净流入 — 市场热度信号"""
    items = await _em_fetch(
        fs="m:0+t:6,m:0+t:80,m:1+t:2,m:1+t:23", fid="f3", po=1,
        fields="f2,f3,f4,f8,f10,f12,f14,f62",
        limit=limit,
    )
    return [
        Article(
            source="stock_gainer", source_id=f"sg_{i['f12']}",
            title=f"{i['f14']}({i['f12']}) 涨幅:{i.get('f3',0):.2f}% 换手率:{i.get('f8',0):.2f}%",
            content=f"最新价:{i.get('f2','')} | 涨跌额:{i.get('f4','')} | 量比:{i.get('f10','')} | 主力净流入:{i.get('f62',0)/1e8:.2f}亿",
            url=f"https://quote.eastmoney.com/{i['f12']}.html",
        )
        for i in items if i.get("f14")
    ]


# ═══════════════════════════════════════════
# 测试入口
# ═══════════════════════════════════════════
async def _test():
    print("B站热门:")
    for a in await bilibili_hot(5):
        print(f"  [{a.author}] {a.title[:40]}")

    print("\n财联社快讯:")
    for a in await finance_news_cls(5):
        print(f"  {a.title[:50]}")


if __name__ == "__main__":
    asyncio.run(_test())
