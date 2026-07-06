from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas
from ..db import get_db
from ..services.connections import engine_for_stored_connection
from ..services import introspection

router = APIRouter(tags=["tables"])


@router.get("/connections/{connection_id}/schema-tables")
def list_schema_tables(connection_id: int, schema: str | None = None, db: Session = Depends(get_db)):
    conn = db.get(models.Connection, connection_id)
    if not conn:
        raise HTTPException(404, "Connection not found")
    engine = engine_for_stored_connection(conn)
    return {"tables": introspection.list_tables(engine, schema=schema)}


@router.post("/source-tables/select", response_model=list[schemas.SourceTableOut])
def select_tables(req: schemas.TableSelectionRequest, db: Session = Depends(get_db)):
    conn = db.get(models.Connection, req.connection_id)
    if not conn:
        raise HTTPException(404, "Connection not found")
    engine = engine_for_stored_connection(conn)

    results = []
    for table_name in req.table_names:
        info = introspection.describe_table(engine, table_name, schema=req.schema_name)
        pk = info.primary_key[0] if info.primary_key else None

        existing = (
            db.query(models.SourceTable)
            .filter(
                models.SourceTable.connection_id == req.connection_id,
                models.SourceTable.schema_name == (req.schema_name or ""),
                models.SourceTable.table_name == table_name,
            )
            .first()
        )
        if existing:
            existing.primary_key_column = pk
            existing.is_selected = True
            results.append(existing)
        else:
            row = models.SourceTable(
                connection_id=req.connection_id,
                schema_name=req.schema_name or "",
                table_name=table_name,
                primary_key_column=pk,
                is_selected=True,
            )
            db.add(row)
            results.append(row)

    db.commit()
    for r in results:
        db.refresh(r)
    return results


@router.get("/connections/{connection_id}/source-tables", response_model=list[schemas.SourceTableOut])
def list_source_tables(connection_id: int, db: Session = Depends(get_db)):
    return (
        db.query(models.SourceTable)
        .filter(models.SourceTable.connection_id == connection_id, models.SourceTable.is_selected == True)  # noqa: E712
        .all()
    )


@router.get("/source-tables/{source_table_id}/columns")
def get_table_columns(source_table_id: int, db: Session = Depends(get_db)):
    st = db.get(models.SourceTable, source_table_id)
    if not st:
        raise HTTPException(404, "Source table not found")
    engine = engine_for_stored_connection(st.connection)
    info = introspection.describe_table(engine, st.table_name, schema=st.schema_name or None)
    return {
        "table_name": info.name,
        "primary_key": info.primary_key,
        "columns": [{"name": c.name, "type": c.type, "nullable": c.nullable} for c in info.columns],
        "foreign_keys": info.foreign_keys,
    }
