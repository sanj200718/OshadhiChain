import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, setAuth } from "../api";

const ROLES = ["collector", "trader", "processor", "manufacturer"];

export default function Login() {
  const nav = useNavigate();
  const [mode, setMode] = useState("login");
  const [f, setF] = useState({ name: "", username: "", password: "", role: "collector" });
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });

  async function submit(e) {
    e.preventDefault();
    setErr(""); setBusy(true);
    try {
      if (mode === "register") await api.register(f);
      const r = await api.login(f.username, f.password);
      setAuth(r);
      nav("/");
    } catch (x) { setErr(x.message); } finally { setBusy(false); }
  }

  return (
    <form onSubmit={submit} className="card space-y-3">
      <h1 className="text-xl font-bold">{mode === "login" ? "Log in" : "Create account"}</h1>
      {mode === "register" && (
        <>
          <div><label className="label">Full name</label><input className="input" required value={f.name} onChange={set("name")} /></div>
          <div>
            <label className="label">Your role in the supply chain</label>
            <select className="input" value={f.role} onChange={set("role")}>
              {ROLES.map((r) => <option key={r}>{r}</option>)}
            </select>
          </div>
        </>
      )}
      <div><label className="label">Username</label><input className="input" required value={f.username} onChange={set("username")} autoCapitalize="none" /></div>
      <div><label className="label">Password</label><input className="input" type="password" minLength={6} required value={f.password} onChange={set("password")} /></div>
      {err && <p className="text-sm text-red-600">{err}</p>}
      <button className="btn" disabled={busy}>{busy ? "Please wait…" : mode === "login" ? "Log in" : "Register & log in"}</button>
      <button type="button" className="w-full text-sm text-leaf-700 underline" onClick={() => { setMode(mode === "login" ? "register" : "login"); setErr(""); }}>
        {mode === "login" ? "New here? Create an account" : "Already registered? Log in"}
      </button>
    </form>
  );
}
