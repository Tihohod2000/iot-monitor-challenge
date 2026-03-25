"""
API для получения списка событий.
"""

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Query
from sqlalchemy import desc

from app.models import SessionLocal
from app.models.event import SensorEvent, Severity

router = APIRouter()


@router.get("/events")
def get_events(
    severity: Optional[Severity] = Query(None, description="Фильтр по severity"),
    sensor_id: Optional[str] = Query(None, description="Фильтр по sensor_id"),
    date_from: Optional[datetime] = Query(None, description="Начальная дата"),
    date_to: Optional[datetime] = Query(None, description="Конечная дата"),
    limit: int = Query(50, ge=1, le=100, description="Лимит записей"),
    offset: int = Query(0, ge=0, description="Смещение"),
):
    """
    Возвращает список событий с фильтрацией, пагинацией и сортировкой.
    """
    session = SessionLocal()
    try:
        query = session.query(SensorEvent)

        if severity:
            query = query.filter(SensorEvent.severity == severity)
        if sensor_id:
            query = query.filter(SensorEvent.sensor_id == sensor_id)
        if date_from:
            query = query.filter(SensorEvent.created_at >= date_from)
        if date_to:
            query = query.filter(SensorEvent.created_at <= date_to)

        query = query.order_by(desc(SensorEvent.created_at))
        events = query.offset(offset).limit(limit).all()

        return [
            {
                "id": e.id,
                "sensor_id": e.sensor_id,
                "location": e.location,
                "temperature": e.temperature,
                "humidity": e.humidity,
                "severity": e.severity.value,
                "notification_sent": e.notification_sent,
                "error_message": e.error_message,
                "created_at": e.created_at.isoformat(),
            }
            for e in events
        ]
    finally:
        session.close()
