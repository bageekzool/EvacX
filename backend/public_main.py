from pathlib import Path
from fastapi.staticfiles import StaticFiles
from backend.main import app

ROOT = Path(__file__).resolve().parents[1]

app.mount(
    "/",
    StaticFiles(
        directory=ROOT / "frontend" / "dist",
        html=True,
    ),
    name="frontend",
)
