# Lightweight DB-to-DB ETL

A small, manual-run tool for moving related tables between databases — with the
load order made visible, and foreign-key integrity checked, not assumed.

Extract from a source (Oracle, PostgreSQL, or MySQL) → stage the raw rows →
apply simple transforms (rename, cast, null-handling, default, filter) → map
to a target schema → load parent tables before the children that reference
them → validate that every foreign key in the target still resolves.

Includes a minimal visual canvas: selected tables render as cards with their
primary/foreign keys, connected by arrows showing parent → child load order.

## Stack

- **Backend**: Python + FastAPI, SQLAlchemy, pandas as the extract/stage/load vehicle
- **Frontend**: React + TypeScript + Vite, React Flow for the canvas
- **Metadata & staging store**: PostgreSQL
- **Source/target support**: PostgreSQL, Oracle (via `python-oracledb`, thin mode — no Oracle Instant Client required), MySQL

## Setup

### 1. Metadata database

Create a Postgres role and database for the app's own metadata (connections,
jobs, mappings, run history) and staging tables:

```sql
CREATE ROLE etl_app LOGIN PASSWORD 'choose-a-password';
CREATE DATABASE etl_metadata OWNER etl_app;
```

### 2. Backend

```bash
cd backend
python -m venv .venv
./.venv/Scripts/pip install -r requirements.txt   # .venv/bin/pip on macOS/Linux

cp .env.example .env
# edit .env: METADATA_DB_URL, and generate CONNECTION_SECRET_KEY with:
#   python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

python init_db.py          # creates the metadata schema
./.venv/Scripts/uvicorn app.main:app --reload --port 8000
```

API docs are served at `http://localhost:8000/docs`.

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

### 4. Try it with sample data

`backend/seed/oracle_customer_orders_seed.sql` creates a small
Customer → Orders → Order_Items schema with sample rows (including a null
status and a negative quantity, to exercise the transform rules). Run it
against your Oracle source, then in the app:

1. **Connections** — add your Oracle source and Postgres target.
2. **Select Tables & Job** — pick `CUSTOMER`, `ORDERS`, `ORDER_ITEMS`, create a job.
3. **Relationships** — auto-detect the foreign keys.
4. **Canvas** — see the load order (Customer → Orders → Order_Items).
5. **Transform & Mapping** — e.g. default `status` to `'unknown'`, filter `quantity > 0`.
6. **Run & Results** — run the job and see extracted/staged/loaded/failed counts
   and FK validation per table. Target tables are created automatically on first load.

## Scope

This is an MVP: one source + one target connection, a handful of related
tables, manual execution only. No scheduling, APIs, file uploads, or
multi-tenant features yet — see the roadmap for what's deliberately deferred.

## License

MIT — see [LICENSE](LICENSE).
