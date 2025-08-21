from typing import Dict, Any
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, RootModel, field_validator

from line_battle_v3 import one_turn_battle, CityDefense

app = FastAPI(title="Line Battle API", version="1.0")

# Allow Vite dev server in browser (adjust/lock down for prod)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------- Models (Pydantic v2) ----------
# Armies are just dicts of unit_name -> count, validated as non-negative ints.
class ArmyModel(RootModel[Dict[str, int]]):
    @field_validator("root")
    @classmethod
    def non_negative_ints(cls, v: Dict[str, int]):
        if not isinstance(v, dict):
            raise ValueError("Army must be an object mapping unit name -> integer count.")
        for k, val in v.items():
            if not isinstance(val, int) or val < 0:
                raise ValueError(f"Unit '{k}' must be a non-negative integer.")
        return v

    def to_dict(self) -> Dict[str, int]:
        return dict(self.root)

class CityModel(BaseModel):
    wall_level: int = 0
    building_hp: float = 100.0

    @field_validator("wall_level")
    @classmethod
    def wall_range(cls, v: int):
        if v < 0:
            raise ValueError("wall_level must be >= 0")
        return v

    @field_validator("building_hp")
    @classmethod
    def hp_positive(cls, v: float):
        if v < 0:
            raise ValueError("building_hp must be >= 0")
        return v

class SimRequest(BaseModel):
    attacker: ArmyModel
    defender: ArmyModel
    city: CityModel

class SimResponse(BaseModel):
    log: list[str]
    phases: Dict[str, Any]
    attacker_survivors: Dict[str, int]
    defender_survivors: Dict[str, int]
    defender_city: Dict[str, Any]

# ---------- Endpoints ----------
@app.get("/health")
def health():
    return {"ok": True}

@app.post("/simulate", response_model=SimResponse)
def simulate(req: SimRequest):
    try:
        result = one_turn_battle(
            attacker=req.attacker.to_dict(),
            defender=req.defender.to_dict(),
            defender_city=CityDefense(
                wall_level=req.city.wall_level,
                building_hp=req.city.building_hp,
            ),
        )
        return result
    except Exception as e:
        # return readable error during dev
        raise HTTPException(status_code=400, detail=str(e))
