"""
Webhook endpoint для приёма данных от IoT-датчиков.
"""

from datetime import datetime

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.tasks.process import process_sensor_event

router = APIRouter()


class SensorEventInput(BaseModel):
    """Модель для валидации входных данных от датчика."""

    sensor_id: str = Field(..., description="Идентификатор датчика")
    location: str = Field(..., description="Местоположение датчика")
    temperature: float = Field(..., description="Температура")
    humidity: float = Field(..., description="Влажность")
    timestamp: datetime = Field(..., description="Время события в ISO 8601")


@router.post("/sensor")
async def receive_sensor_event(event: SensorEventInput):
    """
    Принимает событие от IoT-датчика и отправляет на асинхронную обработку в Celery.
    """
    task = process_sensor_event.delay(event.model_dump())
    return {"status": "accepted", "task_id": task.id}
