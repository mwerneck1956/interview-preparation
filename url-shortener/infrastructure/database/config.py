from os import getenv
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import URL, make_url


load_dotenv(Path(__file__).resolve().parents[2] / ".env")


def get_database_url() -> URL:
    if database_url := getenv("DATABASE_URL"):
        url = make_url(database_url)
        if url.drivername not in ("postgresql", "postgresql+psycopg"):
            raise ValueError("DATABASE_URL must use PostgreSQL with psycopg")
        return url.set(drivername="postgresql+psycopg")

    return URL.create(
        "postgresql+psycopg",
        username=getenv("POSTGRES_USER", "url_shortener"),
        password=getenv("POSTGRES_PASSWORD", "url_shortener"),
        host=getenv("POSTGRES_HOST", "localhost"),
        port=int(getenv("POSTGRES_PORT", "5433")),
        database=getenv("POSTGRES_DB", "url_shortener"),
    )
