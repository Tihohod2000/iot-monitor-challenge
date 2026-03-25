"""
Celery-задача обработки событий от датчиков.
"""

from app.tasks import celery_app


def _determine_severity(temperature: float, humidity: float) -> str:
    """
    Определяет уровень серьёзности события по правилам:
    - temperature > 50 или humidity > 95 → critical
    - temperature > 35 или humidity > 80 → warning
    - иначе → normal
    """
    if temperature > 50 or humidity > 95:
        return "critical"
    if temperature > 35 or humidity > 80:
        return "warning"
    return "normal"


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def process_sensor_event(self, event_data: dict):
    """
    Обрабатывает событие от датчика:
    - Определяет severity по правилам
    - Если critical — отправляет уведомление в Telegram (mock API)
    - Сохраняет событие в PostgreSQL
    """
    from app.config import settings
    from app.models import SessionLocal
    from app.models.event import SensorEvent, Severity
    import httpx

    temperature = event_data["temperature"]
    humidity = event_data["humidity"]

    severity_str = _determine_severity(temperature, humidity)
    severity = Severity(severity_str)

    event = SensorEvent(
        sensor_id=event_data["sensor_id"],
        location=event_data["location"],
        temperature=temperature,
        humidity=humidity,
        severity=severity,
        notification_sent=False,
        created_at=event_data["timestamp"],
    )

    if severity == Severity.CRITICAL:
        try:
            with httpx.Client() as client:
                response = client.post(
                    f"{settings.telegram_api_url}/bot{settings.telegram_bot_token}/sendMessage",
                    json={
                        "chat_id": settings.telegram_chat_id,
                        "text": f"🚨 CRITICAL: {event_data['sensor_id']} ({event_data['location']}) — {temperature}°C",
                    },
                )
                response.raise_for_status()
                event.notification_sent = True
        except Exception as exc:
            raise self.retry(exc=exc)

    session = SessionLocal()
    try:
        session.add(event)
        session.commit()
        event_id = event.id
    finally:
        session.close()

    return {"status": "processed", "event_id": event_id}
