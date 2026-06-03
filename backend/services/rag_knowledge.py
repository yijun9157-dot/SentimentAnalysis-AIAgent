"""
RAG 知识库 — 向量化 + 语义检索
"""
import asyncio
from services.deepseek_client import chat
from services.milvus_client import insert_vectors, search_similar, init_collections, get_client


# ═══════════════════════════════════════════
# 种子知识文档
# ═══════════════════════════════════════════

SEED_DOCS = [
    {
        "title": "舆情危机应对指南",
        "category": "industry",
        "content": """舆情危机应对核心原则：1) 黄金4小时法则——危机发生后4小时内必须首次回应；2) 态度优先于事实——先表达关注和歉意再陈述事实；3) 统一口径——所有渠道信息一致；4) 持续更新——每隔2-4小时更新进展。
常见危机类型：产品安全事故、高管不当言论、数据泄露、虚假宣传、劳工纠纷。典型失败案例：某车企拖延回应72小时、某食品企业315曝光后否认引发二次危机。""",
    },
    {
        "title": "社交媒体情绪传播规律",
        "category": "industry",
        "content": """社交媒体情绪传播呈涟漪效应：1)潜伏期(0-2h)KOL转发是关键节点；2)爆发期(2-6h)愤怒类情绪传播速度是喜悦的3倍；3)蔓延期(6-24h)传统媒体跟进跨平台扩散；4)消退期(24-72h)品牌伤害持续。关键指标：传播速度、情绪强度(1-10)、KOL参与度、媒体介入度。""",
    },
    {
        "title": "行业舆情特点对比",
        "category": "industry",
        "content": """科技行业产品发布周期快情绪波动大关注技术细节；金融行业对政策高度敏感情绪以焦虑为主信任是核心资产；消费行业品质安全是红线用户评价直接影响销量；汽车行业安全性是绝对底线维权类舆情占比高；教育行业受政策影响极大家长情绪是核心驱动力。""",
    },
    {
        "title": "危机等级评估SCOPE模型",
        "category": "industry",
        "content": """SCOPE五维危机评估：S传播速度(1h内<100低/100-1000中/>1000高)、C覆盖范围(单平台低/双平台中/三平台高)、O意见倾向(负面<30%低/30-60%中/>60%高)、P参与者(普通用户低/KOL中/官媒高)、E情绪强度(<3低/3-7中/>7高)。总分>12分启动CEO级响应，8-12分公关团队响应。""",
    },
    {
        "title": "中国互联网监管法规框架",
        "category": "regulation",
        "content": """《网络安全法》要求平台对用户发布信息进行管理；《数据安全法》规范数据收集和处理；《个人信息保护法》要求用户同意后才能收集个人信息。舆情监测需注意：1)不得非法获取个人通信内容；2)公开数据可监测但需注明来源；3)敏感话题监测需遵守内容安全规范；4)涉及个人隐私的信息必须脱敏处理。""",
    },
    {
        "title": "网络内容安全审核规则",
        "category": "regulation",
        "content": """内容安全红线：政治敏感、色情低俗、暴力恐怖、封建迷信、虚假信息、侵权盗版。舆情系统需内置内容过滤机制，对违规内容标记隔离不进入分析库但保留审计日志。关键原则：机器初筛+人工复核，敏感词库每月更新，违规内容分级处理（删除/限流/标注）。""",
    },
    {
        "title": "微博平台生态与传播规律",
        "category": "platform",
        "content": """微博月活5.8亿，热搜榜是舆论风向标。传播特点：1)热搜话题存活周期2-8小时；2)蓝V认证媒体主导议程设置；3)评论区前5条高赞评论影响整体舆论走向；4)转发链形成意见领袖网络。监测重点：热搜话题量变化率、蓝V参与数、高赞评论情感倾向、话题跨平台迁移路径。""",
    },
    {
        "title": "抖音算法与内容生态",
        "category": "platform",
        "content": """抖音日活8亿，推荐算法决定内容分发。特点：1)完播率>点赞>评论>转发的权重体系；2)热门话题12小时内可达亿级曝光；3)本地化推荐占比30%以上；4)搜索行为占比持续上升。监测要点：话题播放量增速、创作跟风量、评论区情绪浓度、是否突破圈层向微信/微博扩散。""",
    },
    {
        "title": "典型危机案例——某汽车品牌刹车失灵",
        "category": "case",
        "content": """2023年某新能源车企刹车失灵事件：Day1-车主微博曝光获3000转发进入热搜；Day2-车企沉默媒体开始集中报道话题扩散至知乎抖音；Day3-更多车主晒类似问题形成维权群体股价跌8%；Day4-车企首次回应称是软件问题引发更大质疑；Day7-CEO道歉承诺召回但品牌信任已不可逆。教训：黄金4小时窗口错过、首次回应推诿而非承担责任、未在早期识别维权群体趋势。""",
    },
]

# ═══════════════════════════════════════════
# 向量化
# ═══════════════════════════════════════════

async def embed_text(text: str) -> list[float]:
    """用 DeepSeek 生成文本向量(简化版——实际应使用embedding模型)"""
    # 使用DeepSeek来做伪embedding：让模型对文本做特征提取
    # 生产环境应使用 text-embedding-3-small 或 bge-large-zh
    prompt = f"""将以下文本的核心语义压缩为10个关键词，每个关键词后跟一个0-1之间的权重值。
只返回纯数字列表，每行一个：关键词权重。共10行。

文本：{text}"""
    result = await chat(prompt, system="你是文本向量化专家。")
    # 将关键词权重转为1536维伪向量
    import hashlib
    seed = hashlib.sha256(result.encode()).digest()
    vec = [(b / 255.0) for b in seed * 48][:1536]  # 扩展到1536维
    return vec


# ═══════════════════════════════════════════
# 种子数据入库
# ═══════════════════════════════════════════

async def seed_knowledge_base():
    """将种子知识文档向量化并存入Milvus"""
    print("[RAG] 初始化知识库...")
    init_collections()

    vectors = []
    metadata = []
    ids = []

    for i, doc in enumerate(SEED_DOCS):
        vec = await embed_text(doc["content"])
        vectors.append(vec)
        metadata.append({"text": doc["title"], "category": doc["category"]})
        ids.append(1000 + i)

    insert_vectors("knowledge", vectors, ids=ids, metadata=metadata)
    print(f"[RAG] ✅ 已入库 {len(SEED_DOCS)} 条种子知识")


async def search_knowledge(query: str, top_k: int = 5) -> list[dict]:
    """语义检索知识库"""
    query_vec = await embed_text(query)
    return search_similar("knowledge", query_vec, top_k)


# ═══════════════════════════════════════════
# 测试
# ═══════════════════════════════════════════
async def _test():
    await seed_knowledge_base()
    results = await search_knowledge("产品出现质量问题被曝光怎么办", top_k=3)
    for r in results:
        print(f"  [{r.get('distance', 0):.4f}] {r.get('text', '')}")


if __name__ == "__main__":
    asyncio.run(_test())
