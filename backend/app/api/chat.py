"""对话 API — 与 Agent 交互的统一入口"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.study import Conversation
from app.schemas.schemas import ChatMessage, ChatResponse
from app.agents.orchestrator import run_agent

router = APIRouter(prefix="/api/chat", tags=["对话"])


@router.post("/", response_model=ChatResponse)
async def chat(
    data: ChatMessage,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    统一聊天入口。
    用户发消息 → 调度中心判断意图 → 路由到对应 Agent → 返回响应
    """
    # 保存用户消息
    db.add(Conversation(
        user_id=user.id,
        agent_type="user",
        role="user",
        content=data.message,
    ))

    # 调用 Agent 调度中心
    result = await run_agent(user=user, message=data.message, db=db)

    # 保存 Agent 响应
    db.add(Conversation(
        user_id=user.id,
        agent_type=result.agent_type,
        role="assistant",
        content=result.reply,
    ))

    await db.flush()
    return result
