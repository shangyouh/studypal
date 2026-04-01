"""用户模型"""

from datetime import datetime, timezone, date
from sqlalchemy import String, Integer, Float, Date, DateTime, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    email: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(200))

    # 备考信息
    target_exam: Mapped[str | None] = mapped_column(String(100), nullable=True)  # 考试类型
    exam_date: Mapped[date | None] = mapped_column(Date, nullable=True)  # 考试日期
    daily_hours: Mapped[float] = mapped_column(Float, default=4.0)  # 每日可用学习时长
    self_assessment: Mapped[str | None] = mapped_column(Text, nullable=True)  # 基础自评

    # 游戏化数据
    level: Mapped[int] = mapped_column(Integer, default=1)
    exp: Mapped[int] = mapped_column(Integer, default=0)
    checkin_streak: Mapped[int] = mapped_column(Integer, default=0)

    # 时间戳
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # 关系
    study_plans = relationship("StudyPlan", back_populates="user", lazy="selectin")
    daily_tasks = relationship("DailyTask", back_populates="user", lazy="selectin")
    checkins = relationship("Checkin", back_populates="user", lazy="selectin")

    @property
    def level_title(self) -> str:
        """等级称号"""
        titles = {
            (1, 5): "新手学徒",
            (6, 15): "基础战士",
            (16, 30): "强化骑士",
            (31, 50): "冲刺将军",
            (51, 100): "上岸王者",
        }
        for (low, high), title in titles.items():
            if low <= self.level <= high:
                return title
        return "传奇学霸"

    def add_exp(self, amount: int):
        """增加经验值并检查升级"""
        self.exp += amount
        # 每100经验升一级，逐级递增
        exp_for_next = self.level * 100
        while self.exp >= exp_for_next:
            self.exp -= exp_for_next
            self.level += 1
            exp_for_next = self.level * 100
