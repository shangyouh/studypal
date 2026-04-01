"""Pydantic 模型 — API 请求 / 响应"""

from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field


# ── 认证相关 ──────────────────────────────────────

class UserRegister(BaseModel):
    username: str = Field(..., min_length=2, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=6)


class UserLogin(BaseModel):
    username: str
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ── 用户相关 ──────────────────────────────────────

class UserProfile(BaseModel):
    id: int
    username: str
    email: str
    target_exam: Optional[str] = None
    exam_date: Optional[date] = None
    daily_hours: float
    level: int
    exp: int
    checkin_streak: int
    level_title: str
    created_at: datetime

    model_config = {"from_attributes": True}


class UserSetupGoal(BaseModel):
    """首次设定备考目标"""
    target_exam: str = Field(..., description="考试类型，如 '2026考研-计算机'")
    exam_date: date = Field(..., description="考试日期")
    daily_hours: float = Field(4.0, ge=0.5, le=16, description="每日可用学习时长")
    self_assessment: Optional[str] = Field(None, description="基础自评描述")
    modules: list[str] = Field(..., description="知识模块列表，如 ['数据结构', '操作系统']")


# ── 学习计划相关 ──────────────────────────────────

class StudyPlanOut(BaseModel):
    id: int
    phase: str
    title: str
    description: Optional[str]
    start_date: date
    end_date: date
    is_active: bool

    model_config = {"from_attributes": True}


# ── 每日任务相关 ──────────────────────────────────

class DailyTaskOut(BaseModel):
    id: int
    task_date: date
    module: str
    title: str
    description: Optional[str]
    task_type: str
    estimated_minutes: int
    completed: bool
    completed_at: Optional[datetime]
    exp_reward: int

    model_config = {"from_attributes": True}


class TaskComplete(BaseModel):
    actual_minutes: Optional[int] = Field(None, description="实际用时(分钟)")


# ── 签到相关 ──────────────────────────────────────

class CheckinCreate(BaseModel):
    study_minutes: int = Field(..., ge=0)
    mood: str = Field("normal", pattern="^(great|normal|tired|low)$")
    note: Optional[str] = None


class CheckinOut(BaseModel):
    id: int
    checkin_date: date
    study_minutes: int
    mood: str
    note: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


# ── 对话相关 ──────────────────────────────────────

class ChatMessage(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)


class ChatResponse(BaseModel):
    agent_type: str
    reply: str
    exp_gained: int = 0
    suggestions: list[str] = []


# ── 知识进度 ──────────────────────────────────────

class KnowledgeProgressOut(BaseModel):
    module: str
    mastery_score: float
    last_reviewed: Optional[date]
    review_count: int
    next_review: Optional[date]

    model_config = {"from_attributes": True}


# ── 仪表盘数据 ────────────────────────────────────

class DashboardData(BaseModel):
    user: UserProfile
    today_tasks: list[DailyTaskOut]
    today_completed: int
    today_total: int
    weekly_study_minutes: list[int]  # 最近7天学习时长
    knowledge_progress: list[KnowledgeProgressOut]
    current_plan: Optional[StudyPlanOut]
    days_until_exam: Optional[int]
