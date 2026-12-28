import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, getAuth } from "../api";

const VERDICT = {
  VERIFIED: { cls: "bg-green-100 text-green-800", icon: "✅", text: "Verified - no issues found in this batch's journey" },
  SUSPICIOUS: { cls: "bg-amber-100 text-amber-800", icon: "⚠️", text: "Suspicious - one or more handoffs were flagged" },
  TAMPERED: { cls: "bg-red-100 text-red-800", icon: "❌", text: "Tampered - stored records or photos were altered" },
};

export default function Trace() {
  const { id } = useParams();
  const [d, setD] = useState(null);
  const [err, setErr] = useState("");
  useEffect(() => { api.trace(id).then(setD).catch((e) => setErr(e.message)); }, [id]);

  if (err) return <p className="card text-red-600">{err}</p>;
  if (!d) return <p className="text-gray-500">Loading…</p>;
  const v = VERDICT[d.verdict];

  return (
    <div className="space-y-4">
      <div className="card">
        <p className="text-sm text-gray-500">{d.herb} batch</p>
        <h1 className="font-mono text-xl font-bold">{d.batch_id}</h1>
        <p className="text-sm">Farmer: {d.farmer} · Origin: {d.origin} · Harvested: {d.harvest_date}</p>
      </div>
      <div className={`rounded-xl p-4 font-semibold ${v.cls}`}>{v.icon} {v.text}</div>
      {d.chain_problems.length > 0 && <ul className="list-disc pl-5 text-sm text-red-700">{d.chain_problems.map((p) => <li key={p}>{p}</li>)}</ul>}

      <h2 className="text-lg font-semibold">Journey</h2>
      <ol className="space-y-3 border-l-2 border-leaf-600 pl-4">
        {d.journey.map((e) => (
          <li key={e.seq} className="card">
            <div className="flex gap-3">
              <img src={`/api/batches/${d.batch_id}/photo/${e.seq}`} alt="handoff" className="h-20 w-20 rounded-lg object-cover" />
              <div className="text-sm">
                <p className="font-semibold capitalize">{e.seq + 1}. {e.stage}</p>
                <p>{e.actor} ({e.role})</p>
                <p>{e.weight_kg} kg · {e.location}</p>
                <p className="text-gray-500">{new Date(e.timestamp).toLocaleString()}</p>
                {e.notes && <p className="italic">“{e.notes}”</p>}
              </div>
            </div>
            {e.flags.map((x) => <p key={x.code} className="mt-2 rounded bg-amber-50 p-2 text-xs text-amber-800">⚠ {x.message}</p>)}
          </li>
        ))}
      </ol>
      {getAuth() && (
        <div className="grid grid-cols-2 gap-2">
          <Link to={`/handoff/${d.batch_id}`} className="btn text-center">Record my handoff</Link>
          <Link to={`/qr/${d.batch_id}`} className="btn-light text-center">QR / link</Link>
        </div>
      )}
    </div>
  );
}
