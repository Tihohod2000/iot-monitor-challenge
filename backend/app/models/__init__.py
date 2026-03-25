from app.config import settings
from app.models.event import Base, SensorEvent, Severity
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

engine = create_engine(settings.database_url.replace("+asyncpg", ""))
SessionLocal = sessionmaker(bind=engine)


def init_db():
    """Инициализирует БД, создавая таблицы."""
    Base.metadata.create_all(bind=engine)
