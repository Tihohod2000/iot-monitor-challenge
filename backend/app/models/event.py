"""
SQLAlchemy модель для хранения событий датчиков.
"""

from datetime import datetime
from enum import Enum

from sqlalchemy import Column, DateTime, Enum as SQLEnum, Integer, String, Float, Boolean
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class Severity(str, Enum):
    """Уровни серьёзности событий."""

    NORMAL = "normal"
    WARNING = "warning"
    CRITICAL = "critical"


class SensorEvent(Base):
    """Модель события от датчика."""

    __tablename__ = "sensor_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    sensor_id = Column(String, nullable=False, index=True)
    location = Column(String, nullable=False)
    temperature = Column(Float, nullable=False)
    humidity = Column(Float, nullable=False)
    severity = Column(SQLEnum(Severity), nullable=False, default=Severity.NORMAL)
    notification_sent = Column(Boolean, nullable=False, default=False)
    error_message = Column(String, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
