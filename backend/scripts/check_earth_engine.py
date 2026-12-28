"""
Smoke test for every Earth Engine lookup. Run it once on your own machine
after `earthengine authenticate`:

    cd backend && python scripts/check_earth_engine.py [latitude longitude]

It prints each result so you can see the real values and any error.
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
import gee  # noqa: E402

lat, lng = (float(v) for v in sys.argv[1:3]) if len(sys.argv) >= 3 else (12.9165, 79.1325)
plot = ((lng - 0.001, lat - 0.001), (lng + 0.001, lat - 0.001), (lng + 0.001, lat + 0.001), (lng - 0.001, lat + 0.001))

gee.init_earth_engine()
checks = [
    ("climate (Aug sowing)", lambda: gee.climate(lat, lng, 8)),
    ("soil (point)", lambda: gee.soil(lat, lng, None)),
    ("soil (drawn plot)", lambda: gee.soil(lat, lng, plot)),
    ("terrain", lambda: gee.terrain(lat, lng, None)),
    ("ndvi (drawn plot)", lambda: gee.ndvi(lat, lng, plot)),
    ("soil moisture", lambda: gee.soil_moisture(lat, lng, 2025)),
]
for name, run in checks:
    started = time.time()
    try:
        result = run()
        result = {k: v for k, v in result.items() if k not in ("monthly", "seasons", "warning", "status")}
        print(f"OK   {name} ({time.time() - started:.1f}s): {result}")
    except Exception as exc:  # show everything, this is a diagnostic
        print(f"FAIL {name} ({time.time() - started:.1f}s): {type(exc).__name__}: {exc}")
