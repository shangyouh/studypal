"""StudyPal 后端主入口"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import auth, study, chat

app = FastAPI(
    title="StudyPal API",
    description="AI 备考伙伴 — 多 Agent 智能备考助手",
    version="0.1.0",
)

# 跨域配置（开发环境允许所有来源）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],  # Vite / React 开发端口
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(auth.router)
app.include_router(study.router)
app.include_router(chat.router)


@app.get("/")
async def root():
    return {
        "app": "StudyPal",
        "version": "0.1.0",
        "docs": "/docs",
        "status": "running 🚀",
    }


@app.get("/health")
async def health():
    return {"status": "ok"}
