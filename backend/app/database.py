import json
from sqlalchemy import create_engine, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from app.config import DATABASE_URL

connect_args = {"check_same_thread": False} if str(DATABASE_URL).startswith("sqlite") else {}
engine = create_engine(
    DATABASE_URL, 
    connect_args=connect_args
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_and_migrate_db():
    """
    Initializes database tables and safely applies migrations
    without dropping or modifying existing user records.
    """
    import app.models  # ensure models are registered
    Base.metadata.create_all(bind=engine)

    with engine.connect() as conn:
        # Check and migrate safety_alerts columns
        cursor = conn.execute(text("PRAGMA table_info(safety_alerts)"))
        alert_cols = {row[1] for row in cursor.fetchall()}

        if "resolution_status" not in alert_cols:
            conn.execute(text("ALTER TABLE safety_alerts ADD COLUMN resolution_status VARCHAR(30) DEFAULT 'OPEN'"))
        if "resolved_at" not in alert_cols:
            conn.execute(text("ALTER TABLE safety_alerts ADD COLUMN resolved_at DATETIME"))
        if "resolved_by" not in alert_cols:
            conn.execute(text("ALTER TABLE safety_alerts ADD COLUMN resolved_by VARCHAR(100)"))
        if "location_coords" not in alert_cols:
            conn.execute(text("ALTER TABLE safety_alerts ADD COLUMN location_coords VARCHAR(100)"))
        if "metadata_json" not in alert_cols:
            conn.execute(text("ALTER TABLE safety_alerts ADD COLUMN metadata_json TEXT"))

        # Check and migrate restricted_zones columns
        cursor = conn.execute(text("PRAGMA table_info(restricted_zones)"))
        zone_cols = {row[1] for row in cursor.fetchall()}

        if "severity" not in zone_cols:
            conn.execute(text("ALTER TABLE restricted_zones ADD COLUMN severity VARCHAR(20) DEFAULT 'HIGH'"))
        if "cooldown_seconds" not in zone_cols:
            conn.execute(text("ALTER TABLE restricted_zones ADD COLUMN cooldown_seconds INTEGER DEFAULT 12"))

        # Pre-seed default danger zones if none exist
        cursor = conn.execute(text("SELECT count(*) FROM restricted_zones"))
        count = cursor.scalar()
        if count == 0:
            default_zones = [
                {
                    "name": "Crane Swing Zone A",
                    "zone_type": "crane",
                    "severity": "HIGH",
                    "coordinates": json.dumps([[0.60, 0.10], [0.95, 0.10], [0.95, 0.50], [0.60, 0.50]]),
                    "color": "#F97316",
                    "cooldown_seconds": 12,
                    "is_active": True
                },
                {
                    "name": "Excavation Pit North",
                    "zone_type": "excavation",
                    "severity": "CRITICAL",
                    "coordinates": json.dumps([[0.05, 0.55], [0.45, 0.55], [0.45, 0.95], [0.05, 0.95]]),
                    "color": "#DC2626",
                    "cooldown_seconds": 10,
                    "is_active": True
                },
                {
                    "name": "Heavy Machinery Loading Area",
                    "zone_type": "machinery",
                    "severity": "HIGH",
                    "coordinates": json.dumps([[0.50, 0.60], [0.95, 0.60], [0.95, 0.95], [0.50, 0.95]]),
                    "color": "#F59E0B",
                    "cooldown_seconds": 15,
                    "is_active": True
                }
            ]
            for z in default_zones:
                conn.execute(
                    text("""
                        INSERT INTO restricted_zones 
                        (name, zone_type, severity, coordinates, color, cooldown_seconds, is_active, created_at)
                        VALUES (:name, :zone_type, :severity, :coordinates, :color, :cooldown_seconds, :is_active, datetime('now'))
                    """),
                    z
                )
        conn.commit()
    print("Database schema migration and verification completed successfully.")
