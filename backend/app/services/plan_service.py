"""
计划生成服务
调用 DeepSeek 根据用户目标生成备考计划和每日任务
"""

import json
from datetime import date, timedelta
from openai import AsyncOpenAI
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import get_settings
from app.models.user import User
from app.models.study import StudyPlan, DailyTask

settings = get_settings()
client = AsyncOpenAI(
    api_key=settings.DEEPSEEK_API_KEY,
    base_url=settings.DEEPSEEK_BASE_URL,
)
MODEL = settings.DEEPSEEK_MODEL


PLAN_GENERATION_PROMPT = """你是一个专业的备考规划师。请根据以下信息，生成本周（7天）的每日学习任务。

考试类型: {target_exam}
考试日期: {exam_date}
距考试天数: {days_left}
每日可用学习时长: {daily_hours} 小时
知识模块: {modules}
用户自评: {self_assessment}

要求：
1. 每天安排 1 个主攻模块 + 1 个复习模块
2. 掌握度低的模块优先安排
3. 每日总学习时间不超过用户可用时长
4. 每个任务标注类型（study=新学习, review=复习, exercise=练习）
5. 任务描述要具体可操作

请严格按以下 JSON 格式返回，不要包含任何其他内容（不要用 markdown 代码块包裹）：
{{
  "plan_title": "第X周学习计划",
  "plan_description": "简要说明本周重点",
  "daily_tasks": [
    {{
      "day_offset": 0,
      "tasks": [
        {{
          "module": "模块名",
          "title": "具体任务标题",
          "description": "详细描述",
          "task_type": "study",
          "estimated_minutes": 60,
          "exp_reward": 15
        }}
      ]
    }}
  ]
}}

day_offset: 0=今天, 1=明天, ... 6=第7天
exp_reward: 根据任务难度和时长给 10-30 分
"""


async def generate_weekly_plan(user: User, modules: list[str], db: AsyncSession) -> StudyPlan:
    """
    调用 DeepSeek 生成一周的学习计划和每日任务
    """
    today = date.today()
    days_left = (user.exam_date - today).days if user.exam_date else 180

    prompt = PLAN_GENERATION_PROMPT.format(
        target_exam=user.target_exam or "未指定",
        exam_date=user.exam_date or "未指定",
        days_left=days_left,
        daily_hours=user.daily_hours,
        modules=", ".join(modules),
        self_assessment=user.self_assessment or "无",
    )

    response = await client.chat.completions.create(
        model=MODEL,
        max_tokens=2000,
        temperature=0.3,
        messages=[{"role": "user", "content": prompt}],
    )

    # 解析 JSON 响应
    raw = response.choices[0].message.content.strip()
    # 去掉可能的 markdown 代码块包裹
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1]
        raw = raw.rsplit("```", 1)[0]

    plan_data = json.loads(raw)

    # 确定计划阶段
    if days_left > 120:
        phase = "foundation"
    elif days_left > 45:
        phase = "intensive"
    else:
        phase = "sprint"

    # 创建计划
    plan = StudyPlan(
        user_id=user.id,
        phase=phase,
        title=plan_data.get("plan_title", "第1周学习计划"),
        description=plan_data.get("plan_description", ""),
        start_date=today,
        end_date=today + timedelta(days=6),
        is_active=True,
    )
    db.add(plan)
    await db.flush()

    # 创建每日任务
    for day_data in plan_data.get("daily_tasks", []):
        day_offset = day_data.get("day_offset", 0)
        task_date = today + timedelta(days=day_offset)

        for task_info in day_data.get("tasks", []):
            task = DailyTask(
                user_id=user.id,
                plan_id=plan.id,
                task_date=task_date,
                module=task_info.get("module", "未分类"),
                title=task_info.get("title", "学习任务"),
                description=task_info.get("description"),
                task_type=task_info.get("task_type", "study"),
                estimated_minutes=task_info.get("estimated_minutes", 60),
                exp_reward=task_info.get("exp_reward", 10),
            )
            db.add(task)

    await db.flush()
    await db.refresh(plan)
    return plan
