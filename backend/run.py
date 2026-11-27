import uvicorn
import os
import sys
from pathlib import Path

# Add backend directory to sys.path
backend_dir = Path(__file__).resolve().parent
sys.path.insert(0, str(backend_dir))

if __name__ == "__main__":
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", 8000))
    reload = os.environ.get("DEBUG", "false").lower() == "true"
    uvicorn.run(
        "app.main:app",
        host=host,
        port=port,
        reload=reload
    )
