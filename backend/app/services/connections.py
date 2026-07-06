from dataclasses import dataclass

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from .. import models
from .crypto import decrypt_password

_DRIVER_BY_TYPE = {
    "postgresql": "postgresql+psycopg",
    "oracle": "oracle+oracledb",
    "mysql": "mysql+pymysql",
}


@dataclass
class ConnectionInput:
    db_type: str  # postgresql | oracle | mysql
    host: str
    port: int
    database_name: str
    username: str
    password: str


def build_url(conn: ConnectionInput) -> str:
    driver = _DRIVER_BY_TYPE.get(conn.db_type)
    if not driver:
        raise ValueError(f"Unsupported db_type: {conn.db_type}")

    if conn.db_type == "oracle":
        # oracledb thin mode DSN: host:port/service_name
        return (
            f"{driver}://{conn.username}:{conn.password}@"
            f"{conn.host}:{conn.port}/?service_name={conn.database_name}"
        )
    return f"{driver}://{conn.username}:{conn.password}@{conn.host}:{conn.port}/{conn.database_name}"


def make_engine(conn: ConnectionInput) -> Engine:
    return create_engine(build_url(conn), future=True, pool_pre_ping=True)


def engine_for_stored_connection(connection: models.Connection) -> Engine:
    conn = ConnectionInput(
        db_type=connection.db_type,
        host=connection.host,
        port=connection.port,
        database_name=connection.database_name,
        username=connection.username,
        password=decrypt_password(connection.encrypted_password),
    )
    return make_engine(conn)


def test_connection(conn: ConnectionInput) -> tuple[bool, str]:
    try:
        engine = make_engine(conn)
        with engine.connect() as c:
            c.execute(text("SELECT 1"))
        engine.dispose()
        return True, "Connected successfully"
    except Exception as exc:  # noqa: BLE001 - surfaced to the user as-is
        return False, str(exc)
