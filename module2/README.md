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
python -m pytest -q                    # 12 tests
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
| `DB_URL` (or `DATABASE_URL`) | `sqlite:///./oshadhichain.db` | PostgreSQL URL; `postgres://` / `postgresql://` are fixed up automatically |
| `FRONTEND_URL` | auto | Address inside the QR codes. **Auto-detected** on GitHub Codespaces, Render and Railway; set it yourself elsewhere |
| `PHOTO_RULE`, `PHOTO_HAMMING_LIMIT`, `PHOTO_COLOR_MIN_SIM` | and, 18, 0.45 | Photo-fraud settings – calibrate with `tools/calibrate_photos.py` |
| `MAX_WEIGHT_GAIN_PCT`, `MAX_WEIGHT_LOSS_PCT` | 2, 8 | Weight-change limits between handoffs |

> The phone camera scanner only works on **HTTPS** (or `localhost`). GitHub Codespaces and Render give you HTTPS automatically.
> Photos are stored **in the database**, so nothing is lost when a host restarts.

## Calibrating the photo checks (do this with real photos)
Put photos in one sub-folder per physical lot (same roots, different angles/lighting), plus a look-alike/mixed lot if you have one:
```
photos/lot_A/*.jpg   photos/lot_B/*.jpg   photos/fake_mix/*.jpg
python backend/tools/calibrate_photos.py photos/
```
It reports false alarms and missed fraud for your current settings, finds the best `PHOTO_RULE` / thresholds, and prints the
`export ...` lines to use.

## Deploying (Render, free)
1. Push this repo to GitHub. 2. On render.com: **New + → Blueprint** → choose the repo (it reads `render.yaml` and creates the app + a Postgres DB).
3. Wait for the build; open the URL Render gives you. QR codes automatically use that address.
Notes: free web services sleep after ~15 min idle (about 1 min to wake); free Postgres expires after 30 days – check Render's current free-tier terms.
A `Dockerfile` is included for any other Docker host (Railway, Fly.io, a VPS).

## QR codes
Each batch has **one permanent QR** (it only contains the batch's trace link, so it never needs regenerating – the journey updates behind it).
Open **QR / link** on the dashboard to view, copy the link, download the PNG, print or share it again at any time.

## API summary
| Method | Path | Who |
|---|---|---|
| POST | `/api/auth/register`, `/api/auth/login` | anyone |
| POST | `/api/batches` | collector (creates batch + first record) |
| GET | `/api/batches` | logged in (batches you handled) |
| GET | `/api/batches/{id}/qr`, `/api/batches/{id}/link` | anyone (QR PNG / trace link) |
| GET | `/api/batches/{id}/summary` | logged in |
| POST | `/api/batches/{id}/handoff` | logged in (photo, weight, location) |
| GET | `/api/batches/{id}/trace` | public (journey + verdict) |

## Project layout
```
backend/app/    config, db, models, security, traceability (fraud + hash chain), main (API)
backend/tests/  pytest suite
backend/tools/  calibrate_photos.py
frontend/src/   pages: Login, Dashboard, NewBatch, QrPage, Scan, Handoff, Trace
Dockerfile, render.yaml   deployment
```

## Limitations / future work
- Photo comparison is a heuristic; replace with an image-embedding model for stronger matching.
- Hash chain is stored in one database; the report's future-scope blockchain would anchor it externally.
- Integration points for other modules (worker IDs from Module 1, potency-risk score from Module 3) are not wired yet.
