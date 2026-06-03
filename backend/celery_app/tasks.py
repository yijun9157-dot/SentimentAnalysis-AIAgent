"""
Celery 异步任务
"""
from celery_app import app
from services.deepseek_client import chat_sync
import json


@app.task
def analyze_article_task(title: str, content: str) -> dict:
    """异步分析单篇文章"""
    text = f"{title}\n{content}"

    # 情感分析
    sentiment_raw = chat_sync(
        f'分析情感，只返回JSON: {{"sentiment":"positive|negative|neutral","score":-1到1}}\n文本:{text}',
        "你是舆情情感分析专家。"
    )
    sentiment = json.loads(sentiment_raw)

    return {
        "sentiment": sentiment["sentiment"],
        "score": sentiment["score"],
    }


@app.task
def batch_analyze_task(articles: list[dict]) -> list[dict]:
    """批量分析"""
    results = []
    for art in articles:
        result = analyze_article_task(art["title"], art["content"])
        results.append(result)
    return results
