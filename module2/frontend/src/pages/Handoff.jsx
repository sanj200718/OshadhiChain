import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, getAuth, getLocation } from "../api";
import PhotoInput from "./PhotoInput.jsx";

const STAGES = { collector: ["collected"], trader: ["traded", "stored", "transported"], processor: ["processed", "stored"], manufacturer: ["received", "manufactured"] };

export default function Handoff() {
  const { id } = useParams();
  const auth = getAuth();
  const [sum, setSum] = useState(null);
  const [f, setF] = useState({ stage: STAGES[auth.role][0], weight_kg: "", location: "", notes: "" });
  const [photo, setPhoto] = useState(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState(null);
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });

  useEffect(() => {
    api.summary(id).then(setSum).catch((e) => setErr(e.message));
    getLocation().then((l) => l && setF((p) => ({ ...p, location: p.location || l })));
  }, [id]);

  async function submit(e) {
    e.preventDefault();
    setErr(""); setBusy(true);
    try { setResult(await api.handoff(id, { ...f, photo })); }
    catch (x) { setErr(x.message); } finally { setBusy(false); }
  }

  if (result)
    return (
      <div className="card space-y-3">
        {result.status === "OK" ? (
          <h1 className="text-xl font-bold text-green-700">Handoff recorded ✅</h1>
        ) : (
          <>
            <h1 className="text-xl font-bold text-amber-700">Recorded, but flagged ⚠</h1>
            <p className="text-sm text-gray-600">The record is saved and visible to everyone who scans this batch.</p>
            <ul className="list-disc space-y-1 pl-5 text-sm text-amber-800">{result.flags.map((x) => <li key={x.code}>{x.message}</li>)}</ul>
          </>
        )}
        <Link to={`/trace/${id}`} className="btn inline-block text-center">View batch journey</Link>
        <Link to="/" className="btn-light inline-block">Dashboard</Link>
      </div>
    );

  return (
    <div className="space-y-4">
      {sum && (
        <div className="card text-sm">
          <p className="font-mono text-base font-semibold">{sum.batch_id}</p>
          <p>{sum.herb} · Farmer {sum.farmer} · {sum.origin}</p>
          <p className="text-gray-600">Last: {sum.last_stage} by {sum.last_holder} ({sum.last_role}), {sum.last_weight_kg} kg · {sum.handoffs} record(s)</p>
        </div>
      )}
      {!sum && err && <p className="text-red-600">{err}</p>}
      {sum && (
        <form onSubmit={submit} className="card space-y-3">
          <h1 className="text-xl font-bold">Record your handoff</h1>
          <div>
            <label className="label">Stage</label>
            <select className="input" value={f.stage} onChange={set("stage")}>{STAGES[auth.role].map((s) => <option key={s}>{s}</option>)}</select>
          </div>
          <div><label className="label">Weight you received (kg)</label><input className="input" type="number" step="0.01" min="0.01" required value={f.weight_kg} onChange={set("weight_kg")} /></div>
          <div><label className="label">Location</label><input className="input" required value={f.location} onChange={set("location")} /></div>
          <div><label className="label">Notes (optional)</label><input className="input" value={f.notes} onChange={set("notes")} /></div>
          <PhotoInput file={photo} onChange={setPhoto} label="Photo of the batch right now" />
          {err && <p className="text-sm text-red-600">{err}</p>}
          <button className="btn" disabled={busy || !photo}>{busy ? "Checking & saving…" : "Submit handoff"}</button>
        </form>
      )}
    </div>
  );
}
