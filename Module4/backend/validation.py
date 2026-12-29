"""
Sanity-check the scoring rules against reference sites. Pure Python.

This is a plausibility check, not a calibration. A handful of sites cannot prove
the model is right; it can only show whether the ranking is sensible and whether
it holds up when the weights change.
"""
import csv
from pathlib import Path

import scoring

WEIGHT_SETS = {
    "Base weights": scoring.WEIGHTS,
    "Equal weights": {"soil_ph": 0.25, "rainfall": 0.25, "temperature": 0.25, "soil_texture": 0.25},
    "Climate-heavy": {"soil_ph": 0.15, "rainfall": 0.40, "temperature": 0.30, "soil_texture": 0.15},
    "Soil-heavy": {"soil_ph": 0.35, "rainfall": 0.20, "temperature": 0.15, "soil_texture": 0.30},
    "Without texture": {"soil_ph": 0.35, "rainfall": 0.40, "temperature": 0.25},
}

VALUE_FIELDS = ["name", "group", "latitude", "longitude", "sowing_month",
                "season_rainfall_mm", "season_temp_c", "soil_ph", "soil_texture", "note"]


def read_rows(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_rows(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=VALUE_FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def score_row(row, weights=None):
    return scoring.analyze({
        "location": row["name"],
        "latitude": float(row["latitude"]),
        "longitude": float(row["longitude"]),
        "soil_ph": float(row["soil_ph"]),
        "season_rainfall_mm": float(row["season_rainfall_mm"]),
        "season_temp_c": float(row["season_temp_c"]),
        "soil_texture": row.get("soil_texture") or None,
        "sowing_month": int(row["sowing_month"]),
    }, weights)["prototype_score"]


def auc(high, low):
    """Chance that a random 'grown' site outscores a random 'unsuitable' one (ties count half)."""
    pairs = [(h, l) for h in high for l in low]
    return sum(1.0 if h > l else 0.5 if h == l else 0.0 for h, l in pairs) / len(pairs)


def evaluate(rows):
    grown = [r for r in rows if r["group"] == "grown"]
    other = [r for r in rows if r["group"] != "grown"]
    if not grown or not other:
        raise ValueError("Need at least one 'grown' site and one 'expected_unsuitable' site.")

    results = {}
    for label, weights in WEIGHT_SETS.items():
        g = [score_row(r, weights) for r in grown]
        o = [score_row(r, weights) for r in other]
        results[label] = {
            "grown_mean": round(sum(g) / len(g), 1),
            "other_mean": round(sum(o) / len(o), 1),
            "lowest_grown": min(g),
            "highest_other": max(o),
            "separates": min(g) > max(o),
            "auc": round(auc(g, o), 2),
        }
    return results


def markdown(rows):
    results = evaluate(rows)
    lines = ["# Scoring sanity check", "",
             f"{len(rows)} reference sites. 'Grown' sites are widely reported Ashwagandha areas; "
             "'expected unsuitable' sites are places expected to be a poor fit on climate or terrain grounds. "
             "Both labels are judgments, not yield records.", "",
             "## Site scores (base weights)", "", "| Site | Group | Score | Rain (mm) | Temp (C) | pH | Texture |", "|---|---|---|---|---|---|---|"]
    for row in sorted(rows, key=lambda r: -score_row(r)):
        lines.append(f"| {row['name']} | {row['group']} | {score_row(row)} | {row['season_rainfall_mm']} | "
                     f"{row['season_temp_c']} | {row['soil_ph']} | {row.get('soil_texture') or ''} |")
    lines += ["", "## Does the ranking hold when weights change?", "",
              "| Weights | Mean, grown | Mean, unsuitable | Lowest grown | Highest unsuitable | Fully separated | AUC |",
              "|---|---|---|---|---|---|---|"]
    for label, r in results.items():
        lines.append(f"| {label} | {r['grown_mean']} | {r['other_mean']} | {r['lowest_grown']} | "
                     f"{r['highest_other']} | {'yes' if r['separates'] else 'no'} | {r['auc']} |")
    lines += ["", "AUC is the chance that a random grown site outscores a random unsuitable one "
              "(1.0 is perfect, 0.5 is no better than chance).", "",
              "## How far to trust this", "",
              "- With this few sites the result is a plausibility check, not proof of accuracy.",
              "- Scores near the cut-offs (60 and 80) matter more than the average difference.",
              "- To calibrate properly, add many districts with real cultivation or yield records "
              "(for example from state agriculture departments or the National Medicinal Plants Board).",
              "- Files: edit `validation/reference_sites.csv`, then re-run the script."]
    return "\n".join(lines) + "\n"


def default_paths():
    folder = Path(__file__).parent / "validation"
    return folder / "reference_sites.csv", folder / "validation_values.csv", folder / "validation_report.md"
