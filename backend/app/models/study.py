"""学习计划与每日任务模型"""

from datetime import datetime, timezone, date
from sqlalchemy import String, Integer, Float, Date, DateTime, Text, ForeignKey, Boolean, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
import enum


class PlanPhase(str, enum.Enum):
    FOUNDATION = "foundation"  # 基础阶段
    INTENSIVE = "intensive"    # 强化阶段
    SPRINT = "sprint"          # 冲刺阶段


class StudyPlan(Base):
    __tablename__ = "study_plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    phase: Mapped[str] = mapped_column(String(20))  # foundation / intensive / sprint
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    user = relationship("User", back_populates="study_plans")
    tasks = relationship("DailyTask", back_populates="plan", lazy="selectin")


class DailyTask(Base):
    __tablename__ = "daily_tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    plan_id: Mapped[int | None] = mapped_column(ForeignKey("study_plans.id"), nullable=True)
    task_date: Mapped[date] = mapped_column(Date, index=True)

    # 任务内容
    module: Mapped[str] = mapped_column(String(100))        # 知识模块（如"数据结构"）
    title: Mapped[str] = mapped_column(String(200))          # 任务标题
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    task_type: Mapped[str] = mapped_column(String(50))       # study / review / exercise
    estimated_minutes: Mapped[int] = mapped_column(Integer, default=60)

    # 完成状态
    completed: Mapped[bool] = mapped_column(Boolean, default=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    actual_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # 经验值奖励
    exp_reward: Mapped[int] = mapped_column(Integer, default=10)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    user = relationship("User", back_populates="daily_tasks")
    plan = relationship("StudyPlan", back_populates="tasks")


class Checkin(Base):
    __tablename__ = "checkins"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    checkin_date: Mapped[date] = mapped_column(Date, index=True)
    study_minutes: Mapped[int] = mapped_column(Integer, default=0)
    mood: Mapped[str] = mapped_column(String(20), default="normal")  # great / normal / tired / low
    note: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    user = relationship("User", back_populates="checkins")


class KnowledgeProgress(Base):
    """知识模块掌握度"""
    __tablename__ = "knowledge_progress"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    module: Mapped[str] = mapped_column(String(100))         # 知识模块名
    mastery_score: Mapped[float] = mapped_column(Float, default=0.0)  # 掌握度 0-1
    last_reviewed: Mapped[date | None] = mapped_column(Date, nullable=True)
    review_count: Mapped[int] = mapped_column(Integer, default=0)
    next_review: Mapped[date | None] = mapped_column(Date, nullable=True)  # 下次复习日期（遗忘曲线）


class Conversation(Base):
    """对话历史"""
    __tablename__ = "conversations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    agent_type: Mapped[str] = mapped_column(String(30))  # planner / coach / mentor
    role: Mapped[str] = mapped_column(String(20))         # user / assistant
    content: Mapped[str] = mapped_column(Text)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
