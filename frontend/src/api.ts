export type Army = Record<"Heavy Infantry" | "Cavalry" | "Light Infantry" | "Siege", number>;
export type City = { wall_level: number; building_hp: number };

export async function simulateBattle(att: Army, deff: Army, city: City) {
  const payload = { attacker: att, defender: deff, city };
  const res = await fetch("/api/simulate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err?.detail || `HTTP ${res.status}`);
  }
  return res.json();
}
