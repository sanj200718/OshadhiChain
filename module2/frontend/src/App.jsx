import { Link, Navigate, Route, Routes, useNavigate } from "react-router-dom";
import { clearAuth, getAuth } from "./api";
import Login from "./pages/Login.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import NewBatch from "./pages/NewBatch.jsx";
import Scan from "./pages/Scan.jsx";
import Handoff from "./pages/Handoff.jsx";
import Trace from "./pages/Trace.jsx";
import QrPage from "./pages/QrPage.jsx";

function Protected({ children }) {
  return getAuth() ? children : <Navigate to="/login" replace />;
}

function Header() {
  const nav = useNavigate();
  const auth = getAuth();
  return (
    <header className="bg-leaf-900 text-white">
      <div className="mx-auto flex max-w-2xl items-center justify-between px-4 py-3">
        <Link to={auth ? "/" : "/login"} className="text-lg font-bold">🌿 OshadhiChain</Link>
        {auth && (
          <div className="flex items-center gap-3 text-sm">
            <span className="hidden sm:inline">{auth.name} · {auth.role}</span>
            <button className="underline" onClick={() => { clearAuth(); nav("/login"); }}>Log out</button>
          </div>
        )}
      </div>
    </header>
  );
}

export default function App() {
  return (
    <>
      <Header />
      <main className="mx-auto max-w-2xl px-4 py-5">
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/trace/:id" element={<Trace />} />
          <Route path="/" element={<Protected><Dashboard /></Protected>} />
          <Route path="/new" element={<Protected><NewBatch /></Protected>} />
          <Route path="/scan" element={<Protected><Scan /></Protected>} />
          <Route path="/qr/:id" element={<Protected><QrPage /></Protected>} />
          <Route path="/handoff/:id" element={<Protected><Handoff /></Protected>} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </>
  );
}
