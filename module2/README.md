# OshadhiChain – Module 2: QR-Based Herbal Supply Chain Traceability

Every harvested batch of Ashwagandha gets a unique QR code. Each handler (collector → trader → processor → manufacturer)
scans it and records the handoff with a **weight, location and photo**. The system compares each new photo and weight with
the earlier records and flags possible swapping, mixing or dilution. Records are chained with SHA-256 hashes, so any later
edit (even to a photo file) is detected. Consumers scan the QR and see the batch's full verified journey.

## Features
- Unique batch ID + printable QR code (QR opens the public trace page)
- Camera QR scanner (React) with manual-ID fallback
- Photo at every handoff (phone camera), compared with the previous **and** the original harvest photo
  (perceptual hash + colour histogram)
- Fraud flags: `PHOTO_MISMATCH`, `WEIGHT_GAIN`, `WEIGHT_LOSS`, `OUT_OF_ORDER`
- Tamper-evident hash chain (includes photo file hash); verdict **VERIFIED / SUSPICIOUS / TAMPERED**
- JWT login with roles; only collectors create batches
- Public consumer trace page (no login)

## Tech stack
React + Vite + Tailwind CSS · FastAPI · SQLAlchemy (SQLite by default, PostgreSQL via `DB_URL`) · JWT · qrcode · Pillow/imagehash

## Run it
**Backend**
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload          # http://localhost:8000/docs
python -m pytest -q                    # 8 tests
```
**Frontend (development)**
```bash
cd frontend
npm install
npm run dev                            # http://localhost:5173  (proxies /api to :8000)
```
**Single-server / production**: `npm run build` in `frontend`, then start the backend – it serves `frontend/dist` automatically.

### Environment variables (backend)
| Variable | Default | Meaning |
|---|---|---|
| `JWT_SECRET` | `change-me-in-production` | **Set this** to a long random string |
| `DB_URL` | `sqlite:///./oshadhichain.db` | e.g. `postgresql+psycopg2://user:pw@host/db` (install `psycopg2-binary`) |
| `FRONTEND_URL` | `http://localhost:5173` | Address printed inside the QR codes (use your real domain; port 8000 if serving the build) |
| `UPLOAD_DIR` | `uploads` | Where handoff photos are stored |
| `PHOTO_HAMMING_LIMIT`, `PHOTO_COLOR_MIN_SIM`, `MAX_WEIGHT_GAIN_PCT`, `MAX_WEIGHT_LOSS_PCT` | 18, 0.45, 2, 8 | Fraud thresholds – tune with real photos |

> The phone camera scanner only works on **HTTPS** (or `localhost`). For phone testing use a tunnel (e.g. ngrok) or deploy with HTTPS,
> and set `FRONTEND_URL` to that address.

## API summary
| Method | Path | Who |
|---|---|---|
| POST | `/api/auth/register`, `/api/auth/login` | anyone |
| POST | `/api/batches` | collector (creates batch + first record) |
| GET | `/api/batches` | logged in (batches you handled) |
| GET | `/api/batches/{id}/qr` | anyone (PNG) |
| GET | `/api/batches/{id}/summary` | logged in |
| POST | `/api/batches/{id}/handoff` | logged in (photo, weight, location) |
| GET | `/api/batches/{id}/trace` | public (journey + verdict) |

## Project layout
```
backend/app/    config, db, models, security, traceability (fraud + hash chain), main (API)
backend/tests/  pytest suite
frontend/src/   pages: Login, Dashboard, NewBatch, Scan, Handoff, Trace
```

## Limitations / future work
- Photo comparison is a heuristic; replace with an image-embedding model for stronger matching.
- Hash chain is stored in one database; the report's future-scope blockchain would anchor it externally.
- Integration points for other modules (worker IDs from Module 1, potency-risk score from Module 3) are not wired yet.
