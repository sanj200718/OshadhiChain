// Small API client. The JWT is kept in localStorage.
const KEY = "oshadhi_auth";

export const getAuth = () => {
  try { return JSON.parse(localStorage.getItem(KEY)); } catch { return null; }
};
export const setAuth = (a) => localStorage.setItem(KEY, JSON.stringify(a));
export const clearAuth = () => localStorage.removeItem(KEY);

async function request(path, { method = "GET", body, auth = true } = {}) {
  const headers = {};
  const a = getAuth();
  if (auth && a) headers.Authorization = `Bearer ${a.access_token}`;
  let res;
  try { res = await fetch(`/api${path}`, { method, body, headers }); }
  catch { throw new Error("Cannot reach the server. Check your internet connection and that the server is running."); }
  let data = null;
  try { data = await res.json(); } catch { /* not json */ }
  if (res.status === 401 && auth) { clearAuth(); window.location.href = "/login"; }
  if (!res.ok) {
    const d = data?.detail;
    throw new Error(typeof d === "string" ? d : Array.isArray(d) ? d.map((x) => x.msg).join(", ") : `Server error (HTTP ${res.status}). Check the server terminal for details.`);
  }
  return data;
}

const form = (obj) => {
  const f = new FormData();
  Object.entries(obj).forEach(([k, v]) => f.append(k, v));
  return f;
};

export const api = {
  register: (o) => request("/auth/register", { method: "POST", body: form(o), auth: false }),
  login: (username, password) => request("/auth/login", { method: "POST", body: form({ username, password }), auth: false }),
  myBatches: () => request("/batches"),
  createBatch: (o) => request("/batches", { method: "POST", body: form(o) }),
  summary: (id) => request(`/batches/${encodeURIComponent(id)}/summary`),
  handoff: (id, o) => request(`/batches/${encodeURIComponent(id)}/handoff`, { method: "POST", body: form(o) }),
  link: (id) => request(`/batches/${encodeURIComponent(id)}/link`, { auth: false }),
  trace: (id) => request(`/batches/${encodeURIComponent(id)}/trace`, { auth: false }),
};

// Accepts a raw batch ID or the full trace URL found inside the QR code.
export const parseBatchId = (text) => {
  const m = String(text).match(/OSH-[A-Z0-9]{8}/i);
  return m ? m[0].toUpperCase() : null;
};

export const getLocation = () =>
  new Promise((resolve) => {
    if (!navigator.geolocation) return resolve("");
    navigator.geolocation.getCurrentPosition(
      (p) => resolve(`${p.coords.latitude.toFixed(4)}, ${p.coords.longitude.toFixed(4)}`),
      () => resolve(""),
      { timeout: 6000 }
    );
  });
