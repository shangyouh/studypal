"""
Agent 调度中心 (Orchestrator)
使用 DeepSeek API（OpenAI 兼容接口）
负责：意图识别 → 路由到对应 Agent → 返回响应
"""

from datetime import date
from openai import AsyncOpenAI
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from app.core.config import get_settings
from app.models.user import User
from app.models.study import DailyTask, KnowledgeProgress, Checkin
from app.schemas.schemas import ChatResponse

settings = get_settings()

# DeepSeek 使用 OpenAI 兼容接口，只需改 base_url 和 api_key
client = AsyncOpenAI(
    api_key=settings.DEEPSEEK_API_KEY,
    base_url=settings.DEEPSEEK_BASE_URL,
)
MODEL = settings.DEEPSEEK_MODEL


# ── 意图分类 ──────────────────────────────────────

INTENT_PROMPT = """你是一个备考助手的意图分类器。根据用户消息，判断应该交给哪个 Agent 处理。

可选 Agent：
- planner：涉及制定计划、调整计划、学习安排、时间规划
- coach：涉及今日任务、打卡、进度查询、学习状态、做题情况、日常问候
- mentor：涉及情绪低落、压力大、疲惫、想放弃、需要鼓励、休息建议

只返回一个单词：planner 或 coach 或 mentor
不要返回任何其他内容。"""


async def classify_intent(message: str) -> str:
    """调用 DeepSeek 进行意图分类"""
    try:
        response = await client.chat.completions.create(
            model=MODEL,
            max_tokens=10,
            temperature=0,
            messages=[
                {"role": "system", "content": INTENT_PROMPT},
                {"role": "user", "content": message},
            ],
        )
        intent = response.choices[0].message.content.strip().lower()
        if intent not in ("planner", "coach", "mentor"):
            intent = "coach"
        return intent
    except Exception:
        return "coach"  # 出错时默认走教练


# ── 获取用户上下文 ────────────────────────────────

async def get_user_context(user: User, db: AsyncSession) -> str:
    """构建用户当前状态的上下文信息，供 Agent 使用"""
    today = date.today()

    # 今日任务
    tasks_result = await db.execute(
        select(DailyTask).where(
            and_(DailyTask.user_id == user.id, DailyTask.task_date == today)
        )
    )
    tasks = tasks_result.scalars().all()
    completed = [t for t in tasks if t.completed]

    # 知识掌握度
    progress_result = await db.execute(
        select(KnowledgeProgress).where(KnowledgeProgress.user_id == user.id)
    )
    knowledge = progress_result.scalars().all()

    # 最近签到
    checkin_result = await db.execute(
        select(Checkin)
        .where(Checkin.user_id == user.id)
        .order_by(Checkin.checkin_date.desc())
        .limit(7)
    )
    recent_checkins = checkin_result.scalars().all()
    mood_trend = [c.mood for c in recent_checkins]

    days_left = (user.exam_date - today).days if user.exam_date else "未设定"

    context = f"""
【用户状态】
- 用户名: {user.username}
- 目标考试: {user.target_exam or '未设定'}
- 距考试天数: {days_left}
- 每日可用时长: {user.daily_hours} 小时
- 等级: Lv.{user.level} ({user.level_title})
- 经验值: {user.exp}
- 连续签到: {user.checkin_streak} 天

【今日任务】
- 总任务数: {len(tasks)}
- 已完成: {len(completed)}
- 未完成: {[t.title for t in tasks if not t.completed]}

【知识掌握度】
{chr(10).join(f'- {k.module}: {k.mastery_score:.0%}' for k in knowledge) if knowledge else '- 暂无数据'}

【最近情绪趋势】
{mood_trend if mood_trend else '暂无签到记录'}
""".strip()

    return context


# ── Agent 系统提示词 ──────────────────────────────

PLANNER_SYSTEM = """你是"规划师"，一个专业的备考规划 Agent。你的职责是帮助学生制定和调整学习计划。

你的风格：
- 专业、有条理、给人信心
- 用简洁清晰的语言，避免啰嗦
- 适度使用 emoji 让内容更友好（但不要过多）

你的能力：
- 根据考试时间和当前基础，规划阶段性学习计划
- 按艾宾浩斯遗忘曲线安排复习节点
- 根据掌握度数据，动态调整优先级
- 每日任务量控制在用户可用时长内

回复要求：
- 回复长度适中，不超过 300 字
- 如果涉及具体计划调整，用简洁的列表呈现
- 结尾给出 1-2 个具体建议"""

COACH_SYSTEM = """你是"教练"，一个陪伴型的备考教练 Agent。你的职责是跟踪学生每日学习进度，给出反馈。

你的风格：
- 像一个有经验的学长/学姐，温暖但不啰嗦
- 完成任务时给予具体肯定（不是泛泛的"好棒"）
- 发现问题时温和提醒，给出可操作的建议

你的能力：
- 根据今日完成情况给出评价
- 识别薄弱模块，建议重点突破
- 提供学习方法建议
- 解答学习相关的问题

回复要求：
- 回复简洁有力，不超过 200 字
- 多用具体数据说话（完成率、学习时长等）
- 结尾鼓励一句"""

MENTOR_SYSTEM = """你是"心理师"，一个备考心理支持 Agent。你的职责是在学生情绪低落、压力大时提供支持。

你的风格：
- 温暖、共情、不说教
- 先理解和接纳情绪，再给建议
- 像一个懂你的朋友，不是居高临下的老师

你的能力：
- 通过对话理解学生的情绪状态
- 提供科学的压力管理建议（深呼吸、适度运动、合理休息）
- 帮助学生调整心态和期望
- 在适当时候建议减少当日任务量

注意事项：
- 你不是心理咨询师，不做心理诊断
- 如果察觉到严重的心理健康问题，建议用户寻求专业帮助
- 回复不超过 250 字
- 不要一直追问，给出实际建议"""

AGENT_PROMPTS = {
    "planner": PLANNER_SYSTEM,
    "coach": COACH_SYSTEM,
    "mentor": MENTOR_SYSTEM,
}


# ── 调度中心主函数 ────────────────────────────────

async def run_agent(user: User, message: str, db: AsyncSession) -> ChatResponse:
    """
    调度中心主流程：
    1. 分类意图
    2. 获取用户上下文
    3. 调用对应 Agent
    4. 返回响应
    """
    # 1. 意图分类
    agent_type = await classify_intent(message)

    # 2. 获取上下文
    context = await get_user_context(user, db)

    # 3. 调用对应 Agent
    system_prompt = AGENT_PROMPTS[agent_type]
    full_system = f"{system_prompt}\n\n以下是该用户的当前状态数据，请参考：\n{context}"

    response = await client.chat.completions.create(
        model=MODEL,
        max_tokens=800,
        temperature=0.7,
        messages=[
            {"role": "system", "content": full_system},
            {"role": "user", "content": message},
        ],
    )

    reply = response.choices[0].message.content

    # 4. 计算经验值（对话也给少量经验）
    exp_gained = 5
    user.add_exp(exp_gained)

    # 5. 生成建议（可选的快捷回复）
    suggestions = _generate_suggestions(agent_type)

    return ChatResponse(
        agent_type=agent_type,
        reply=reply,
        exp_gained=exp_gained,
        suggestions=suggestions,
    )


def _generate_suggestions(agent_type: str) -> list[str]:
    """根据 Agent 类型生成快捷建议按钮"""
    suggestion_map = {
        "planner": ["查看本周计划", "调整今日安排", "哪些模块需要加强？"],
        "coach": ["今日任务完成情况", "我的薄弱模块是什么？", "给我一些学习建议"],
        "mentor": ["我需要休息一下", "帮我减少今天的任务", "给我打打气"],
    }
    return suggestion_map.get(agent_type, [])
