import enum
from datetime import datetime

from sqlalchemy import (
    Enum,
    ForeignKey,
    JSON,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class ConnectionRole(str, enum.Enum):
    source = "source"
    target = "target"


class DetectionType(str, enum.Enum):
    auto = "auto"
    manual = "manual"


class TransformType(str, enum.Enum):
    rename = "rename"
    cast = "cast"
    null_handling = "null_handling"
    default = "default"
    filter = "filter"


class JobStatus(str, enum.Enum):
    draft = "draft"
    ready = "ready"
    archived = "archived"


class RunStatus(str, enum.Enum):
    running = "running"
    success = "success"
    partial = "partial"
    failed = "failed"


class FkValidationStatus(str, enum.Enum):
    pass_ = "pass"
    fail = "fail"
    not_applicable = "not_applicable"


class Connection(Base):
    __tablename__ = "connections"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    db_type: Mapped[str] = mapped_column(String(30))  # postgresql | oracle | mysql
    host: Mapped[str] = mapped_column(String(255))
    port: Mapped[int]
    database_name: Mapped[str] = mapped_column(String(120))
    username: Mapped[str] = mapped_column(String(120))
    encrypted_password: Mapped[str] = mapped_column(String(500))
    role: Mapped[ConnectionRole] = mapped_column(Enum(ConnectionRole))
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)

    source_tables: Mapped[list["SourceTable"]] = relationship(back_populates="connection")


class SourceTable(Base):
    __tablename__ = "source_tables"
    __table_args__ = (UniqueConstraint("connection_id", "schema_name", "table_name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    connection_id: Mapped[int] = mapped_column(ForeignKey("connections.id"))
    schema_name: Mapped[str] = mapped_column(String(120))
    table_name: Mapped[str] = mapped_column(String(120))
    primary_key_column: Mapped[str | None] = mapped_column(String(120), nullable=True)
    is_selected: Mapped[bool] = mapped_column(default=False)

    connection: Mapped["Connection"] = relationship(back_populates="source_tables")


class TableRelationship(Base):
    __tablename__ = "table_relationships"

    id: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("etl_jobs.id"))
    parent_table_id: Mapped[int] = mapped_column(ForeignKey("source_tables.id"))
    child_table_id: Mapped[int] = mapped_column(ForeignKey("source_tables.id"))
    parent_column: Mapped[str] = mapped_column(String(120))
    child_column: Mapped[str] = mapped_column(String(120))
    detection_type: Mapped[DetectionType] = mapped_column(Enum(DetectionType))


class EtlJob(Base):
    __tablename__ = "etl_jobs"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    source_connection_id: Mapped[int] = mapped_column(ForeignKey("connections.id"))
    target_connection_id: Mapped[int] = mapped_column(ForeignKey("connections.id"))
    status: Mapped[JobStatus] = mapped_column(Enum(JobStatus), default=JobStatus.draft)
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(default=datetime.utcnow, onupdate=datetime.utcnow)

    job_tables: Mapped[list["JobTable"]] = relationship(back_populates="job")


class JobTable(Base):
    __tablename__ = "job_tables"
    __table_args__ = (UniqueConstraint("job_id", "source_table_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("etl_jobs.id"))
    source_table_id: Mapped[int] = mapped_column(ForeignKey("source_tables.id"))
    load_order_step: Mapped[int | None] = mapped_column(nullable=True)
    target_table_name: Mapped[str | None] = mapped_column(String(120), nullable=True)

    job: Mapped["EtlJob"] = relationship(back_populates="job_tables")
    source_table: Mapped["SourceTable"] = relationship()


class StagingTable(Base):
    __tablename__ = "staging_tables"

    id: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("etl_jobs.id"))
    source_table_id: Mapped[int] = mapped_column(ForeignKey("source_tables.id"))
    staging_table_name: Mapped[str] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)


class ColumnMapping(Base):
    __tablename__ = "column_mappings"

    id: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("etl_jobs.id"))
    source_table_id: Mapped[int] = mapped_column(ForeignKey("source_tables.id"))
    source_column: Mapped[str] = mapped_column(String(120))
    staging_column: Mapped[str] = mapped_column(String(120))
    target_table: Mapped[str] = mapped_column(String(120))
    target_column: Mapped[str] = mapped_column(String(120))
    transform_type: Mapped[TransformType | None] = mapped_column(Enum(TransformType), nullable=True)
    transform_config: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class JobRun(Base):
    __tablename__ = "job_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("etl_jobs.id"))
    started_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(nullable=True)
    status: Mapped[RunStatus] = mapped_column(Enum(RunStatus), default=RunStatus.running)
    triggered_by: Mapped[str] = mapped_column(String(120), default="manual")

    table_results: Mapped[list["RunTableResult"]] = relationship(back_populates="run")


class RunTableResult(Base):
    __tablename__ = "run_table_results"

    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("job_runs.id"))
    table_name: Mapped[str] = mapped_column(String(120))
    load_order_step: Mapped[int | None] = mapped_column(nullable=True)
    records_extracted: Mapped[int] = mapped_column(default=0)
    records_staged: Mapped[int] = mapped_column(default=0)
    records_loaded: Mapped[int] = mapped_column(default=0)
    records_failed: Mapped[int] = mapped_column(default=0)
    error_message: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    fk_validation_status: Mapped[FkValidationStatus] = mapped_column(
        Enum(FkValidationStatus), default=FkValidationStatus.not_applicable
    )

    run: Mapped["JobRun"] = relationship(back_populates="table_results")


class FkValidationLog(Base):
    __tablename__ = "fk_validation_log"

    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("job_runs.id"))
    table_name: Mapped[str] = mapped_column(String(120))
    fk_column: Mapped[str] = mapped_column(String(120))
    invalid_row_count: Mapped[int] = mapped_column(default=0)
    sample_invalid_values: Mapped[list | None] = mapped_column(JSON, nullable=True)
