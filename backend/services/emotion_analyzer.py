"""
多维情绪分析 + 领域分类 — DeepSeek 驱动
返回结构化 JSON
"""
import json
from services.deepseek_client import chat

EMOTION_PROMPT = """你是舆情情绪分析专家。对以下文本做多维分析，只返回JSON：

{
  "primary_emotion": "anger|anxiety|joy|expectation|disappointment|surprise|fear|neutral",
  "intensity": 1到10的整数（1=极微弱,10=极强烈）,
  "domain": "tech|finance|entertainment|social|politics|sports|health|education|other",
  "is_hot": true或false（是否可能成为热点/爆发话题）,
  "keywords": ["3-5个核心关键词"],
  "summary_zh": "一句话中文摘要（20字以内）",
  "sentiment": "positive|negative|neutral",
  "sentiment_score": -1.0到1.0的浮点数
}

情绪定义：
- anger: 愤怒、谴责、抵制
- anxiety: 焦虑、担忧、不安
- joy: 喜悦、赞扬、期待
- expectation: 期待、观望
- disappointment: 失望、不满
- surprise: 惊讶、意外
- fear: 恐惧、恐慌
- neutral: 无明显情绪

领域定义：
- tech: 科技、互联网、AI、芯片、手机
- finance: 金融、股市、经济、房地产
- entertainment: 娱乐、明星、综艺、影视
- social: 社会事件、民生、公共安全
- politics: 政策、国际关系、官方发布
- sports: 体育、赛事、运动员
- health: 医疗、公共卫生、疫情
- education: 教育、学术、考试
- other: 其他"""


async def analyze_emotion_deep(text: str) -> dict:
    """深度情绪分析 — 返回完整多维结果"""
    result = await chat(
        f"分析以下文本:\n{text}",
        system=EMOTION_PROMPT,
        temperature=0.1,
    )
    try:
        return json.loads(result)
    except json.JSONDecodeError:
        # 容错：尝试提取JSON
        import re
        match = re.search(r'\{.*\}', result, re.DOTALL)
        if match:
            return json.loads(match.group())
        return {
            "primary_emotion": "neutral", "intensity": 1, "domain": "other",
            "is_hot": False, "keywords": [], "summary_zh": text[:20],
            "sentiment": "neutral", "sentiment_score": 0.0
        }
