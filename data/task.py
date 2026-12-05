from sqlalchemy import Column, Boolean, ForeignKey, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db_sessions import Base


class Task(Base):
    __tablename__ = "tasks"
    id = Column(Integer, primary_key=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"))
    text = Column(Text, nullable=False)
    is_done = Column(Boolean, nullable=False, default=False)
    user = relationship("User", back_populates="tasks")
