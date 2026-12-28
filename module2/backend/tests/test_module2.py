import io
import os
import tempfile

_tmp = tempfile.mkdtemp()
os.environ["DB_URL"] = f"sqlite:///{_tmp}/test.db"

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from app import main
from app.db import SessionLocal
from app.models import Handoff

c = TestClient(main.app)


def img(kind, shift=0):
    im = Image.new("RGB", (200, 200), "white")
    d = ImageDraw.Draw(im)
    if kind == "roots":    # brown/tan vertical roots
        for i in range(0, 200, 20):
            d.rectangle([i + shift, 0, i + 10 + shift, 200], fill=(150 + shift, 100, 50))
    else:                  # green leaves (clearly different material)
        for i in range(0, 200, 40):
            d.ellipse([i, i, i + 60, i + 60], fill=(0, 160, 30))
    b = io.BytesIO()
    im.save(b, "PNG")
    b.seek(0)
    return ("p.png", b, "image/png")


def user(username, role):
    c.post("/api/auth/register", data=dict(name=username.title(), username=username, password="secret1", role=role))
    r = c.post("/api/auth/login", data=dict(username=username, password="secret1"))
    return {"Authorization": "Bearer " + r.json()["access_token"]}


@pytest.fixture(scope="module")
def actors():
    return user("ravi", "collector"), user("tina", "trader"), user("pria", "processor")


def new_batch(h, weight=100):
    r = c.post("/api/batches", headers=h, data=dict(farmer_name="Ramesh", origin_location="Neemuch",
                                                    harvest_date="2026-10-01", weight_kg=weight),
               files=dict(photo=img("roots")))
    assert r.status_code == 200, r.text
    return r.json()["batch_id"]


def test_only_collector_creates(actors):
    col, tra, _ = actors
    r = c.post("/api/batches", headers=tra, data=dict(farmer_name="x", origin_location="y", harvest_date="z", weight_kg=5),
               files=dict(photo=img("roots")))
    assert r.status_code == 403


def test_qr_and_trace_url(actors):
    r = c.post("/api/batches", headers=actors[0], data=dict(farmer_name="a", origin_location="b", harvest_date="c", weight_kg=1),
               files=dict(photo=img("roots"))).json()
    assert r["trace_url"].endswith("/trace/" + r["batch_id"])
    q = c.get(f"/api/batches/{r['batch_id']}/qr")
    assert q.status_code == 200 and q.headers["content-type"] == "image/png"


def test_honest_chain_is_verified(actors):
    col, tra, pro = actors
    bid = new_batch(col)
    r = c.post(f"/api/batches/{bid}/handoff", headers=tra, data=dict(stage="traded", weight_kg=97, location="Mandsaur"),
               files=dict(photo=img("roots", 5))).json()
    assert r["status"] == "OK", r
    r = c.post(f"/api/batches/{bid}/handoff", headers=pro, data=dict(stage="processed", weight_kg=93, location="Indore"),
               files=dict(photo=img("roots", 8))).json()
    assert r["status"] == "OK", r
    t = c.get(f"/api/batches/{bid}/trace").json()
    assert t["verdict"] == "VERIFIED" and len(t["journey"]) == 3


def test_swapped_and_diluted_batch_is_flagged(actors):
    col, tra, _ = actors
    bid = new_batch(col)
    r = c.post(f"/api/batches/{bid}/handoff", headers=tra, data=dict(stage="traded", weight_kg=130, location="Mandsaur"),
               files=dict(photo=img("leaves"))).json()
    codes = {f["code"] for f in r["flags"]}
    assert r["status"] == "FLAGGED" and {"PHOTO_MISMATCH", "WEIGHT_GAIN"} <= codes
    assert c.get(f"/api/batches/{bid}/trace").json()["verdict"] == "SUSPICIOUS"


def test_out_of_order_flag(actors):
    col, tra, pro = actors
    bid = new_batch(col)
    c.post(f"/api/batches/{bid}/handoff", headers=pro, data=dict(stage="processed", weight_kg=98, location="A"), files=dict(photo=img("roots")))
    r = c.post(f"/api/batches/{bid}/handoff", headers=tra, data=dict(stage="traded", weight_kg=97, location="B"), files=dict(photo=img("roots"))).json()
    assert "OUT_OF_ORDER" in {f["code"] for f in r["flags"]}


def test_database_tampering_detected(actors):
    col, tra, _ = actors
    bid = new_batch(col)
    c.post(f"/api/batches/{bid}/handoff", headers=tra, data=dict(stage="traded", weight_kg=97, location="M"), files=dict(photo=img("roots")))
    db = SessionLocal()
    e = db.query(Handoff).filter_by(batch_id=bid, seq=1).first()
    e.weight_kg = 50
    db.commit()
    db.close()
    t = c.get(f"/api/batches/{bid}/trace").json()
    assert t["verdict"] == "TAMPERED" and "modified" in t["chain_problems"][0]


def test_photo_replacement_detected(actors):
    col, tra, _ = actors
    bid = new_batch(col)
    db = SessionLocal()
    e = db.query(Handoff).filter_by(batch_id=bid, seq=0).first()
    buf = io.BytesIO()
    Image.new("RGB", (50, 50), "red").save(buf, "JPEG")
    e.photo_data = buf.getvalue()          # someone swaps the stored photo
    db.commit()
    db.close()
    assert c.get(f"/api/batches/{bid}/trace").json()["verdict"] == "TAMPERED"


def test_bad_inputs(actors):
    col, tra, _ = actors
    bid = new_batch(col)
    assert c.post(f"/api/batches/{bid}/handoff", headers=tra, data=dict(stage="t", weight_kg=5, location="x"),
                  files=dict(photo=("a.txt", io.BytesIO(b"not an image"), "text/plain"))).status_code == 400
    assert c.post("/api/batches/NOPE/handoff", headers=tra, data=dict(stage="t", weight_kg=5, location="x"),
                  files=dict(photo=img("roots"))).status_code == 404
    assert c.get("/api/batches/NOPE/trace").status_code == 404
    assert c.post(f"/api/batches/{bid}/handoff", data=dict(stage="t", weight_kg=5, location="x"),
                  files=dict(photo=img("roots"))).status_code == 401


def test_login_is_case_and_space_insensitive_and_repeatable():
    c.post("/api/auth/register", data=dict(name="Rohan", username="Rohan", password="secret1", role="trader"))
    for u in ["rohan", "ROHAN", " rohan ", "Rohan"]:      # log out / log in again, many times
        r = c.post("/api/auth/login", data=dict(username=u, password="secret1"))
        assert r.status_code == 200, (u, r.text)
        h = {"Authorization": "Bearer " + r.json()["access_token"]}
        assert c.get("/api/batches", headers=h).status_code == 200
    assert c.post("/api/auth/register", data=dict(name="x", username="ROHAN", password="secret1", role="trader")).status_code == 409
    assert c.post("/api/auth/login", data=dict(username="rohan", password="wrong")).status_code == 401


def test_photo_served_and_link_endpoint(actors):
    bid = new_batch(actors[0])
    p = c.get(f"/api/batches/{bid}/photo/0")
    assert p.status_code == 200 and p.headers["content-type"] == "image/jpeg" and p.content[:2] == b"\xff\xd8"
    assert c.get(f"/api/batches/{bid}/link").json()["trace_url"].endswith(f"/trace/{bid}")


def test_database_url_normalised_for_hosts():
    import importlib
    from app import config
    for given in ["postgres://u:p@h/db", "postgresql://u:p@h/db"]:
        os.environ["DB_URL"] = given
        importlib.reload(config)
        assert config.DB_URL == "postgresql+psycopg2://u:p@h/db"
    os.environ["DB_URL"] = f"sqlite:///{_tmp}/test.db"
    importlib.reload(config)


def test_public_url_autodetected(monkeypatch):
    import importlib
    from app import config
    monkeypatch.delenv("FRONTEND_URL", raising=False)
    monkeypatch.setenv("CODESPACE_NAME", "abc")
    monkeypatch.setenv("GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN", "app.github.dev")
    importlib.reload(config)
    assert config.FRONTEND_URL == "https://abc-8000.app.github.dev"
    monkeypatch.delenv("CODESPACE_NAME")
    monkeypatch.setenv("RENDER_EXTERNAL_URL", "https://x.onrender.com/")
    importlib.reload(config)
    assert config.FRONTEND_URL == "https://x.onrender.com"
    importlib.reload(config)
