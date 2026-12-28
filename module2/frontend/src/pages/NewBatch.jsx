import { useState } from "react";
import { Link } from "react-router-dom";
import { api, getLocation } from "../api";
import PhotoInput from "./PhotoInput.jsx";

export default function NewBatch() {
  const [f, setF] = useState({ farmer_name: "", origin_location: "", harvest_date: new Date().toISOString().slice(0, 10), weight_kg: "" });
  const [photo, setPhoto] = useState(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(null);
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });

  async function useGps() {
    const loc = await getLocation();
    if (loc) setF((p) => ({ ...p, origin_location: loc }));
    else setErr("Could not read GPS - please type the location.");
  }

  async function submit(e) {
    e.preventDefault();
    setErr(""); setBusy(true);
    try { setDone(await api.createBatch({ ...f, photo })); }
    catch (x) { setErr(x.message); } finally { setBusy(false); }
  }

  if (done)
    return (
      <div className="card space-y-3 text-center">
        <h1 className="text-xl font-bold">Batch created ✅</h1>
        <p className="font-mono text-lg">{done.batch_id}</p>
        <img src={`/api/batches/${done.batch_id}/qr`} alt="QR code" className="mx-auto w-64" />
        <a href={done.trace_url} className="block break-all rounded-lg bg-leaf-50 p-2 text-sm text-leaf-700 underline">{done.trace_url}</a>
        <p className="text-sm text-gray-600">Print this QR and attach it to the batch. Every handler scans the same code at handoff. You can reopen it any time from the dashboard.</p>
        <button className="btn" onClick={() => window.print()}>🖨 Print QR</button>
        <Link to={`/qr/${done.batch_id}`} className="btn-light inline-block">Copy / download / share link</Link>
        <Link to="/" className="btn-light inline-block">Back to dashboard</Link>
      </div>
    );

  return (
    <form onSubmit={submit} className="card space-y-3">
      <h1 className="text-xl font-bold">New harvest batch</h1>
      <div><label className="label">Farmer name</label><input className="input" required value={f.farmer_name} onChange={set("farmer_name")} /></div>
      <div>
        <label className="label">Origin / field location</label>
        <div className="flex gap-2">
          <input className="input" required value={f.origin_location} onChange={set("origin_location")} />
          <button type="button" className="btn-light whitespace-nowrap" onClick={useGps}>📍 GPS</button>
        </div>
      </div>
      <div className="grid grid-cols-2 gap-3">
        <div><label className="label">Harvest date</label><input className="input" type="date" required value={f.harvest_date} onChange={set("harvest_date")} /></div>
        <div><label className="label">Weight (kg)</label><input className="input" type="number" step="0.01" min="0.01" required value={f.weight_kg} onChange={set("weight_kg")} /></div>
      </div>
      <PhotoInput file={photo} onChange={setPhoto} label="Photo of the harvested herb" />
      {err && <p className="text-sm text-red-600">{err}</p>}
      <button className="btn" disabled={busy || !photo}>{busy ? "Saving…" : "Create batch & QR code"}</button>
    </form>
  );
}
