import os
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv()


class Settings:
    metadata_db_url: str = os.environ.get(
        "METADATA_DB_URL", "postgresql+psycopg://etl_app:changeme@localhost:5432/etl_metadata"
    )
    connection_secret_key: str = os.environ.get("CONNECTION_SECRET_KEY", "")
    staging_schema: str = os.environ.get("STAGING_SCHEMA", "staging")


@lru_cache
def get_settings() -> Settings:
    return Settings()
