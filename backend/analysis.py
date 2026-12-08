import csv
import json
from pathlib import Path

from fastapi import APIRouter

router = APIRouter(
    prefix="/api",
    tags=["Analysis"],
)

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"


def read_json(path):
    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )


@router.get("/analysis")
def analysis():

    scale = read_json(
        DOCS / "m4_3_results"
        / "unified_scale_benchmark.json"
    )

    integer = read_json(
        DOCS / "m4_3_results"
        / "integer_programming_validation.json"
    )

    geographic = read_json(
        DOCS / "m4_1_r7_results"
        / "geographic_optimization_benchmark.json"
    )

    policy_path = (
        DOCS / "m4_1_results"
        / "final_simulation_overall.csv"
    )

    with policy_path.open(
        encoding="utf-8-sig",
        newline="",
    ) as file:

        policies = list(csv.DictReader(file))

    return {
        "scale": scale,
        "integer": integer,
        "geographic": geographic,
        "policies": policies,
        "simulation_only": True,
        "archived_results": True,
    }
