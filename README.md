# 📚 StudyPal — AI 备考伙伴

> 面向考研/考公学生的多 Agent 智能备考助手

## 项目结构

```
studypal/
├── backend/                 # FastAPI 后端
│   ├── app/
│   │   ├── core/            # 配置、安全、依赖
│   │   ├── models/          # SQLAlchemy 数据模型
│   │   ├── schemas/         # Pydantic 请求/响应模型
│   │   ├── api/             # API 路由
│   │   ├── agents/          # LangGraph Agent 定义
│   │   └── services/        # 业务逻辑层
│   ├── alembic/             # 数据库迁移
│   ├── requirements.txt
│   └── main.py
├── frontend/                # React 前端（第二步搭建）
└── README.md
```

## 快速启动

### 1. 环境准备

```bash
# Python 3.12+
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
cd backend
pip install -r requirements.txt
```

### 2. 配置环境变量

```bash
cp .env.example .env
# 编辑 .env，填入你的配置：
# - DATABASE_URL（PostgreSQL 连接串）
# - ANTHROPIC_API_KEY（Claude API 密钥）
# - SECRET_KEY（JWT 签名密钥）
```

### 3. 初始化数据库

```bash
# 方式一：使用 Alembic 迁移（推荐）
alembic upgrade head

# 方式二：快速建表（开发用）
python -c "from app.models.base import Base; from app.core.database import engine; Base.metadata.create_all(bind=engine)"
```

### 4. 启动后端

```bash
uvicorn main:app --reload --port 8000
```

访问 http://localhost:8000/docs 查看 API 文档。

### 5. 启动前端（后续搭建）

```bash
cd frontend
npm install
npm run dev
```

## 技术栈

| 层 | 技术 |
|----|------|
| 后端框架 | FastAPI |
| 数据库 | PostgreSQL + SQLAlchemy |
| Agent 框架 | LangGraph |
| LLM | Claude Sonnet (Anthropic API) |
| 前端 | React + Vite + TailwindCSS |
| 认证 | JWT |
| 部署 | Vercel (前端) + Railway/Fly.io (后端) + Supabase (数据库) |
