"""
Тесты для webhook-эндпоинта и Celery-задач.
"""

import pytest
from unittest.mock import patch, MagicMock
from datetime import datetime


class TestWebhookValidData:
    """Тесты валидных данных webhook."""

    def test_webhook_valid_data(self, client):
        """
        1. test_webhook_valid_data — отправка корректных данных, ожидаем 200 + task_id
        """
        payload = {
            "sensor_id": "sensor-01",
            "location": "Склад А",
            "temperature": 52.3,
            "humidity": 45.0,
            "timestamp": "2026-03-04T10:30:00Z",
        }

        with patch("app.api.webhooks.process_sensor_event.delay") as mock_delay:
            mock_delay.return_value = MagicMock(id="test-task-id-123")
            response = client.post("/webhooks/sensor", json=payload)

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "accepted"
        assert "task_id" in data
        assert data["task_id"] == "test-task-id-123"
        # Проверяем что delay был вызван (без строгой проверки аргументов)
        mock_delay.assert_called_once()


class TestWebhookInvalidData:
    """Тесты невалидных данных webhook."""

    def test_webhook_missing_fields(self, client):
        """
        2. test_webhook_invalid_data — отправка без обязательных полей, ожидаем 422
        """
        payload = {"sensor_id": "sensor-01"}  # остальные поля

        response = client.post("/webhooks/sensor", json=payload)
        assert response.status_code == 422

    def test_webhook_invalid_temperature(self, client):
        """Отправка с некорректной температурой (строка вместо числа) — ожидаем 422."""
        payload = {
            "sensor_id": "sensor-01",
            "location": "Склад А",
            "temperature": "not-a-number",
            "humidity": 45.0,
            "timestamp": "2026-03-04T10:30:00Z",
        }

        response = client.post("/webhooks/sensor", json=payload)
        assert response.status_code == 422

    def test_webhook_invalid_timestamp(self, client):
        """Отправка с некорректным timestamp — ожидаем 422."""
        payload = {
            "sensor_id": "sensor-01",
            "location": "Склад А",
            "temperature": 25.0,
            "humidity": 45.0,
            "timestamp": "invalid-date",
        }

        response = client.post("/webhooks/sensor", json=payload)
        assert response.status_code == 422

    def test_webhook_empty_body(self, client):
        """Отправка пустого тела — ожидаем 422."""
        response = client.post("/webhooks/sensor", json={})
        assert response.status_code == 422


class TestSeverityClassification:
    """
    5. test_severity_classification — правильное определение severity по rules.json
    """

    @pytest.mark.parametrize("temperature,humidity,expected", [
        # Нормальные значения
        (25, 50, "normal"),
        (30, 70, "normal"),
        (35, 80, "normal"),  # На границе — ещё норма
        # Warning: temperature > 35 или humidity > 80
        (36, 50, "warning"),
        (40, 60, "warning"),
        (25, 81, "warning"),
        (30, 90, "warning"),
        # Critical: temperature > 50 или humidity > 95
        (51, 50, "critical"),
        (60, 40, "critical"),
        (25, 96, "critical"),
        (30, 99, "critical"),
        # Оба критические
        (55, 97, "critical"),
    ])
    def test_severity_classification(self, temperature, humidity, expected):
        """Проверка правильного определения severity."""
        from app.tasks.process import _determine_severity

        result = _determine_severity(temperature, humidity)
        assert result == expected, f"Expected {expected} for t={temperature}, h={humidity}"


class TestProcessEventSuccess:
    """
    3. test_process_event_success — Celery-задача успешно обрабатывает событие
    """

    def test_process_event_normal_severity(self, mock_telegram_success):
        """Celery-задача успешно обрабатывает событие с normal severity."""
        from app.tasks.process import process_sensor_event
        from app.models.event import Severity

        event_data = {
            "sensor_id": "sensor-01",
            "location": "Склад А",
            "temperature": 25.0,
            "humidity": 50.0,
            "timestamp": datetime.now().isoformat(),
        }

        # Мок для БД внутри задачи
        with patch("app.models.SessionLocal") as mock_session_local:
            mock_session = MagicMock()
            mock_session_local.return_value = mock_session

            result = process_sensor_event(event_data)

            assert result["status"] == "processed"
            # Telegram не вызывается для normal severity
            mock_telegram_success.assert_not_called()
            # БД вызвана
            mock_session.add.assert_called()
            mock_session.commit.assert_called()

    def test_process_event_warning_severity(self, mock_telegram_success):
        """Celery-задача успешно обрабатывает событие с warning severity."""
        from app.tasks.process import process_sensor_event

        event_data = {
            "sensor_id": "sensor-02",
            "location": "Серверная",
            "temperature": 40.0,  # warning
            "humidity": 50.0,
            "timestamp": datetime.now().isoformat(),
        }

        with patch("app.models.SessionLocal") as mock_session_local:
            mock_session = MagicMock()
            mock_session_local.return_value = mock_session

            result = process_sensor_event(event_data)

            assert result["status"] == "processed"
            # Telegram не вызывается для warning severity
            mock_telegram_success.assert_not_called()

    def test_process_event_critical_severity(self, mock_telegram_success):
        """Celery-задача успешно обрабатывает событие с critical severity."""
        from app.tasks.process import process_sensor_event

        event_data = {
            "sensor_id": "sensor-03",
            "location": "Склад Б",
            "temperature": 55.0,  # critical
            "humidity": 50.0,
            "timestamp": datetime.now().isoformat(),
        }

        with patch("app.models.SessionLocal") as mock_session_local:
            mock_session = MagicMock()
            mock_session_local.return_value = mock_session

            result = process_sensor_event(event_data)

            assert result["status"] == "processed"
            # Telegram вызывается для critical severity
            mock_telegram_success.assert_called()


class TestProcessEventTelegramRetry:
    """
    4. test_process_event_telegram_retry — Celery-задача делает retry при ошибке Telegram
    """

    def test_process_event_telegram_retry(self, mock_telegram_failure):
        """Celery-задача делает retry при ошибке Telegram API."""
        from app.tasks.process import process_sensor_event
        from celery.exceptions import Retry

        event_data = {
            "sensor_id": "sensor-01",
            "location": "Склад А",
            "temperature": 55.0,  # critical
            "humidity": 50.0,
            "timestamp": datetime.now().isoformat(),
        }

        with patch("app.models.SessionLocal") as mock_session_local:
            mock_session = MagicMock()
            mock_session_local.return_value = mock_session

            # Задача должна выбросить исключение для retry
            with pytest.raises(Exception):
                process_sensor_event(event_data)

            # Проверяем, что был вызов Telegram API
            mock_telegram_failure.assert_called()

    def test_process_event_db_commit(self, mock_telegram_success):
        """Проверка, что событие сохраняется в БД с commit."""
        from app.tasks.process import process_sensor_event

        event_data = {
            "sensor_id": "sensor-01",
            "location": "Тест",
            "temperature": 25.0,
            "humidity": 50.0,
            "timestamp": datetime.now().isoformat(),
        }

        with patch("app.models.SessionLocal") as mock_session_local:
            mock_session = MagicMock()
            mock_session_local.return_value = mock_session

            process_sensor_event(event_data)

            mock_session.add.assert_called_once()
            mock_session.commit.assert_called_once()


class TestEventsAPI:
    """Дополнительные тесты для GET /api/events."""

    def test_get_events_empty(self, client):
        """Получение пустого списка событий."""
        with patch("app.api.events.SessionLocal") as mock_session_local:
            mock_session = MagicMock()
            mock_session.query.return_value.filter.return_value.order_by.return_value.offset.return_value.limit.return_value.all.return_value = []
            mock_session_local.return_value.__enter__ = MagicMock(return_value=mock_session)
            mock_session_local.return_value.__exit__ = MagicMock(return_value=None)

            response = client.get("/api/events")

        assert response.status_code == 200
        assert response.json() == []

    def test_get_events_with_filters(self, client):
        """Получение событий с фильтрами."""
        with patch("app.api.events.SessionLocal") as mock_session_local:
            mock_session = MagicMock()
            mock_session.query.return_value.filter.return_value.order_by.return_value.offset.return_value.limit.return_value.all.return_value = []
            mock_session_local.return_value.__enter__ = MagicMock(return_value=mock_session)
            mock_session_local.return_value.__exit__ = MagicMock(return_value=None)

            response = client.get(
                "/api/events",
                params={"severity": "critical", "sensor_id": "sensor-01", "limit": 10, "offset": 0}
            )

        assert response.status_code == 200

    def test_get_events_pagination(self, client):
        """Проверка пагинации."""
        with patch("app.api.events.SessionLocal") as mock_session_local:
            mock_session = MagicMock()
            mock_session.query.return_value.filter.return_value.order_by.return_value.offset.return_value.limit.return_value.all.return_value = []
            mock_session_local.return_value.__enter__ = MagicMock(return_value=mock_session)
            mock_session_local.return_value.__exit__ = MagicMock(return_value=None)

            # Default limit = 50
            response = client.get("/api/events")
            assert response.status_code == 200

            # Custom limit
            response = client.get("/api/events", params={"limit": 20, "offset": 10})
            assert response.status_code == 200
