"""
Fetch values for each reference site, then score them under several weight sets.

    cd backend
    python scripts/validate_sites.py            # fetch (needs Earth Engine) then report
    python scripts/validate_sites.py --offline  # re-score the saved values only

Writes validation/validation_values.csv and validation/validation_report.md.
Sites already fetched are reused unless you pass --refresh.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
import validation  # noqa: E402


def fetch_missing(sites, values, refresh):
    import gee  # imported here so --offline works without Earth Engine

    gee.init_earth_engine()
    done = {row["name"]: row for row in values}
    for site in sites:
        if site["name"] in done and not refresh:
            continue
        lat, lng, month = float(site["latitude"]), float(site["longitude"]), int(site["sowing_month"])
        print(f"Fetching {site['name']} ...", flush=True)
        try:
            climate = gee.climate(lat, lng, month)
            soil = gee.soil(lat, lng, None)
        except Exception as exc:
            print(f"  skipped: {exc}")
            continue
        done[site["name"]] = {
            **site,
            "season_rainfall_mm": climate["season_rainfall_mm"],
            "season_temp_c": climate["season_temp_c"],
            "soil_ph": soil["soil_ph"],
            "soil_texture": soil["texture_class"],
        }
    return [done[s["name"]] for s in sites if s["name"] in done]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--offline", action="store_true", help="use saved values, no Earth Engine")
    parser.add_argument("--refresh", action="store_true", help="fetch every site again")
    args = parser.parse_args()

    sites_path, values_path, report_path = validation.default_paths()
    sites = validation.read_rows(sites_path)
    values = validation.read_rows(values_path) if values_path.exists() else []

    if not args.offline:
        values = fetch_missing(sites, values, args.refresh)
        validation.write_rows(values_path, values)

    report = validation.markdown(values)
    report_path.write_text(report, encoding="utf-8")
    print(report)
    print(f"Saved {report_path}")


if __name__ == "__main__":
    main()
