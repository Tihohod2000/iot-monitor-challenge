"""
Pytest configuration and fixtures.
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
import sys
from pathlib import Path

# Добавляем backend в path
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))


@pytest.fixture(scope="function")
def mock_db_session():
    """Фикстура для мока сессии БД."""
    with patch("app.models.SessionLocal") as mock_session_local:
        mock_session = MagicMock()
        mock_session_local.return_value.__enter__ = MagicMock(return_value=mock_session)
        mock_session_local.return_value.__exit__ = MagicMock(return_value=None)
        yield mock_session


@pytest.fixture(scope="function")
def mock_telegram_success():
    """Фикстура для успешного ответа Telegram API."""
    with patch("httpx.Client.post") as mock_post:
        mock_response = MagicMock()
        mock_response.raise_for_status = MagicMock()
        mock_post.return_value = mock_response
        yield mock_post


@pytest.fixture(scope="function")
def mock_telegram_failure():
    """Фикстура для ошибки Telegram API."""
    with patch("httpx.Client.post") as mock_post:
        import httpx
        mock_post.side_effect = httpx.HTTPStatusError(
            "Server error",
            request=MagicMock(),
            response=MagicMock(status_code=500)
        )
        yield mock_post


@pytest.fixture
def client():
    """Фикстура для HTTP клиента FastAPI."""
    # Мокаем init_db чтобы не подключаться к реальной БД
    with patch("app.main.init_db"):
        from app.main import app
        with TestClient(app) as c:
            yield c
