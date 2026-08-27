from sqlmodel import SQLModel, create_engine, Session
from sqlalchemy import text
from .config import DATABASE_URL
engine=create_engine(DATABASE_URL, connect_args={'check_same_thread': False} if DATABASE_URL.startswith('sqlite') else {})

def init_db():
    SQLModel.metadata.create_all(engine)
    _migrate_sqlite()

def _migrate_sqlite():
    if not DATABASE_URL.startswith("sqlite"):
        return
    with engine.begin() as conn:
        cols = [row[1] for row in conn.exec_driver_sql("PRAGMA table_info(ticket)").fetchall()]
        if "parking_slot" not in cols:
            conn.exec_driver_sql("ALTER TABLE ticket ADD COLUMN parking_slot TEXT")
        conn.execute(text("CREATE INDEX IF NOT EXISTS idx_tickets_parking_slot ON ticket(parking_slot)"))
        conn.execute(text("UPDATE rate SET first_hour = 10000, next_hour = 5000 WHERE vehicle_type IN ('MOBIL','MOTOR')"))

def get_session():
    with Session(engine) as session:
        yield session
