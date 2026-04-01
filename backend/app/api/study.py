"""学习相关 API — 目标设定 / 每日任务 / 签到 / 仪表盘"""

from datetime import date, datetime, timezone, timedelta
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.study import StudyPlan, DailyTask, Checkin, KnowledgeProgress
from app.schemas.schemas import (
    UserSetupGoal, UserProfile, DailyTaskOut, TaskComplete,
    CheckinCreate, CheckinOut, DashboardData, StudyPlanOut,
    KnowledgeProgressOut,
)

router = APIRouter(prefix="/api/study", tags=["学习"])


# ── 目标设定 ──────────────────────────────────────

@router.post("/setup-goal", response_model=UserProfile)
async def setup_goal(
    data: UserSetupGoal,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """首次设定备考目标（或重新设定）"""
    user.target_exam = data.target_exam
    user.exam_date = data.exam_date
    user.daily_hours = data.daily_hours
    user.self_assessment = data.self_assessment

    # 初始化知识模块掌握度
    for module_name in data.modules:
        existing = await db.execute(
            select(KnowledgeProgress).where(
                and_(
                    KnowledgeProgress.user_id == user.id,
                    KnowledgeProgress.module == module_name,
                )
            )
        )
        if not existing.scalar_one_or_none():
            db.add(KnowledgeProgress(
                user_id=user.id,
                module=module_name,
                mastery_score=0.0,
            ))

    await db.flush()
    await db.refresh(user)
    return user


# ── 每日任务 ──────────────────────────────────────

@router.get("/tasks/today", response_model=list[DailyTaskOut])
async def get_today_tasks(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """获取今日任务列表"""
    today = date.today()
    result = await db.execute(
        select(DailyTask).where(
            and_(DailyTask.user_id == user.id, DailyTask.task_date == today)
        ).order_by(DailyTask.id)
    )
    return result.scalars().all()


@router.post("/tasks/{task_id}/complete", response_model=DailyTaskOut)
async def complete_task(
    task_id: int,
    data: TaskComplete,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """完成一个任务"""
    result = await db.execute(
        select(DailyTask).where(
            and_(DailyTask.id == task_id, DailyTask.user_id == user.id)
        )
    )
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    if task.completed:
        raise HTTPException(status_code=400, detail="任务已完成")

    task.completed = True
    task.completed_at = datetime.now(timezone.utc)
    task.actual_minutes = data.actual_minutes

    # 发放经验值
    user.add_exp(task.exp_reward)

    await db.flush()
    await db.refresh(task)
    return task


# ── 签到 ──────────────────────────────────────────

@router.post("/checkin", response_model=CheckinOut)
async def daily_checkin(
    data: CheckinCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """每日签到"""
    today = date.today()

    # 检查今日是否已签到
    existing = await db.execute(
        select(Checkin).where(
            and_(Checkin.user_id == user.id, Checkin.checkin_date == today)
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="今日已签到")

    checkin = Checkin(
        user_id=user.id,
        checkin_date=today,
        study_minutes=data.study_minutes,
        mood=data.mood,
        note=data.note,
    )
    db.add(checkin)

    # 更新连续签到天数
    yesterday = today - timedelta(days=1)
    yesterday_checkin = await db.execute(
        select(Checkin).where(
            and_(Checkin.user_id == user.id, Checkin.checkin_date == yesterday)
        )
    )
    if yesterday_checkin.scalar_one_or_none():
        user.checkin_streak += 1
    else:
        user.checkin_streak = 1

    # 签到经验值
    base_exp = 20
    streak_bonus = min(user.checkin_streak * 2, 20)  # 连续签到加成，上限20
    user.add_exp(base_exp + streak_bonus)

    await db.flush()
    await db.refresh(checkin)
    return checkin


# ── 仪表盘 ────────────────────────────────────────

@router.get("/dashboard", response_model=DashboardData)
async def get_dashboard(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """获取仪表盘数据"""
    today = date.today()

    # 今日任务
    tasks_result = await db.execute(
        select(DailyTask).where(
            and_(DailyTask.user_id == user.id, DailyTask.task_date == today)
        )
    )
    today_tasks = tasks_result.scalars().all()

    # 最近7天学习时长
    weekly_minutes = []
    for i in range(6, -1, -1):
        d = today - timedelta(days=i)
        checkin_result = await db.execute(
            select(Checkin).where(
                and_(Checkin.user_id == user.id, Checkin.checkin_date == d)
            )
        )
        checkin = checkin_result.scalar_one_or_none()
        weekly_minutes.append(checkin.study_minutes if checkin else 0)

    # 知识掌握度
    progress_result = await db.execute(
        select(KnowledgeProgress).where(KnowledgeProgress.user_id == user.id)
    )
    knowledge = progress_result.scalars().all()

    # 当前计划
    plan_result = await db.execute(
        select(StudyPlan).where(
            and_(StudyPlan.user_id == user.id, StudyPlan.is_active == True)
        ).order_by(StudyPlan.start_date.desc()).limit(1)
    )
    current_plan = plan_result.scalar_one_or_none()

    # 距考试天数
    days_until = (user.exam_date - today).days if user.exam_date else None

    return DashboardData(
        user=UserProfile.model_validate(user),
        today_tasks=[DailyTaskOut.model_validate(t) for t in today_tasks],
        today_completed=sum(1 for t in today_tasks if t.completed),
        today_total=len(today_tasks),
        weekly_study_minutes=weekly_minutes,
        knowledge_progress=[KnowledgeProgressOut.model_validate(k) for k in knowledge],
        current_plan=StudyPlanOut.model_validate(current_plan) if current_plan else None,
        days_until_exam=days_until,
    )
