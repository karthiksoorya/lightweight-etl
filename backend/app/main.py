from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routers import connections, jobs, relationships, runs, tables

app = FastAPI(title="Lightweight ETL", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(connections.router)
app.include_router(tables.router)
app.include_router(jobs.router)
app.include_router(relationships.router)
app.include_router(runs.router)


@app.get("/health")
def health():
    return {"status": "ok"}
