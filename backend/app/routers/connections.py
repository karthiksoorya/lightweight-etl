from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas
from ..db import get_db
from ..services.connections import ConnectionInput, test_connection
from ..services.crypto import encrypt_password

router = APIRouter(prefix="/connections", tags=["connections"])


@router.post("/test")
def test(req: schemas.ConnectionTestRequest):
    ok, message = test_connection(
        ConnectionInput(
            db_type=req.db_type,
            host=req.host,
            port=req.port,
            database_name=req.database_name,
            username=req.username,
            password=req.password,
        )
    )
    return {"ok": ok, "message": message}


@router.post("", response_model=schemas.ConnectionOut)
def create(req: schemas.ConnectionCreate, db: Session = Depends(get_db)):
    if req.role not in ("source", "target"):
        raise HTTPException(400, "role must be 'source' or 'target'")
    conn = models.Connection(
        name=req.name,
        db_type=req.db_type,
        host=req.host,
        port=req.port,
        database_name=req.database_name,
        username=req.username,
        encrypted_password=encrypt_password(req.password),
        role=models.ConnectionRole(req.role),
    )
    db.add(conn)
    db.commit()
    db.refresh(conn)
    return conn


@router.get("", response_model=list[schemas.ConnectionOut])
def list_connections(db: Session = Depends(get_db)):
    return db.query(models.Connection).order_by(models.Connection.id).all()


@router.get("/{connection_id}", response_model=schemas.ConnectionOut)
def get_connection(connection_id: int, db: Session = Depends(get_db)):
    conn = db.get(models.Connection, connection_id)
    if not conn:
        raise HTTPException(404, "Connection not found")
    return conn
