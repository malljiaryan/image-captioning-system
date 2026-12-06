from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event, inspect, text
from sqlalchemy.engine import Engine

db = SQLAlchemy()

@event.listens_for(Engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    """Ensure SQLite uses WAL mode and busy timeout to avoid concurrency lockups."""
    try:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA busy_timeout=10000")
        cursor.close()
    except Exception:
        pass

def init_db(app):
    """Initialize SQLAlchemy with Flask app context, create tables, and migrate forensic columns."""
    db.init_app(app)
    with app.app_context():
        db.create_all()
        try:
            inspector = inspect(db.engine)
            if "caption_result" in inspector.get_table_names():
                existing_cols = {col["name"] for col in inspector.get_columns("caption_result")}
                migrations = {
                    "forensics_json": "TEXT",
                    "authenticity_score": "FLOAT",
                    "risk_level": "VARCHAR(30)",
                }
                for col_name, col_type in migrations.items():
                    if col_name not in existing_cols:
                        db.session.execute(
                            text(f"ALTER TABLE caption_result ADD COLUMN {col_name} {col_type}")
                        )
                db.session.commit()
        except Exception:
            db.session.rollback()

