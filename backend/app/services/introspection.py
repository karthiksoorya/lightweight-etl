from dataclasses import dataclass, field

from sqlalchemy import inspect
from sqlalchemy.engine import Engine


@dataclass
class ColumnInfo:
    name: str
    type: str
    nullable: bool


@dataclass
class TableInfo:
    schema: str
    name: str
    columns: list[ColumnInfo]
    primary_key: list[str]
    foreign_keys: list[dict] = field(default_factory=list)


def list_tables(engine: Engine, schema: str | None = None) -> list[str]:
    inspector = inspect(engine)
    return inspector.get_table_names(schema=schema)


def describe_table(engine: Engine, table_name: str, schema: str | None = None) -> TableInfo:
    inspector = inspect(engine)
    columns = [
        ColumnInfo(name=c["name"], type=str(c["type"]), nullable=c["nullable"])
        for c in inspector.get_columns(table_name, schema=schema)
    ]
    pk = inspector.get_pk_constraint(table_name, schema=schema).get("constrained_columns", [])
    fks = []
    for fk in inspector.get_foreign_keys(table_name, schema=schema):
        fks.append(
            {
                "constrained_columns": fk["constrained_columns"],
                "referred_table": fk["referred_table"],
                "referred_schema": fk.get("referred_schema"),
                "referred_columns": fk["referred_columns"],
            }
        )
    return TableInfo(schema=schema or "", name=table_name, columns=columns, primary_key=pk, foreign_keys=fks)


def detect_relationships(engine: Engine, table_names: list[str], schema: str | None = None) -> list[dict]:
    """Auto-detect FK relationships among a set of selected tables.

    Returns edges shaped like {child_table, child_column, parent_table, parent_column}.
    Only relationships where both ends are in `table_names` are returned.
    """
    relationships = []
    table_set = set(table_names)
    for table_name in table_names:
        info = describe_table(engine, table_name, schema=schema)
        for fk in info.foreign_keys:
            if fk["referred_table"] in table_set:
                for child_col, parent_col in zip(fk["constrained_columns"], fk["referred_columns"]):
                    relationships.append(
                        {
                            "child_table": table_name,
                            "child_column": child_col,
                            "parent_table": fk["referred_table"],
                            "parent_column": parent_col,
                        }
                    )
    return relationships
