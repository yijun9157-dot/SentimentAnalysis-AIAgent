"""
DeepSeek API 客户端 — 精简版
"""
import httpx
from config import get_settings

settings = get_settings()


def _headers() -> dict:
    return {
        "Authorization": f"Bearer {settings.deepseek_api_key}",
        "Content-Type": "application/json",
    }


async def chat(prompt: str, system: str = "", temperature: float = 0.1) -> str:
    """通用对话 — 返回文本"""
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(
            f"{settings.deepseek_base_url}/v1/chat/completions",
            headers=_headers(),
            json={
                "model": settings.deepseek_model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": 2048,
            },
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]


async def analyze_sentiment(text: str) -> dict:
    """快速情感分析 → {sentiment, score}"""
    prompt = f"""分析以下文本的情感倾向。只返回JSON: {{"sentiment": "positive"|"negative"|"neutral", "score": -1.0到1.0的浮点数}}。

文本: {text}"""
    result = await chat(prompt, system="你是舆情情感分析专家，只返回JSON。")
    import json
    return json.loads(result)


async def extract_entities(text: str) -> list:
    """实体抽取 → [{name, type}]"""
    prompt = f"""从以下文本提取命名实体（人名、机构、品牌、产品、地点）。返回JSON数组: [{{"name": "...", "type": "person"|"org"|"brand"|"product"|"location"}}]

文本: {text}"""
    result = await chat(prompt, system="你是实体识别专家，只返回JSON数组。")
    import json
    return json.loads(result)


# ---- 同步版本 (Celery Worker 用) ----
def chat_sync(prompt: str, system: str = "") -> str:
    import requests
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    resp = requests.post(
        f"{settings.deepseek_base_url}/v1/chat/completions",
        headers=_headers(),
        json={"model": settings.deepseek_model, "messages": messages, "temperature": 0.1, "max_tokens": 2048},
        timeout=60,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]
