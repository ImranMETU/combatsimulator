import { useMemo, useState } from "react";
import { simulateBattle, type Army, type City } from "./api";

/** Reusable numeric input that enforces non-negative integers */
function IntInput({
  value,
  onChange,
  min = 0,
  step = 1,
  placeholder,
  label,
}: {
  value: number;
  onChange: (v: number) => void;
  min?: number;
  step?: number;
  placeholder?: string;
  label?: string;
}) {
  return (
    <label style={{ display: "grid", gap: 6 }}>
      {label && <span style={{ fontSize: 12, opacity: 0.8 }}>{label}</span>}
      <input
        type="number"
        min={min}
        step={step}
        value={Number.isFinite(value) ? value : 0}
        placeholder={placeholder}
        onChange={(e) => {
          const n = Number(e.target.value);
          onChange(!Number.isFinite(n) || n < min ? min : Math.floor(n));
        }}
        style={{
          padding: "8px 10px",
          border: "1px solid #d0d7de",
          borderRadius: 8,
          fontSize: 14,
          width: 140,
        }}
      />
    </label>
  );
}

type UnitKey = "Light Infantry" | "Heavy Infantry" | "Cavalry" | "Siege";
const UNIT_KEYS: UnitKey[] = ["Light Infantry", "Heavy Infantry", "Cavalry", "Siege"];

const DEFAULT_ATT: Army = { "Light Infantry": 10, "Heavy Infantry": 5, Cavalry: 3, Siege: 1 };
const DEFAULT_DEF: Army = { "Light Infantry": 8, "Heavy Infantry": 6, Cavalry: 2, Siege: 0 };
const DEFAULT_CITY: City = { wall_level: 1, building_hp: 100 };

/** Simple stacked bar: casualties (light) + survivors (dark) */
function BarRow({
  label,
  start,
  survivors,
  maxForScale,
  color = "#111827",
}: {
  label: string;
  start: number;
  survivors: number;
  maxForScale: number;
  color?: string;
}) {
  const safeStart = Math.max(0, start);
  const safeSurv = Math.max(0, Math.min(safeStart, survivors));
  const dead = Math.max(0, safeStart - safeSurv);
  const scale = Math.max(1, maxForScale); // avoid /0
  const widthTotalPct = (safeStart / scale) * 100;
  const widthDeadPct = (dead / scale) * 100;
  const widthSurvPct = (safeSurv / scale) * 100;

  return (
    <div style={{ display: "grid", gap: 6 }}>
      <div style={{ fontSize: 12, display: "flex", justifyContent: "space-between" }}>
        <span>{label}</span>
        <span>
          {safeSurv}/{safeStart} ({dead} lost)
        </span>
      </div>
      <div style={{ background: "#f3f4f6", height: 12, borderRadius: 6, position: "relative", overflow: "hidden" }}>
        {/* total length hint */}
        <div
          style={{
            position: "absolute",
            left: 0,
            top: 0,
            height: "100%",
            width: `${widthTotalPct}%`,
            background: "#e5e7eb",
          }}
        />
        {/* casualties */}
        <div
          style={{
            position: "absolute",
            left: 0,
            top: 0,
            height: "100%",
            width: `${widthDeadPct}%`,
            background: "#d1d5db",
          }}
          title="Casualties"
        />
        {/* survivors */}
        <div
          style={{
            position: "absolute",
            left: `${widthDeadPct}%`,
            top: 0,
            height: "100%",
            width: `${widthSurvPct}%`,
            background: color,
          }}
          title="Survivors"
        />
      </div>
    </div>
  );
}

export default function MyComponent() {
  const [att, setAtt]   = useState<Army>({ ...DEFAULT_ATT });
  const [deff, setDef]  = useState<Army>({ ...DEFAULT_DEF });
  const [city, setCity] = useState<City>({ ...DEFAULT_CITY });

  const [loading, setLoading] = useState(false);
  const [error, setError]     = useState<string | null>(null);
  const [result, setResult]   = useState<any>(null);

  // Keep snapshots of what you actually submitted so we can compute casualties accurately
  const [submittedAtt, setSubmittedAtt] = useState<Army | null>(null);
  const [submittedDef, setSubmittedDef] = useState<Army | null>(null);

  const totals = useMemo(() => {
    const sum = (a: Army) => UNIT_KEYS.reduce((acc, k) => acc + (a[k] || 0), 0);
    return { att: sum(att), deff: sum(deff) };
  }, [att, deff]);

  function updateArmy(setArmy: (a: Army) => void, army: Army, key: UnitKey, value: number) {
    setArmy({ ...army, [key]: value });
  }

  function resetAll() {
    setAtt({ ...DEFAULT_ATT });
    setDef({ ...DEFAULT_DEF });
    setCity({ ...DEFAULT_CITY });
    setResult(null);
    setError(null);
    setSubmittedAtt(null);
    setSubmittedDef(null);
  }

  const [showLog, setShowLog] = useState(true);
  const [showRaw, setShowRaw] = useState(false);

  async function onRunServer() {
    try {
      setLoading(true);
      setError(null);
      setResult(null);
      setSubmittedAtt({ ...att });
      setSubmittedDef({ ...deff });
      const data = await simulateBattle(att, deff, city);
      setResult(data);
    } catch (e: any) {
      setError(e?.message || "Simulation failed");
    } finally {
      setLoading(false);
    }
  }

  // Casualty data for charts (after we have a result & snapshots)
  const attackerBars =
    result && submittedAtt
      ? UNIT_KEYS.map((k) => ({
          k,
          start: submittedAtt[k] || 0,
          survivors: result.attacker_survivors?.[k] ?? 0,
        }))
      : [];

  const defenderBars =
    result && submittedDef
      ? UNIT_KEYS.map((k) => ({
          k,
          start: submittedDef[k] || 0,
          survivors: result.defender_survivors?.[k] ?? 0,
        }))
      : [];

  const maxScale = Math.max(
    ...attackerBars.map((r) => r.start),
    ...defenderBars.map((r) => r.start),
    1,
  );

  return (
    <div style={{ padding: 16, display: "grid", gap: 16, maxWidth: 980, margin: "0 auto" }}>
      <h2 style={{ margin: "4px 0 0 0" }}>Line Battle – Server Simulation</h2>

      {/* Armies */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "1fr 1fr",
          gap: 16,
          alignItems: "start",
        }}
      >
        {/* Attacker */}
        <div style={{ border: "1px solid #e5e7eb", borderRadius: 12, padding: 16 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
            <h3 style={{ margin: 0 }}>Attacker</h3>
            <span style={{ fontSize: 12, opacity: 0.7 }}>Total: {totals.att}</span>
          </div>
          <div style={{ display: "grid", gap: 10, marginTop: 12 }}>
            {UNIT_KEYS.map((k) => (
              <IntInput key={k} label={k} value={att[k] || 0} onChange={(v) => updateArmy(setAtt, att, k, v)} />
            ))}
          </div>
        </div>

        {/* Defender */}
        <div style={{ border: "1px solid #e5e7eb", borderRadius: 12, padding: 16 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
            <h3 style={{ margin: 0 }}>Defender</h3>
            <span style={{ fontSize: 12, opacity: 0.7 }}>Total: {totals.deff}</span>
          </div>
          <div style={{ display: "grid", gap: 10, marginTop: 12 }}>
            {UNIT_KEYS.map((k) => (
              <IntInput key={k} label={k} value={deff[k] || 0} onChange={(v) => updateArmy(setDef, deff, k, v)} />
            ))}
          </div>
        </div>
      </div>

      {/* City */}
      <div style={{ border: "1px solid #e5e7eb", borderRadius: 12, padding: 16 }}>
        <h3 style={{ marginTop: 0 }}>City Defense</h3>
        <div style={{ display: "flex", flexWrap: "wrap", gap: 12 }}>
          <IntInput label="Wall Level" value={city.wall_level} onChange={(v) => setCity((c) => ({ ...c, wall_level: v }))} />
          <IntInput label="Building HP" value={city.building_hp} onChange={(v) => setCity((c) => ({ ...c, building_hp: v }))} />
        </div>
      </div>

      {/* Actions */}
      <div style={{ display: "flex", gap: 12, flexWrap: "wrap", alignItems: "center" }}>
        <button
          onClick={onRunServer}
          disabled={loading}
          style={{
            padding: "10px 14px",
            border: "1px solid #111827",
            borderRadius: 10,
            background: loading ? "#f3f4f6" : "#111827",
            color: loading ? "#111827" : "#fff",
            fontWeight: 600,
            cursor: loading ? "not-allowed" : "pointer",
          }}
        >
          {loading ? "Running…" : "Simulate (Server)"}
        </button>
        <button
          onClick={resetAll}
          disabled={loading}
          style={{
            padding: "10px 14px",
            border: "1px solid #d1d5db",
            borderRadius: 10,
            background: "#fff",
            color: "#111827",
            fontWeight: 600,
            cursor: loading ? "not-allowed" : "pointer",
          }}
        >
          Reset
        </button>

        <label style={{ display: "flex", alignItems: "center", gap: 6, marginLeft: 8 }}>
          <input type="checkbox" checked={showLog} onChange={(e) => setShowLog(e.target.checked)} />
          Show phase log
        </label>
        <label style={{ display: "flex", alignItems: "center", gap: 6 }}>
          <input type="checkbox" checked={showRaw} onChange={(e) => setShowRaw(e.target.checked)} />
          Show raw JSON
        </label>
      </div>

      {/* Casualty Overview */}
      {result && (submittedAtt || submittedDef) && (
        <div style={{ border: "1px solid #e5e7eb", borderRadius: 12, padding: 16 }}>
          <h3 style={{ marginTop: 0 }}>Casualty Overview</h3>

          {/* Legend */}
          <div style={{ display: "flex", gap: 12, alignItems: "center", marginBottom: 10, fontSize: 12 }}>
            <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
              <span style={{ width: 14, height: 10, background: "#d1d5db", display: "inline-block" }} />
              Casualties
            </span>
            <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
              <span style={{ width: 14, height: 10, background: "#111827", display: "inline-block" }} />
              Survivors
            </span>
            <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
              <span style={{ width: 14, height: 10, background: "#e5e7eb", display: "inline-block" }} />
              Starting size (scale)
            </span>
          </div>

          <div
            style={{
              display: "grid",
              gridTemplateColumns: "1fr 1fr",
              gap: 16,
              alignItems: "start",
            }}
          >
            <div>
              <h4 style={{ margin: "4px 0 10px 0" }}>Attacker</h4>
              <div style={{ display: "grid", gap: 10 }}>
                {attackerBars.map(({ k, start, survivors }) => (
                  <BarRow key={k} label={k} start={start} survivors={survivors} maxForScale={maxScale} color="#0f766e" />
                ))}
              </div>
            </div>
            <div>
              <h4 style={{ margin: "4px 0 10px 0" }}>Defender</h4>
              <div style={{ display: "grid", gap: 10 }}>
                {defenderBars.map(({ k, start, survivors }) => (
                  <BarRow key={k} label={k} start={start} survivors={survivors} maxForScale={maxScale} color="#1d4ed8" />
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Result (log + JSON) */}
      {result && (
        <div style={{ border: "1px solid #e5e7eb", borderRadius: 12, padding: 16 }}>
          <h3 style={{ marginTop: 0 }}>Result</h3>

          {showLog && Array.isArray(result.log) && result.log.length > 0 && (
            <ol style={{ marginTop: 0 }}>
              {result.log.map((line: string, i: number) => (
                <li key={i}>{line}</li>
              ))}
            </ol>
          )}

          {showRaw && (
            <pre style={{ marginTop: 12, whiteSpace: "pre-wrap" }}>
              {JSON.stringify(result, null, 2)}
            </pre>
          )}
        </div>
      )}
    </div>
  );
}
