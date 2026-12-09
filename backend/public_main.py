from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.multi_scenario_loader import load_all_scenarios


app = FastAPI(
    title="EvacX API",
    description="Academic optimization simulation API",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health():

    return {
        "status": "ok",
        "project": "EvacX",
        "backend": "FastAPI",
        "simulation_only": True,
    }


@app.get("/api/scenarios")
def scenarios():

    records = []

    for scenario_id, scenario in load_all_scenarios().items():

        timeline = scenario.create_timeline()

        records.append({
            "id": scenario_id,
            "hazard_type": scenario.hazard_type,
            "intensities": [
                frame.intensity
                for frame in timeline.frames()
            ],
        })

    return {
        "count": len(records),
        "scenarios": records,
    }
from backend.simulation import router as simulation_router

app.include_router(simulation_router)

from backend.analysis import router as analysis_router
app.include_router(analysis_router)




from pathlib import Path
from fastapi.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parents[1]

app.mount(
    "/",
    StaticFiles(
        directory=ROOT / "frontend" / "dist",
        html=True,
    ),
    name="frontend",
)
