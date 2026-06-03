"""
POC 测试：DeepSeek API 接入验证
运行: cd backend && python scripts/test_deepseek.py
"""
import asyncio
import sys
sys.path.insert(0, ".")

from config import get_settings
from services.deepseek_client import chat, analyze_sentiment, extract_entities

settings = get_settings()

if not settings.deepseek_api_key or settings.deepseek_api_key == "your-api-key-here":
    print("❌ 请先设置 DEEPSEEK_API_KEY 环境变量，或创建 .env 文件")
    sys.exit(1)


async def main():
    print("=" * 50)
    print("DeepSeek API POC 测试")
    print(f"Model: {settings.deepseek_model}")
    print(f"Endpoint: {settings.deepseek_base_url}")
    print("=" * 50)

    # 1. 基础对话
    print("\n[1/3] 基础对话测试...")
    reply = await chat("用一句话介绍舆情分析。")
    print(f"  ✅ 回复: {reply[:80]}...")

    # 2. 情感分析
    print("\n[2/3] 情感分析测试...")
    items = {
        "正面": "这款产品真的太好用了，强烈推荐！",
        "负面": "太失望了，质量差服务也差，不会再买了。",
        "中性": "今天下午3点发布了新版本。",
    }
    for label, text in items.items():
        result = await analyze_sentiment(text)
        status = "✅" if result["sentiment"] == label else "⚠️"
        print(f"  {status} [{label}] → {result['sentiment']} ({result['score']}) — {text[:20]}")

    # 3. 实体识别
    print("\n[3/3] 实体识别测试...")
    text = "华为在深圳发布了Mate 60 Pro，余承东表示这款产品将重新定义智能手机。"
    entities = await extract_entities(text)
    print(f"  结果: {entities}")

    print("\n" + "=" * 50)
    print("✅ DeepSeek API 接入验证通过!")


asyncio.run(main())
