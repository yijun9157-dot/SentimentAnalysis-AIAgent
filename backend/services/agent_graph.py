"""
LangGraph 舆情分析智能体 v2 — 修复异步+死循环
"""
import json
import asyncio
from typing import TypedDict, Literal
from langgraph.graph import StateGraph, END

from services.deepseek_client import chat
from services.scraper import bilibili_hot, weibo_hot, douyin_hot, finance_news_cls
from services.mediacrawler_adapter import zhihu_hot, xiaohongshu_search
from services.emotion_analyzer import analyze_emotion_deep
from services.rag_knowledge import search_knowledge


# ══════ State ══════
class AgentState(TypedDict):
    query: str
    intent: str
    plan: list[dict]
    results: list[dict]
    iteration: int
    final_answer: str
    needs_more: bool

MAX_ITER = 6  # 最多6步后强制停止


# ══════ 工具注册 (统一异步) ══════
async def _tool_collect(source: str, limit: int = 10):
    scrapers = {"bilibili": bilibili_hot, "weibo": weibo_hot, "douyin": douyin_hot, "finance": finance_news_cls,
                "zhihu": zhihu_hot}
    fn = scrapers.get(source)
    if not fn:
        return []
    items = await fn(limit)
    return [f"[{a.source}] {a.title[:60]}" for a in items[:limit]]


async def _tool_collect_xhs(keyword: str, limit: int = 10):
    items = await xiaohongshu_search(keyword, limit)
    return [f"[{a.source}] {a.title[:60]}" for a in items[:limit]]


async def _tool_collect_zhihu(limit: int = 10):
    items = await zhihu_hot(limit)
    return [f"[{a.source}] {a.title[:60]}" for a in items[:limit]]


async def _tool_emotion(text: str) -> str:
    r = await analyze_emotion_deep(text)
    return json.dumps(r, ensure_ascii=False)


async def _tool_knowledge(query: str) -> str:
    results = await search_knowledge(query, top_k=3)
    return "; ".join(r.get("text", "") for r in results)


TOOLS = {
    "collect_bilibili":    {"fn": lambda **kw: _tool_collect("bilibili", kw.get("limit", 10)),     "desc": "采集B站热门"},
    "collect_weibo":       {"fn": lambda **kw: _tool_collect("weibo", kw.get("limit", 10)),        "desc": "采集微博热搜"},
    "collect_douyin":      {"fn": lambda **kw: _tool_collect("douyin", kw.get("limit", 10)),       "desc": "采集抖音热搜"},
    "collect_finance":     {"fn": lambda **kw: _tool_collect("finance", kw.get("limit", 10)),      "desc": "采集财经新闻"},
    "collect_zhihu":       {"fn": lambda **kw: _tool_collect_zhihu(kw.get("limit", 10)),           "desc": "知乎热榜"},
    "collect_xhs":         {"fn": lambda **kw: _tool_collect_xhs(kw.get("keyword", "舆情"), kw.get("limit", 10)), "desc": "小红书搜索"},
    "analyze_emotion":     {"fn": lambda **kw: _tool_emotion(kw.get("text", "")),                   "desc": "多维情绪分析"},
    "search_knowledge":    {"fn": lambda **kw: _tool_knowledge(kw.get("query", "")),                "desc": "RAG知识检索"},
}


# ══════ 节点1: 理解意图 ══════
async def understand_intent(state: AgentState) -> AgentState:
    p = f"""分析意图，返回JSON: {{"intent":"monitor|analyze|search|report","topic":"主题","sources":["bilibili|weibo|douyin|finance|xueqiu|wallstreetcn|jin10|concept|billboard|gainers"],"need_knowledge":true/false}}
用户: {state['query']}"""
    r = await chat(p, temperature=0)
    try:
        intent = json.loads(r)
    except json.JSONDecodeError:
        intent = {"intent": "analyze", "topic": state["query"], "sources": [], "need_knowledge": True}
    return {**state, "intent": json.dumps(intent, ensure_ascii=False)}


# ══════ 节点2: 规划 ══════
async def plan_actions(state: AgentState) -> AgentState:
    intent = json.loads(state["intent"])
    tools_desc = "; ".join(f"{k}({v['desc']})" for k, v in TOOLS.items())

    p = f"""根据意图规划2-4个执行步骤。工具: {tools_desc}
意图: {intent}
返回JSON数组: [{{"step":"描述","tool":"工具名","args":{{}}}}]"""
    r = await chat(p, temperature=0)
    try:
        plan = json.loads(r)
        if isinstance(plan, dict):
            plan = [plan]
    except json.JSONDecodeError:
        plan = [{"step": "检索知识", "tool": "search_knowledge", "args": {"query": state["query"]}}]

    return {**state, "plan": plan[:MAX_ITER], "iteration": 0, "results": []}


# ══════ 节点3: 执行 ══════
async def execute_step(state: AgentState) -> AgentState:
    i = state["iteration"]
    plan = state["plan"]

    if i >= len(plan) or i >= MAX_ITER:
        return {**state, "needs_more": False}

    step = plan[i]
    tool_name = step.get("tool", "")
    tool = TOOLS.get(tool_name)

    result_text = ""
    if tool:
        try:
            output = await tool["fn"](**step.get("args", {}))
            result_text = str(output)[:500]
        except Exception as e:
            result_text = f"失败: {e}"
    else:
        result_text = f"未知工具: {tool_name}"

    new_results = list(state.get("results", []))
    new_results.append({"step": step["step"], "tool": tool_name, "result": result_text})

    done = (i + 1) >= len(plan) or (i + 1) >= MAX_ITER
    return {**state, "results": new_results, "iteration": i + 1, "needs_more": not done}


# ══════ 节点4: 合成 ══════
async def synthesize(state: AgentState) -> AgentState:
    results_text = "\n".join(
        f"[{r['step']}] {r['result'][:200]}" for r in state.get("results", [])
    )
    p = f"""舆情分析报告。用户问题: {state['query']}
执行结果: {results_text}
输出: 1.核心发现(2-3句) 2.情绪分布 3.风险等级(低/中/高)与理由 4.建议(1-2条)。中文输出。"""
    answer = await chat(p, temperature=0.3)
    return {**state, "final_answer": answer, "needs_more": False}


# ══════ 构建图 ══════
def build_graph() -> StateGraph:
    g = StateGraph(AgentState)
    g.add_node("understand", understand_intent)
    g.add_node("plan", plan_actions)
    g.add_node("execute", execute_step)
    g.add_node("synthesize", synthesize)
    g.set_entry_point("understand")
    g.add_edge("understand", "plan")
    g.add_edge("plan", "execute")

    def route(state: AgentState) -> Literal["execute", "synthesize"]:
        return "execute" if state.get("needs_more") else "synthesize"

    g.add_conditional_edges("execute", route)
    g.add_edge("synthesize", END)
    return g.compile()


agent = build_graph()


async def run(query: str) -> dict:
    state = await agent.ainvoke({
        "query": query, "intent": "", "plan": [],
        "results": [], "iteration": 0, "final_answer": "", "needs_more": True,
    })
    return {
        "query": query,
        "steps": len(state.get("results", [])),
        "answer": state.get("final_answer", ""),
        "details": [
            {"step": r["step"][:50], "tool": r["tool"], "preview": r["result"][:80]}
            for r in state.get("results", [])
        ],
    }
