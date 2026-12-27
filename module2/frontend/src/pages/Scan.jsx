import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Html5Qrcode } from "html5-qrcode";
import { parseBatchId } from "../api";

export default function Scan() {
  const nav = useNavigate();
  const [err, setErr] = useState("");
  const [manual, setManual] = useState("");
  const scanner = useRef(null);
  const handled = useRef(false);

  useEffect(() => {
    const s = new Html5Qrcode("qr-reader");
    scanner.current = s;
    s.start(
      { facingMode: "environment" },
      { fps: 10, qrbox: { width: 240, height: 240 } },
      (text) => {
        const id = parseBatchId(text);
        if (!id) return setErr("That QR code is not an OshadhiChain batch.");
        if (handled.current) return;
        handled.current = true;
        s.stop().catch(() => {}).finally(() => nav(`/handoff/${id}`));
      },
      () => {}
    ).catch(() => setErr("Camera not available (needs HTTPS or localhost, and camera permission). Type the batch ID below instead."));
    return () => { try { s.isScanning && s.stop().catch(() => {}); } catch { /* ignore */ } };
  }, [nav]);

  function go(e) {
    e.preventDefault();
    const id = parseBatchId(manual);
    if (!id) return setErr("Enter an ID like OSH-3F9A1C2B");
    nav(`/handoff/${id}`);
  }

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-bold">Scan batch QR code</h1>
      <div id="qr-reader" className="overflow-hidden rounded-xl bg-black/5" />
      {err && <p className="text-sm text-red-600">{err}</p>}
      <form onSubmit={go} className="card flex gap-2">
        <input className="input" placeholder="Or type batch ID (OSH-XXXXXXXX)" value={manual} onChange={(e) => setManual(e.target.value)} />
        <button className="btn-light">Go</button>
      </form>
    </div>
  );
}
