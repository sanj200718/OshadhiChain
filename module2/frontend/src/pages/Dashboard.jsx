import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, getAuth } from "../api";

export default function Dashboard() {
  const auth = getAuth();
  const [batches, setBatches] = useState(null);
  const [err, setErr] = useState("");
  useEffect(() => { api.myBatches().then(setBatches).catch((e) => setErr(e.message)); }, []);

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3">
        <Link to="/scan" className="btn text-center">📷 Scan a batch QR</Link>
        {auth.role === "collector" && <Link to="/new" className="btn-light text-center">➕ New harvest batch</Link>}
      </div>
      <h2 className="text-lg font-semibold">Batches you handled</h2>
      {err && <p className="text-red-600">{err}</p>}
      {batches === null && !err && <p className="text-gray-500">Loading…</p>}
      {batches?.length === 0 && <p className="card text-gray-600">Nothing yet. Scan a QR code to receive a batch{auth.role === "collector" ? ", or create a new harvest batch" : ""}.</p>}
      {batches?.map((b) => (
        <div key={b.batch_id} className="card flex items-center justify-between">
          <div>
            <Link to={`/trace/${b.batch_id}`} className="font-semibold text-leaf-700 underline">{b.batch_id}</Link>
            <p className="text-sm text-gray-600">{b.farmer} · {b.origin} · {b.stage} · {b.weight_kg} kg</p>
          </div>
          <div className="flex flex-col items-end gap-1">
            {b.flagged && <span className="rounded bg-amber-100 px-2 py-1 text-xs font-semibold text-amber-800">⚠ flagged</span>}
            <Link to={`/qr/${b.batch_id}`} className="text-sm text-leaf-700 underline">QR / link</Link>
          </div>
        </div>
      ))}
    </div>
  );
}
