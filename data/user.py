from sqlalchemy import Column, BigInteger, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db_sessions import Base


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    vk_id = Column(BigInteger, unique=True, nullable=False)
    state = Column(String, nullable=False, default="")
    tasks = relationship("Task", back_populates="user", order_by="Task.id", cascade="all, delete-orphan",)