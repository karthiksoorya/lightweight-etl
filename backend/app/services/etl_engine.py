"""Core extract -> stage -> transform -> map -> load -> validate engine.

Deliberately simple: pandas DataFrames are the vehicle between engines so the
source, staging, and target can be different database vendors without any
vendor-specific data-movement code.
"""

from dataclasses import dataclass, field

import pandas as pd
from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine

from .. import models


@dataclass
class TableRunResult:
    table_name: str
    load_order_step: int | None
    records_extracted: int = 0
    records_staged: int = 0
    records_loaded: int = 0
    records_failed: int = 0
    error_message: str | None = None
    fk_validation_status: str = "not_applicable"


@dataclass
class FkValidationResult:
    table_name: str
    fk_column: str
    invalid_row_count: int = 0
    sample_invalid_values: list = field(default_factory=list)


# ---- extract -------------------------------------------------------------

def extract_to_dataframe(
    source_engine: Engine, schema: str | None, table_name: str, filter_sql: str | None = None
) -> pd.DataFrame:
    qualified = f'{schema}."{table_name}"' if schema else f'"{table_name}"'
    sql = f"SELECT * FROM {qualified}"
    if filter_sql:
        sql += f" WHERE {filter_sql}"
    return pd.read_sql(text(sql), source_engine)


# ---- stage ----------------------------------------------------------------

def stage_dataframe(
    df: pd.DataFrame, staging_engine: Engine, staging_schema: str, staging_table_name: str
) -> int:
    with staging_engine.begin() as conn:
        conn.execute(text(f'CREATE SCHEMA IF NOT EXISTS "{staging_schema}"'))
    df.to_sql(
        staging_table_name,
        staging_engine,
        schema=staging_schema,
        if_exists="replace",
        index=False,
    )
    return len(df)


# ---- transform --------------------------------------------------------------

def apply_transforms(df: pd.DataFrame, mappings: list[models.ColumnMapping]) -> tuple[pd.DataFrame, int]:
    """Apply rename / cast / null-handling / default / filter rules.

    Returns (transformed_df, rows_dropped). Column-level rules run in the order
    they're configured; `filter` rules are applied last, against the whole row.
    """
    out = df.copy()
    rename_map: dict[str, str] = {}
    rows_dropped = 0
    filter_expressions: list[str] = []

    for mapping in mappings:
        col = mapping.staging_column
        if col not in out.columns:
            continue
        cfg = mapping.transform_config or {}

        if mapping.transform_type == models.TransformType.cast:
            cast_to = cfg.get("cast_to")
            if cast_to in ("int", "integer", "float", "numeric"):
                out[col] = pd.to_numeric(out[col], errors="coerce")
                if cast_to in ("int", "integer"):
                    out[col] = out[col].astype("Int64")
            elif cast_to in ("datetime", "date"):
                out[col] = pd.to_datetime(out[col], errors="coerce")
            elif cast_to == "str":
                out[col] = out[col].astype("string")

        elif mapping.transform_type == models.TransformType.null_handling:
            policy = cfg.get("policy", "default")
            if policy == "drop":
                before = len(out)
                out = out[out[col].notna()]
                rows_dropped += before - len(out)
            elif policy == "default":
                out[col] = out[col].fillna(cfg.get("value"))

        elif mapping.transform_type == models.TransformType.default:
            out[col] = out[col].fillna(cfg.get("value"))

        elif mapping.transform_type == models.TransformType.filter:
            expr = cfg.get("expression")
            if expr:
                filter_expressions.append(expr)

        if mapping.target_column and mapping.target_column != col:
            rename_map[col] = mapping.target_column

    for expr in filter_expressions:
        before = len(out)
        try:
            out = out.query(expr)
        except Exception:
            pass  # a bad filter expression is a config error, not a row failure
        rows_dropped += before - len(out)

    out = out.rename(columns=rename_map)
    return out, rows_dropped


# ---- load -------------------------------------------------------------------

def load_dataframe(
    df: pd.DataFrame, target_engine: Engine, target_schema: str | None, target_table_name: str
) -> tuple[int, int, str | None]:
    """Load into the target, appending to an existing table if present.

    Returns (loaded, failed, error_message).
    """
    try:
        inspector = inspect(target_engine)
        exists = inspector.has_table(target_table_name, schema=target_schema)
        df.to_sql(
            target_table_name,
            target_engine,
            schema=target_schema,
            if_exists="append" if exists else "fail",
            index=False,
        )
        return len(df), 0, None
    except Exception as exc:  # noqa: BLE001 - surfaced verbatim in the run report
        return 0, len(df), str(exc)


# ---- validate ----------------------------------------------------------------

def validate_foreign_key(
    target_engine: Engine,
    schema: str | None,
    child_table: str,
    child_column: str,
    parent_table: str,
    parent_column: str,
) -> FkValidationResult:
    child_q = f'{schema}."{child_table}"' if schema else f'"{child_table}"'
    parent_q = f'{schema}."{parent_table}"' if schema else f'"{parent_table}"'
    sql = f"""
        SELECT c."{child_column}" AS bad_value
        FROM {child_q} c
        LEFT JOIN {parent_q} p ON c."{child_column}" = p."{parent_column}"
        WHERE c."{child_column}" IS NOT NULL AND p."{parent_column}" IS NULL
        LIMIT 5
    """
    with target_engine.connect() as conn:
        rows = conn.execute(text(sql)).fetchall()
        count_sql = f"""
            SELECT COUNT(*) FROM {child_q} c
            LEFT JOIN {parent_q} p ON c."{child_column}" = p."{parent_column}"
            WHERE c."{child_column}" IS NOT NULL AND p."{parent_column}" IS NULL
        """
        invalid_count = conn.execute(text(count_sql)).scalar_one()

    return FkValidationResult(
        table_name=child_table,
        fk_column=child_column,
        invalid_row_count=invalid_count,
        sample_invalid_values=[r[0] for r in rows],
    )
