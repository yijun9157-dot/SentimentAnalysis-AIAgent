# 智舆通 — 智能舆情分析决策系统

> AI 驱动的多平台舆情采集、多维情绪分析、智能预警系统

[![Python](https://img.shields.io/badge/Python-3.12-blue)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688)](https://fastapi.tiangolo.com/)
[![Vue](https://img.shields.io/badge/Vue-3.5-4FC08D)](https://vuejs.org/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED)](https://www.docker.com/)
[![DeepSeek](https://img.shields.io/badge/LLM-DeepSeek_V4-536DFE)](https://platform.deepseek.com/)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

---

## 系统架构

```
┌─────────────────────────────────────────────────────┐
│                   前端 (Vue3 + Vite)                  │
│   着陆页 (Neubrutalism) / 仪表盘 (极简) / 登录        │
│   ECharts × 5 / 词云 / GSAP 动效 / 中英文切换        │
├─────────────────────────────────────────────────────┤
│                  Agent 决策层 (LangGraph)              │
│   意图理解 → 任务规划 → 工具执行 → 合成报告            │
├─────────────────────────────────────────────────────┤
│               RAG 知识库 (Milvus 向量检索)            │
│   行业知识 / 法规 / 平台生态 / 危机案例               │
├─────────────────────────────────────────────────────┤
│               分析引擎 (DeepSeek API)                 │
│   8维情绪分析 / 领域分类 / 热点识别 / 中文摘要         │
├─────────────────────────────────────────────────────┤
│              数据处理层 (FastAPI + PostgreSQL)        │
│   12源实时采集 / 去重 / 事件聚合 / Cron 定时调度       │
└─────────────────────────────────────────────────────┘
```

## 核心功能

### 📡 多源舆情采集（12 平台）
| 源 | 类型 | 频率 |
|---|---|---|
| 微博 | 热搜 | 20min |
| 抖音 | 热搜 | 30min |
| B站 | 热门视频 | 30min |
| 小红书 | 搜索 | 按需 |
| 雪球 | 热帖 | 实时 |
| 华尔街见闻 | 7×24快讯 | 实时 |
| 金十数据 | 财经快讯 | 实时 |
| 东方财富 | 概念板块/涨幅榜 | 实时 |
| 新浪财经 | RSS | 15min |
| GitHub | Trending | 60min |
| 知乎 | 热榜 | 按需 |

### 🧠 AI 分析引擎
- **8 维情绪**：愤怒·焦虑·喜悦·期待·失望·惊讶·中性·恐惧
- **10 级强度**：1-10 量化情绪烈度
- **9 个领域**：科技·金融·娱乐·社会·政治·体育·教育·健康·其他
- **热点识别**：自动标记 🔥 热点舆情
- **中文摘要**：每篇生成一句话摘要

### 🤖 LangGraph 智能体
```
用户提问 → [意图理解] → [任务规划] → [工具执行] → [合成报告]
                │                          │
                ▼                          ▼
          8 个可用工具              采集/情绪/RAG
```

### 🚨 预警系统
- 每 15 分钟自动检测负面舆情
- 负面占比 > 35% 或强度 > 7 触发预警
- 微信推送（需 Hermes Gateway）

### 📊 可视化仪表盘（7 组件）
- 统计卡片（总量/正面/负面/中性）
- 情感分布饼图
- 数据源分布柱图
- 情绪分布柱图
- 来源占比环形图
- 关键词词云
- 实时舆情 Feed
- **Agent 对话面板**

### 🏷️ 品牌监控
- 10 个预设品牌（华为/小米/特斯拉/比亚迪...）
- 支持自定义关键词
- 风险等级评估

## 技术栈

| 层 | 技术 |
|---|---|
| **前端** | Vue 3 · TypeScript · Vite · ECharts · GSAP · echarts-wordcloud |
| **后端** | FastAPI · Python 3.12 · LangGraph · Celery |
| **数据库** | PostgreSQL (pgvector) · Milvus (向量) · Redis (缓存) |
| **AI/LLM** | DeepSeek-V4 · LangGraph Agent · RAG |
| **部署** | Docker Compose · Nginx |
| **采集** | httpx · Playwright · Scrapy |
| **样式** | Neubrutalism (着陆页) · 极简主义 (仪表盘) · 中英文切换 |

## 快速启动

### 前置条件
- Docker Desktop
- Node.js 22+
- Python 3.12+
- DeepSeek API Key

### 1. 配置

```bash
cd backend
cp .env.example .env
# 编辑 .env，填入 DEEPSEEK_API_KEY=sk-***
```

### 2. 一键启动

```bash
# 启动后端（Docker）
docker compose up -d

# 启动前端
cd frontend
npm install
npx vite --port 5173
```

### 3. 小红书/知乎登录（可选）

```bash
# 首次运行需扫码登录，cookie 持久化后续自动复用
cd backend
python scripts/login_platforms.py
```

### 4. 访问

| 页面 | 地址 |
|---|---|
| 着陆页 | http://localhost:5173 |
| 仪表盘 | http://localhost:5173/dashboard |
| 登录 | http://localhost:5173/login |
| API 文档 | http://localhost:8000/docs |

### 5. 跑数据管道

```bash
# 全源采集+分析+入库（Docker 内）
docker exec sentiment-backend python scripts/run_pipeline_v2.py all 10

# 单源
docker exec sentiment-backend python scripts/run_pipeline_v2.py weibo 10
```

## API 速览

```
GET  /api/v1/health                    # 健康检查
GET  /api/v1/dashboard/overview       # 仪表盘总览
GET  /api/v1/dashboard/articles       # 舆情列表
GET  /api/v1/dashboard/keywords       # 词云数据

POST /api/v1/agent/ask                # Agent 对话
POST /api/v1/agent/quick              # 快速模式

POST /api/v1/auth/register            # 注册
POST /api/v1/auth/login               # 登录

GET  /api/v1/monitor/brands           # 品牌列表
POST /api/v1/monitor/check            # 品牌舆情查询
GET  /api/v1/monitor/all              # 全量品牌扫描

POST /api/v1/events/cluster           # 事件聚合
GET  /api/v1/events                   # 事件列表

GET  /api/v1/report/daily             # 日报
```

## 项目结构

```
E:\OpinionAnalysis-AIAgent\
├── backend/
│   ├── main.py              # FastAPI 入口
│   ├── config.py            # 配置中心
│   ├── db/                  # 数据库模型
│   ├── routers/             # API 路由 (10个)
│   ├── services/            # 业务逻辑 (20+模块)
│   │   ├── scraper.py       # 10源采集器
│   │   ├── agent_graph.py   # LangGraph 智能体
│   │   ├── emotion_analyzer.py  # 多维情绪
│   │   ├── alert_engine.py  # 预警引擎
│   │   ├── rag_knowledge.py # RAG 知识库
│   │   ├── event_cluster.py # 事件聚合
│   │   └── browser_auth_collect.py  # 小红书/知乎
│   ├── scripts/             # 运行脚本
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── pages/           # Landing / Dashboard / Login
│   │   ├── i18n/            # 中英文翻译
│   │   └── router/          # 路由配置
│   └── Dockerfile
├── docker-compose.yml       # Docker 全栈编排
├── prompts/                 # Prompt 模板管理
└── plan.txt                 # 原始设计文档
```

## 数据管道

```
采集 (12源) → 去重 → 情绪分析 (DeepSeek) → PostgreSQL
                                    ↓
                           Milvus (向量化)
                                    ↓
                          RAG 检索 + Agent 决策
```

## Cron 定时任务

| 任务 | 频率 | 说明 |
|---|---|---|
| 财经新闻采集 | 15min | V2管道 |
| 微博热搜采集 | 20min | V2管道 |
| B站热门采集 | 30min | V2管道 |
| 抖音热搜采集 | 30min | V2管道 |
| GitHub采集 | 60min | Trending |
| 舆情预警检测 | 15min | 负面检出 |

## License

MIT

---

**作者**: 何奕君 (Yijun He)  
**GitHub**: [yijun9157-dot](https://github.com/yijun9157-dot)
