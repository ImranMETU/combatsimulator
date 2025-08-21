
from dataclasses import dataclass
from typing import Dict, Callable, Tuple, List

@dataclass(frozen=True)
class UnitStats:
    name: str
    role: str
    line: str
    attack: float
    def_inf: float
    def_cav: float
    cost: int = 0
    era: str = ""

@dataclass
class CityDefense:
    wall_level: int = 0
    building_hp: float = 100.0

UNIT_CATALOG: Dict[str, UnitStats] = {
    "Heavy Infantry": UnitStats("Heavy Infantry", role="inf", line="front", attack=8,  def_inf=12, def_cav=10, era="Classical"),
    "Cavalry":        UnitStats("Cavalry",        role="cav", line="front", attack=12, def_inf=8,  def_cav=7,  era="Classical"),
    "Light Infantry": UnitStats("Light Infantry", role="inf", line="mid",   attack=6,  def_inf=5,  def_cav=4,  era="Classical"),
    "Archers":        UnitStats("Archers",        role="ranged", line="mid", attack=6, def_inf=3,  def_cav=2,  era="Classical"),
    "Catapult":       UnitStats("Catapult",       role="siege", line="back", attack=15, def_inf=1, def_cav=1,  era="Classical"),
}

Army = Dict[str, int]

def wall_bonus_pct(wall_level: int) -> float:
    return min(0.04 * (wall_level ** 1.1), 0.81)

def exists(army: Army, pred: Callable[[UnitStats], bool]) -> bool:
    return any(count > 0 and pred(UNIT_CATALOG[name]) for name, count in army.items())

def sum_attack(army: Army, pred: Callable[[UnitStats], bool]) -> float:
    return sum(UNIT_CATALOG[name].attack * count for name, count in army.items() if pred(UNIT_CATALOG[name]))

def sum_defense(army: Army, vs_cav_share: float, pred: Callable[[UnitStats], bool]) -> float:
    total = 0.0
    for name, count in army.items():
        if count <= 0: 
            continue
        st = UNIT_CATALOG[name]
        if pred(st):
            total += count * (st.def_inf * (1.0 - vs_cav_share) + st.def_cav * vs_cav_share)
    return total

def travian_soft_losses(att_power: float, def_power: float, exponent: float = 1.5):
    if att_power <= 0 and def_power <= 0:
        return 0.0, 0.0
    if att_power <= 0:
        return 1.0, 0.0
    if def_power <= 0:
        return 0.0, 1.0
    ratio = (att_power / def_power) ** exponent
    defender_loss = ratio / (1.0 + ratio)
    attacker_loss = 1.0 - defender_loss
    return attacker_loss, defender_loss

def apply_losses(army: Army, loss_frac: float, pred: Callable[[UnitStats], bool]) -> Dict[str, int]:
    losses: Dict[str, int] = {}
    for name, count in list(army.items()):
        if count <= 0:
            continue
        if pred(UNIT_CATALOG[name]):
            dead = min(count, int(round(count * loss_frac)))
            if dead > 0:
                army[name] -= dead
                losses[name] = losses.get(name, 0) + dead
    return losses

def proportional_kills(att_power: float, def_power: float, target: Army, pred: Callable[[UnitStats], bool]) -> Dict[str, int]:
    _, loss_frac = travian_soft_losses(att_power, def_power)
    return apply_losses(target, loss_frac, pred)

def comp_share_cavalry(army: Army, pred: Callable[[UnitStats], bool]) -> float:
    cav = 0
    total = 0
    for name, count in army.items():
        if count <= 0: continue
        st = UNIT_CATALOG[name]
        if pred(st):
            total += count
            if st.role == "cav":
                cav += count
    return (cav / total) if total > 0 else 0.0

def summarize(army: Army) -> Dict[str, int]:
    return {n: c for n, c in army.items() if c > 0}

def phase_archer_volley(att: Army, deff: Army, deff_city: CityDefense, log: List[str]):
    report = {"attacker_kills": {}, "defender_kills": {}}

    att_ranged = sum_attack(att, lambda s: s.role == "ranged")
    if att_ranged > 0:
        front_exists = exists(deff, lambda s: s.line == "front")
        target_pred = (lambda s: s.line == "front") if front_exists else (lambda s: s.line == "mid")
        eff = 0.5 if front_exists else 1.0
        def_pool = sum_defense(deff, vs_cav_share=0.0, pred=target_pred)
        if front_exists:
            def_pool *= (1.0 + wall_bonus_pct(deff_city.wall_level))
        kills = proportional_kills(att_ranged * eff, def_pool, deff, target_pred)
        report["attacker_kills"] = kills
        if kills:
            log.append(f"Phase 1 – Archer Volley: Attacker kills {sum(kills.values())} on defender {'front' if front_exists else 'mid'}.")

    deff_ranged = sum_attack(deff, lambda s: s.role == "ranged")
    if deff_ranged > 0:
        front_exists = exists(att, lambda s: s.line == "front")
        target_pred = (lambda s: s.line == "front") if front_exists else (lambda s: s.line == "mid")
        eff = 0.5 if front_exists else 1.0
        def_pool = sum_defense(att, vs_cav_share=0.0, pred=target_pred)
        kills = proportional_kills(deff_ranged * eff, def_pool, att, target_pred)
        report["defender_kills"] = kills
        if kills:
            log.append(f"Phase 1 – Archer Volley: Defender kills {sum(kills.values())} on attacker {'front' if front_exists else 'mid'}.")
    return report

def phase_cavalry_charge(att: Army, deff: Army, deff_city: CityDefense, log: List[str]):
    report = {"attacker_kills": {}, "defender_kills": {}}

    cav_power = sum_attack(att, lambda s: s.role == "cav")
    if cav_power > 0:
        front_exists = exists(deff, lambda s: s.line == "front")
        mid_exists = exists(deff, lambda s: s.line == "mid")
        split_front = 0.7 if front_exists else (0.0 if mid_exists else 1.0)
        split_mid   = 0.3 if mid_exists  else (0.0 if front_exists else 1.0)
        kills_front = {}
        kills_mid = {}
        if split_front > 0:
            def_front = sum_defense(deff, vs_cav_share=1.0, pred=lambda s: s.line == "front")
            def_front *= (1.0 + wall_bonus_pct(deff_city.wall_level))
            kills_front = proportional_kills(cav_power * split_front, def_front, deff, lambda s: s.line == "front")
        if split_mid > 0:
            def_mid = sum_defense(deff, vs_cav_share=1.0, pred=lambda s: s.line == "mid")
            kills_mid = proportional_kills(cav_power * split_mid, def_mid, deff, lambda s: s.line == "mid")
        total = sum(kills_front.values()) + sum(kills_mid.values())
        if total:
            log.append(f"Phase 2 – Cavalry Charge: Attacker kills {total} (front {sum(kills_front.values())}, mid {sum(kills_mid.values())}).")
        report["attacker_kills"] = {**kills_front, **kills_mid}

    cav_power_d = sum_attack(deff, lambda s: s.role == "cav")
    if cav_power_d > 0:
        front_exists = exists(att, lambda s: s.line == "front")
        mid_exists = exists(att, lambda s: s.line == "mid")
        split_front = 0.7 if front_exists else (0.0 if mid_exists else 1.0)
        split_mid   = 0.3 if mid_exists  else (0.0 if front_exists else 1.0)
        kills_front = {}
        kills_mid = {}
        if split_front > 0:
            def_front = sum_defense(att, vs_cav_share=1.0, pred=lambda s: s.line == "front")
            kills_front = proportional_kills(cav_power_d * split_front, def_front, att, lambda s: s.line == "front")
        if split_mid > 0:
            def_mid = sum_defense(att, vs_cav_share=1.0, pred=lambda s: s.line == "mid")
            kills_mid = proportional_kills(cav_power_d * split_mid, def_mid, att, lambda s: s.line == "mid")
        total = sum(kills_front.values()) + sum(kills_mid.values())
        if total:
            log.append(f"Phase 2 – Cavalry Charge: Defender kills {total} (front {sum(kills_front.values())}, mid {sum(kills_mid.values())}).")
        report["defender_kills"] = {**kills_front, **kills_mid}
    return report

def phase_infantry_clash(att: Army, deff: Army, deff_city: CityDefense, log: List[str]):
    report = {"attacker_kills": {}, "defender_kills": {}}
    att_cav_share = comp_share_cavalry(att, lambda s: s.line in ("front","mid") and s.role in ("inf","cav","ranged"))
    deff_cav_share = comp_share_cavalry(deff, lambda s: s.line in ("front","mid") and s.role in ("inf","cav","ranged"))
    att_front_attack = sum_attack(att, lambda s: s.line == "front" and s.role in ("inf","cav")) \
                     + sum_attack(att, lambda s: s.line == "mid" and s.role in ("inf","ranged"))
    deff_front_def = sum_defense(deff, vs_cav_share=att_cav_share, pred=lambda s: s.line == "front")
    deff_front_def *= (1.0 + wall_bonus_pct(deff_city.wall_level))
    att_front_def = sum_defense(att, vs_cav_share=deff_cav_share, pred=lambda s: s.line == "front")
    att_loss_frac, deff_loss_frac = travian_soft_losses(att_front_attack, deff_front_def)
    att_losses = apply_losses(att, att_loss_frac, lambda s: s.line == "front" and s.role in ("inf","cav"))
    deff_losses = apply_losses(deff, deff_loss_frac, lambda s: s.line == "front" and s.role in ("inf","cav"))
    if att_losses:
        log.append(f"Phase 3 – Infantry Clash: Attacker loses {sum(att_losses.values())} frontline units.")
    if deff_losses:
        log.append(f"Phase 3 – Infantry Clash: Defender loses {sum(deff_losses.values())} frontline units.")
    return {"attacker_kills": deff_losses, "defender_kills": att_losses}

def phase_siege(att: Army, deff_city: CityDefense, log: List[str]):
    siege_power = sum_attack(att, lambda s: s.role == "siege")
    front_survives = exists(att, lambda s: s.line == "front" and s.role in ("inf","cav"))
    damage_done = 0.0
    if siege_power > 0 and front_survives:
        damage_done = siege_power
        deff_city.building_hp = max(0.0, deff_city.building_hp - damage_done)
        log.append(f"Phase 4 – Siege: Attacker siege deals {damage_done:.0f} damage. City HP now {deff_city.building_hp:.0f}.")
    elif siege_power > 0:
        log.append("Phase 4 – Siege: Siege present but no frontline survived; siege eliminated before firing.")
    return {"siege_damage": damage_done}

def one_turn_battle(attacker: Army, defender: Army, defender_city: CityDefense) -> Dict:
    att = {k: int(v) for k, v in attacker.items() if v > 0}
    deff = {k: int(v) for k, v in defender.items() if v > 0}
    city = CityDefense(wall_level=defender_city.wall_level, building_hp=defender_city.building_hp)
    log: List[str] = []
    phases = {}
    phases["archer_volley"]  = phase_archer_volley(att, deff, city, log)
    phases["cavalry_charge"] = phase_cavalry_charge(att, deff, city, log)
    phases["infantry_clash"] = phase_infantry_clash(att, deff, city, log)
    phases["siege"]          = phase_siege(att, city, log)
    return {
        "log": log,
        "phases": phases,
        "attacker_survivors": summarize(att),
        "defender_survivors": summarize(deff),
        "defender_city": {"wall_level": city.wall_level, "building_hp": city.building_hp},
    }


if __name__ == "__main__":
    print("--- Line Battle Simulator ---")
    # Remove "Archers" from UNIT_CATALOG and treat "Light Infantry" as both mid-line and ranged
    # So, remove "Archers" entry:
    # "Archers":        UnitStats("Archers",        role="ranged", line="mid", attack=6, def_inf=3,  def_cav=2,  era="Classical"),
    # And update "Light Infantry" to have both roles "inf" and "ranged"
    # Since UnitStats.role is a string, we can treat "Light Infantry" as ranged wherever "ranged" is checked.

    # To do this, update all code that checks for s.role == "ranged" to also include "Light Infantry" by name.

    # For the unit list printout, just print as before:
    for unit in UNIT_CATALOG:
        print(f"  - {unit}")

    def get_army_input(side: str) -> Army:
        print(f"\nEnter number of units for {side} (leave blank for 0):")
        army = {}
        for unit in UNIT_CATALOG:
            try:
                val = input(f"  {unit}: ")
                count = int(val) if val.strip() else 0
            except Exception:
                count = 0
            if count > 0:
                army[unit] = count
        return army

    attacker = get_army_input("Attacker")
    defender = get_army_input("Defender")

    try:
        wall_level = int(input("\nDefender wall level (default 0): ") or "0")
    except Exception:
        wall_level = 0
    try:
        building_hp = float(input("Defender building HP (default 100): ") or "100")
    except Exception:
        building_hp = 100.0
    defender_city = CityDefense(wall_level=wall_level, building_hp=building_hp)

    result = one_turn_battle(attacker, defender, defender_city)
    print("\n--- Battle Log ---")
    for line in result["log"]:
        print(line)
    print("\nAttacker survivors:", result["attacker_survivors"])
    print("Defender survivors:", result["defender_survivors"])
    print("Defender city:", result["defender_city"])
