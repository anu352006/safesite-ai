import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import (
    CORS_ORIGINS, 
    SNAPSHOTS_DIR, 
    PROCESSED_DIR, 
    UPLOADS_DIR,
    STORAGE_DIR
)
from app.database import engine, Base, SessionLocal
from app.models import RestrictedZone
from app.api import (
    routes_detection,
    routes_videos,
    routes_webcam,
    routes_stats,
    routes_alerts,
    routes_zones,
    routes_reports
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: create tables and seed default zones if empty
    print("Initializing Database tables...")
    Base.metadata.create_all(bind=engine)

    # Seed default restricted zones if not present
    db = SessionLocal()
    try:
        count = db.query(RestrictedZone).count()
        if count == 0:
            import json
            default_zones = [
                RestrictedZone(
                    name="Excavation Zone Alpha",
                    zone_type="danger",
                    coordinates=json.dumps([[0.50, 0.40], [0.92, 0.40], [0.92, 0.90], [0.50, 0.90]]),
                    color="#EF4444",
                    is_active=True
                ),
                RestrictedZone(
                    name="Crane Swing Perimeter",
                    zone_type="warning",
                    coordinates=json.dumps([[0.08, 0.55], [0.45, 0.55], [0.45, 0.92], [0.08, 0.92]]),
                    color="#F59E0B",
                    is_active=True
                )
            ]
            for z in default_zones:
                db.add(z)
            db.commit()
            print("Default restricted zones created.")
    except Exception as e:
        print(f"Error initializing zones: {e}")
    finally:
        db.close()

    yield
    # Shutdown
    print("Application shutting down...")
    mgr = routes_webcam.get_webcam_manager()
    if mgr:
        mgr.stop()

app = FastAPI(
    title="Construction Site AI Human Detection & Monitoring System",
    description="Real-time human detection, ByteTrack tracking, restricted-zone intrusion monitoring, and analytics API powered by YOLOv11.",
    version="1.0.0",
    lifespan=lifespan
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static storage directories
app.mount("/snapshots", StaticFiles(directory=str(SNAPSHOTS_DIR)), name="snapshots")
app.mount("/processed", StaticFiles(directory=str(PROCESSED_DIR)), name="processed")
app.mount("/uploads", StaticFiles(directory=str(UPLOADS_DIR)), name="uploads")

# Include API Routers
app.include_router(routes_detection.router)
app.include_router(routes_videos.router)
app.include_router(routes_webcam.router)
app.include_router(routes_stats.router)
app.include_router(routes_alerts.router)
app.include_router(routes_zones.router)
app.include_router(routes_reports.router)

@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "database": "sqlite",
        "detector": "loaded"
    }

from pathlib import Path
from fastapi import HTTPException
from fastapi.responses import FileResponse

# Check if frontend/dist exists to serve built SPA
FRONTEND_DIST = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST / "assets")), name="static-assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        # Don't intercept API or docs
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="API route not found")
        if full_path in ["docs", "openapi.json", "redoc"]:
            raise HTTPException(status_code=404, detail="Not found")
        file_path = FRONTEND_DIST / full_path
        if file_path.exists() and file_path.is_file():
            return FileResponse(file_path)
        return FileResponse(FRONTEND_DIST / "index.html")
else:
    @app.get("/")
    def root():
        return {
            "system": "AI-Based Construction Site Human Detection and Monitoring System",
            "model": "YOLOv11 Nano (yolo11n.pt)",
            "tracker": "ByteTrack",
            "status": "operational",
            "docs_url": "/docs"
        }
