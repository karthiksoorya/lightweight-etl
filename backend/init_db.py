"""Creates the metadata schema tables in the configured metadata database.

Run once after pointing METADATA_DB_URL at a live Postgres instance:
    python init_db.py
"""

from app.db import metadata_engine
from app.models import Base

if __name__ == "__main__":
    Base.metadata.create_all(metadata_engine)
    print("Metadata schema created.")
