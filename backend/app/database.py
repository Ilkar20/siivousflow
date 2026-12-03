import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.database_url import normalize_database_url

DATABASE_URL = normalize_database_url(
    os.environ.get("DATABASE_URL", "postgresql+psycopg://siivousflow:siivousflow_dev@db:5432/siivousflow")
)
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def check_database() -> bool:
    with engine.connect() as connection:
        return connection.execute(text("SELECT 1")).scalar_one() == 1
