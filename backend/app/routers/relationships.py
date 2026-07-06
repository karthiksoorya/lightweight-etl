from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas
from ..db import get_db
from ..services import introspection
from ..services.connections import engine_for_stored_connection

router = APIRouter(prefix="/jobs/{job_id}/relationships", tags=["relationships"])


@router.post("/auto-detect", response_model=list[schemas.RelationshipOut])
def auto_detect(job_id: int, db: Session = Depends(get_db)):
    job = db.get(models.EtlJob, job_id)
    if not job:
        raise HTTPException(404, "Job not found")

    job_tables = db.query(models.JobTable).filter(models.JobTable.job_id == job_id).all()
    if not job_tables:
        raise HTTPException(400, "Add tables to the job before detecting relationships")

    source_conn = db.get(models.Connection, job.source_connection_id)
    engine = engine_for_stored_connection(source_conn)

    table_by_name = {jt.source_table.table_name: jt.source_table for jt in job_tables}
    schema_name = next(iter(table_by_name.values())).schema_name or None

    edges = introspection.detect_relationships(engine, list(table_by_name.keys()), schema=schema_name)

    created = []
    for edge in edges:
        parent = table_by_name[edge["parent_table"]]
        child = table_by_name[edge["child_table"]]
        exists = (
            db.query(models.TableRelationship)
            .filter(
                models.TableRelationship.job_id == job_id,
                models.TableRelationship.parent_table_id == parent.id,
                models.TableRelationship.child_table_id == child.id,
                models.TableRelationship.child_column == edge["child_column"],
            )
            .first()
        )
        if exists:
            continue
        rel = models.TableRelationship(
            job_id=job_id,
            parent_table_id=parent.id,
            child_table_id=child.id,
            parent_column=edge["parent_column"],
            child_column=edge["child_column"],
            detection_type=models.DetectionType.auto,
        )
        db.add(rel)
        created.append(rel)

    db.commit()
    for r in created:
        db.refresh(r)

    return db.query(models.TableRelationship).filter(models.TableRelationship.job_id == job_id).all()


@router.post("", response_model=schemas.RelationshipOut)
def add_manual(job_id: int, req: schemas.RelationshipIn, db: Session = Depends(get_db)):
    rel = models.TableRelationship(
        job_id=job_id,
        parent_table_id=req.parent_table_id,
        child_table_id=req.child_table_id,
        parent_column=req.parent_column,
        child_column=req.child_column,
        detection_type=models.DetectionType.manual,
    )
    db.add(rel)
    db.commit()
    db.refresh(rel)
    return rel


@router.get("", response_model=list[schemas.RelationshipOut])
def list_relationships(job_id: int, db: Session = Depends(get_db)):
    return db.query(models.TableRelationship).filter(models.TableRelationship.job_id == job_id).all()


@router.delete("/{relationship_id}")
def delete_relationship(job_id: int, relationship_id: int, db: Session = Depends(get_db)):
    rel = db.get(models.TableRelationship, relationship_id)
    if not rel or rel.job_id != job_id:
        raise HTTPException(404, "Relationship not found")
    db.delete(rel)
    db.commit()
    return {"ok": True}
