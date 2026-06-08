# UTD24 AI Literature Agent Workspace

一个面向管理学 / 信息系统研究生的 AI 文献阅读与分析工作台，用于聚合 UTD24 顶级期刊文章，支持文献检索、元数据更新、AI Insight 分析和阅读工作流管理。

## 项目背景

UTD24 期刊覆盖信息系统、市场营销、金融、会计、运营管理、组织与战略等多个管理学研究方向，是商学院研究者持续追踪顶刊文献的重要来源。

但在实际阅读和研究过程中，研究者通常会遇到几个问题：期刊平台分散、卷期更新需要手动检查、论文元数据质量不稳定、摘要和标题需要反复翻译、研究问题和方法需要手动整理。这个项目尝试把这些分散步骤整合成一个本地运行的 AI 文献工作台。

## 核心功能

- **UTD24 Journal Library**  
  内置 UTD24 期刊列表，并维护每本期刊对应的研究领域，例如 Information Systems、Marketing、Finance、Accounting、Management、Operations。

- **Literature Search & Filtering**  
  支持按期刊、年份、研究领域、关键词、收藏状态、AI 分析完成状态筛选论文，帮助用户快速定位需要精读的文献。

- **AI Insight Panel**  
  在论文详情页生成结构化学术分析，包括标题翻译、摘要翻译、研究问题、研究方法、关键变量、因果关系、创新点和总体评价。

- **Crossref / OpenAlex Metadata Update**  
  采用 API-first 的文献元数据聚合方式，优先使用 Crossref 和 OpenAlex 获取论文信息，降低直接爬取网页时遇到访问限制的风险。

- **Agent Workspace UI**  
  前端采用研究工作台式信息架构，包含研究总览、全部论文、论文详情、每日精选、阅读收藏、更新中心、设置页和 AI 对话窗口。

## 项目截图

### Dashboard

Add screenshot here: `docs/screenshots/dashboard.png`

### Paper Library

Add screenshot here: `docs/screenshots/paper-library.png`

### Paper Detail with AI Insight

Add screenshot here: `docs/screenshots/paper-detail-ai-insight.png`

## 技术栈

| 模块 | 技术 |
| --- | --- |
| Frontend | Next.js, React, TypeScript |
| Backend | FastAPI, SQLAlchemy, Pydantic |
| Database | SQLite |
| AI / Data APIs | Crossref API, OpenAlex API, OpenAI-compatible Chat Completions API |
| Testing | pytest, Next.js build |

## 系统架构

```mermaid
flowchart LR
    A[Crossref API] --> C[FastAPI Backend]
    B[OpenAlex API] --> C
    S[Scraper Fallback] --> C
    C --> D[(SQLite Local Database)]
    D --> C
    C --> E[Next.js Workspace UI]
    E --> F[AI Insight Panel]
    E --> G[AI Chat Window]
    H[OpenAI-compatible AI API] --> C
    C --> H
```

核心数据流：

```text
Crossref / OpenAlex -> FastAPI -> SQLite -> Next.js -> AI Insight Panel
```

## 本地运行方式

### 后端启动

```powershell
cd backend
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python -m app.db.init_db
python -m app.db.init_utd24_journals
python -m uvicorn app.main:app --reload
```

后端健康检查：

```text
http://127.0.0.1:8000/health
```

### 前端启动

```powershell
cd frontend
npm install
npm run dev
```

前端默认地址：

```text
http://localhost:3000
```

### 环境变量配置

真实密钥请放在 `backend/.env` 中，不要提交到 GitHub。

```env
DATABASE_URL=sqlite:///./utd24.db
```

AI 服务配置通过前端设置页维护，真实密钥不要写入代码或提交到 GitHub。

## 项目亮点

- **从爬虫方案调整为 API-first metadata aggregation**  
  项目早期尝试过期刊网页抓取，但部分站点存在 Cloudflare 等访问限制。因此后续将主流程调整为 Crossref / OpenAlex API 优先，scraper 仅作为 fallback，提高了长期可用性。

- **面向研究流程的 Agent Workspace 信息架构**  
  项目不是普通论文列表，而是围绕研究者的工作流组织界面：更新文献、浏览筛选、收藏阅读、查看详情、生成 AI 分析、每日推荐和即时对话。

- **结构化学术 AI Prompt**  
  AI 输出不是泛泛总结，而是围绕学术阅读场景提取研究问题、研究方法、变量关系、创新点和总体评价，更适合文献综述和 seminar 准备。

- **Local-first 文献管理**  
  论文元数据、收藏状态和 AI 分析结果都保存在本地 SQLite 中，便于个人长期维护，也方便开发者检查和扩展。

## 后续优化方向

- 扩展更多 UTD24 期刊的卷期覆盖
- 支持导出 Markdown / BibTeX / CSV
- 增加文献合集和阅读计划
- 支持 PDF 上传与全文分析
- 增加基于主题、方法、理论的文献关系图谱
- 支持更多 AI 服务商配置

## 仓库安全说明

本项目已通过 `.gitignore` 排除常见本地文件和敏感文件：

- `.env`
- `.env.local`
- `node_modules/`
- `.next/`
- `__pycache__/`
- `.pytest_cache/`
- `*.db`
- `*.sqlite`
- `*.log`
- `.venv/`
- `venv/`

`backend/.env.example` 仅保留占位符，不包含真实 API Key。上传 GitHub 前建议补充项目截图到 `docs/screenshots/`，以便 HR 和面试官快速理解项目效果。
