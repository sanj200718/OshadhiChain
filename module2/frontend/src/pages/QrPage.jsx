import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api";

// Shows the batch QR and its link - can be opened any time (e.g. to reprint a lost label).
export default function QrPage() {
  const { id } = useParams();
  const [url, setUrl] = useState("");
  const [copied, setCopied] = useState(false);
  const [err, setErr] = useState("");
  useEffect(() => { api.link(id).then((d) => setUrl(d.trace_url)).catch((e) => setErr(e.message)); }, [id]);

  async function copy() {
    try { await navigator.clipboard.writeText(url); setCopied(true); setTimeout(() => setCopied(false), 2000); }
    catch { window.prompt("Copy this link:", url); }
  }
  const share = () => navigator.share({ title: `OshadhiChain ${id}`, text: `Trace batch ${id}`, url }).catch(() => {});

  if (err) return <p className="card text-red-600">{err}</p>;
  return (
    <div className="card space-y-3 text-center">
      <h1 className="text-xl font-bold">Batch QR code</h1>
      <p className="font-mono text-lg">{id}</p>
      <img src={`/api/batches/${id}/qr`} alt={`QR code for ${id}`} className="mx-auto w-64" />
      {url && (
        <div className="rounded-lg bg-leaf-50 p-2 text-left text-sm">
          <p className="text-xs text-gray-500">Link inside the QR code</p>
          <a href={url} className="break-all text-leaf-700 underline">{url}</a>
        </div>
      )}
      <div className="grid grid-cols-2 gap-2 print:hidden">
        <button className="btn" onClick={copy}>{copied ? "Copied ✓" : "📋 Copy link"}</button>
        <a className="btn-light text-center" href={`/api/batches/${id}/qr`} download={`${id}-qr.png`}>⬇ Download QR</a>
        <button className="btn-light" onClick={() => window.print()}>🖨 Print</button>
        {navigator.share ? <button className="btn-light" onClick={share}>↗ Share</button> : <Link className="btn-light text-center" to={`/trace/${id}`}>View journey</Link>}
      </div>
      <p className="text-xs text-gray-500 print:hidden">This QR never changes - the same code stays on the batch for its whole journey. If the label is lost or damaged, reprint it from here.</p>
    </div>
  );
}
