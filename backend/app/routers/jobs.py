from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas
from ..db import get_db
from ..services.dependency_graph import CyclicDependencyError, compute_load_order

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post("", response_model=schemas.JobOut)
def create_job(req: schemas.JobCreate, db: Session = Depends(get_db)):
    job = models.EtlJob(
        name=req.name,
        source_connection_id=req.source_connection_id,
        target_connection_id=req.target_connection_id,
    )
    db.add(job)
    db.flush()

    for source_table_id in req.source_table_ids:
        db.add(models.JobTable(job_id=job.id, source_table_id=source_table_id))

    db.commit()
    db.refresh(job)
    return job


@router.get("", response_model=list[schemas.JobOut])
def list_jobs(db: Session = Depends(get_db)):
    return db.query(models.EtlJob).order_by(models.EtlJob.id).all()


@router.get("/{job_id}", response_model=schemas.JobOut)
def get_job(job_id: int, db: Session = Depends(get_db)):
    job = db.get(models.EtlJob, job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    return job


@router.get("/{job_id}/tables")
def list_job_tables(job_id: int, db: Session = Depends(get_db)):
    job_tables = db.query(models.JobTable).filter(models.JobTable.job_id == job_id).all()
    return [
        {
            "job_table_id": jt.id,
            "source_table_id": jt.source_table_id,
            "table_name": jt.source_table.table_name,
            "schema_name": jt.source_table.schema_name,
            "primary_key_column": jt.source_table.primary_key_column,
            "load_order_step": jt.load_order_step,
            "target_table_name": jt.target_table_name,
        }
        for jt in job_tables
    ]


@router.post("/{job_id}/compute-load-order", response_model=list[schemas.LoadOrderOut])
def compute_order(job_id: int, db: Session = Depends(get_db)):
    job_tables = db.query(models.JobTable).filter(models.JobTable.job_id == job_id).all()
    if not job_tables:
        raise HTTPException(400, "Job has no tables")

    relationships = db.query(models.TableRelationship).filter(models.TableRelationship.job_id == job_id).all()

    id_to_name = {jt.source_table_id: jt.source_table.table_name for jt in job_tables}
    name_to_jt = {jt.source_table.table_name: jt for jt in job_tables}

    edges = [
        {
            "child_table": id_to_name[rel.child_table_id],
            "parent_table": id_to_name[rel.parent_table_id],
        }
        for rel in relationships
        if rel.child_table_id in id_to_name and rel.parent_table_id in id_to_name
    ]

    try:
        order = compute_load_order(list(id_to_name.values()), edges)
    except CyclicDependencyError as exc:
        raise HTTPException(400, str(exc)) from exc

    for table_name, step in order.items():
        name_to_jt[table_name].load_order_step = step

    db.commit()

    return [
        schemas.LoadOrderOut(table_name=name, source_table_id=name_to_jt[name].source_table_id, load_order_step=step)
        for name, step in sorted(order.items(), key=lambda kv: kv[1])
    ]


@router.post("/{job_id}/column-mappings", response_model=list[schemas.ColumnMappingOut])
def set_column_mappings(job_id: int, mappings: list[schemas.ColumnMappingIn], db: Session = Depends(get_db)):
    job = db.get(models.EtlJob, job_id)
    if not job:
        raise HTTPException(404, "Job not found")

    # replace mappings for the tables included in this request
    table_ids = {m.source_table_id for m in mappings}
    db.query(models.ColumnMapping).filter(
        models.ColumnMapping.job_id == job_id, models.ColumnMapping.source_table_id.in_(table_ids)
    ).delete(synchronize_session=False)

    created = []
    for m in mappings:
        row = models.ColumnMapping(
            job_id=job_id,
            source_table_id=m.source_table_id,
            source_column=m.source_column,
            staging_column=m.staging_column,
            target_table=m.target_table,
            target_column=m.target_column,
            transform_type=models.TransformType(m.transform_type) if m.transform_type else None,
            transform_config=m.transform_config,
        )
        db.add(row)
        created.append(row)

    db.commit()
    for r in created:
        db.refresh(r)
    return created


@router.get("/{job_id}/column-mappings", response_model=list[schemas.ColumnMappingOut])
def get_column_mappings(job_id: int, db: Session = Depends(get_db)):
    return db.query(models.ColumnMapping).filter(models.ColumnMapping.job_id == job_id).all()
