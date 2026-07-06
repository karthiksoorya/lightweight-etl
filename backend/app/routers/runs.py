from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas
from ..db import get_db
from ..services.job_runner import run_job

router = APIRouter(tags=["runs"])


@router.post("/jobs/{job_id}/run", response_model=schemas.JobRunOut)
def trigger_run(job_id: int, db: Session = Depends(get_db)):
    """Synchronous by design: this is a manual, one-click run, not a queued job.

    FastAPI executes sync `def` endpoints in a worker thread automatically, so this
    doesn't block the event loop even though it runs to completion inline.
    """
    job = db.get(models.EtlJob, job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    return run_job(db, job)


@router.get("/jobs/{job_id}/runs", response_model=list[schemas.JobRunOut])
def list_runs(job_id: int, db: Session = Depends(get_db)):
    return (
        db.query(models.JobRun)
        .filter(models.JobRun.job_id == job_id)
        .order_by(models.JobRun.id.desc())
        .all()
    )


@router.get("/runs/{run_id}", response_model=schemas.JobRunOut)
def get_run(run_id: int, db: Session = Depends(get_db)):
    run = db.get(models.JobRun, run_id)
    if not run:
        raise HTTPException(404, "Run not found")
    return run
