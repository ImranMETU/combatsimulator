import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { useState } from "react";
import { simulateBattle } from "./api";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/api/, ""),
      },
    },
  },
});

export async function simulateBattle(att: any, deff: any, city: any) {
  const payload = { attacker: att, defender: deff, city };
  const res = await fetch("/api/simulate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail || `HTTP ${res.status}`);
  return res.json();
}

function MyComponent() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<any>(null);

  async function onRunServer(att: any, deff: any, city: any) {
    try {
      setLoading(true);
      setError(null);
      const data = await simulateBattle(att, deff, city);
      setResult(data);
    } catch (e: any) {
      setError(e.message || "Unknown error");
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <button onClick={() => onRunServer(attObj, defObj, cityObj)} disabled={loading}>
        {loading ? "Running…" : "Simulate (Server)"}
      </button>
      {error && <div className="error">{error}</div>}
      {result && <pre>{JSON.stringify(result, null, 2)}</pre>}
    </>
  );
}
cd C:\Imran\Python\TravianRipOff\frontend
npm install
npm run dev