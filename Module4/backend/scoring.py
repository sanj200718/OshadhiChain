"""
Scoring rules for the Ashwagandha suitability prototype. Pure Python.

Reference bands come from TNAU guidance (pH 7.5 to 8.0, 20 to 35 C,
500 to 750 mm rain for a rainfed crop, sandy loam with good drainage).
The curves, weights and texture scores are prototype design choices and
have not been calibrated against field yields.
"""

MONTH_NAMES = ["January", "February", "March", "April", "May", "June", "July",
               "August", "September", "October", "November", "December"]

# Weights for the factors that count. If an input is missing the remaining
# weights are scaled up so they still add to 100%.
WEIGHTS = {"soil_ph": 0.25, "rainfall": 0.30, "temperature": 0.20, "soil_texture": 0.25}

# USDA texture classes. Sandy loam and light soils are preferred (TNAU);
# heavy clays are scored low mainly because they drain slowly. Sources
# differ on black cotton soils, so the low scores are deliberately mild.
TEXTURE_SCORES = {
    "sandy loam": 100, "loamy sand": 85, "loam": 85, "sandy clay loam": 70,
    "silt loam": 65, "sand": 55, "clay loam": 55, "silt": 50,
    "silty clay loam": 45, "sandy clay": 40, "silty clay": 35, "clay": 30,
}

_HEAVY = {"clay", "silty clay", "sandy clay"}
_FINE = {"clay loam", "silty clay loam", "silt loam", "silt", "sandy clay loam"}


def clamp_score(score):
    return round(max(0.0, min(100.0, score)), 1)


def soil_ph_score(value):
    """Preferred pH 7.5 to 8.0 (TNAU). The taper outside it is a prototype rule."""
    if 7.5 <= value <= 8.0:
        return 100.0
    if 6.5 <= value < 7.5:
        return clamp_score(60 + (value - 6.5) * 40)
    if 8.0 < value <= 8.5:
        return clamp_score(100 - (value - 8.0) * 80)
    if value < 6.5:
        return clamp_score(60 - (6.5 - value) * 30)
    return clamp_score(60 - (value - 8.5) * 30)


def rainfall_score(value):
    """Rain over the crop season. 500 to 750 mm is the TNAU band for a rainfed crop."""
    if 500 <= value <= 750:
        return 100.0
    if value < 500:
        return clamp_score((value / 500) * 100)
    if value <= 1500:
        return clamp_score(100 - ((value - 750) / 750) * 60)
    return clamp_score(40 - ((value - 1500) / 1000) * 40)


def temperature_score(value):
    """Mean temperature over the crop season. 20 to 35 C is preferred (TNAU)."""
    if 20 <= value <= 35:
        return 100.0
    if 10 <= value < 20:
        return clamp_score(50 + (value - 10) * 5)
    if 35 < value <= 38:
        return clamp_score(100 - (value - 35) * 5)
    if value < 10:
        return clamp_score(max(0, 50 - (10 - value) * 5))
    return clamp_score(max(0, 85 - (value - 38) * 15))


def moisture_context_score(value):
    """Display only. Not an established Ashwagandha requirement."""
    if 10 <= value <= 35:
        return 100.0
    if value < 10:
        return clamp_score(value * 10)
    return clamp_score(100 - (value - 35) * 3)


def ndvi_context_score(value):
    """Display only. NDVI is not a crop-specific soil threshold."""
    if 0.2 <= value <= 0.7:
        return 100.0
    if value < 0.2:
        return clamp_score(max(0, (value + 1) / 1.2 * 100))
    return clamp_score(max(0, 100 - (value - 0.7) * 200))


def usda_texture(sand, clay):
    """USDA texture class from sand and clay percentages (silt is the remainder)."""
    silt = 100 - sand - clay
    if clay >= 35 and sand > 45:
        return "sandy clay"
    if clay >= 40:
        return "silty clay" if silt >= 40 else "clay"
    if 27 <= clay < 40:
        if sand <= 20:
            return "silty clay loam"
        if sand <= 45:
            return "clay loam"
    if 20 <= clay < 35 and silt < 28 and sand > 45:
        return "sandy clay loam"
    if silt >= 80 and clay < 12:
        return "silt"
    if (silt >= 50 and 12 <= clay < 27) or (50 <= silt < 80 and clay < 12):
        return "silt loam"
    if 7 <= clay < 27 and 28 <= silt < 50 and sand <= 52:
        return "loam"
    if silt + 1.5 * clay < 15:
        return "sand"
    if silt + 2 * clay < 30:
        return "loamy sand"
    if (7 <= clay < 20 and sand > 52) or (clay < 7 and silt < 50):
        return "sandy loam"
    return "loam"


def drainage_risk(texture, slope_deg):
    """
    A rough waterlogging indicator from texture and slope. A heuristic for
    context, not a hydrological model.
    """
    points = 0
    reasons = []
    if texture in _HEAVY:
        points += 2
        reasons.append("heavy texture drains slowly")
    elif texture in _FINE:
        points += 1
        reasons.append("fine-textured soil can drain slowly")
    if slope_deg is not None and slope_deg < 1:
        points += 1
        reasons.append("very flat ground lets water stand")
    level = "Higher" if points >= 3 else "Moderate" if points == 2 else "Lower"
    reason = "; ".join(reasons).capitalize() + "." if reasons else "Light soil on sloping or gently sloping ground."
    return {"level": level, "reason": reason}


def season_label(sowing_month):
    end = (sowing_month - 1 + 5) % 12
    return f"{MONTH_NAMES[sowing_month - 1]} to {MONTH_NAMES[end]}"


def analyze(d, weights=None):
    """d is a dict of validated inputs. Returns the report the frontend shows.

    `weights` replaces the default weights; the validation script uses it for sensitivity checks.
    """
    scores = {
        "soil_ph": soil_ph_score(d["soil_ph"]),
        "rainfall": rainfall_score(d["season_rainfall_mm"]),
        "temperature": temperature_score(d["season_temp_c"]),
        "soil_texture": TEXTURE_SCORES[d["soil_texture"]] if d.get("soil_texture") else None,
        "soil_moisture": None if d.get("soil_moisture_pct") is None else moisture_context_score(d["soil_moisture_pct"]),
        "vegetation_index": None if d.get("ndvi") is None else ndvi_context_score(d["ndvi"]),
    }

    used = {name: weight for name, weight in (weights or WEIGHTS).items() if scores[name] is not None}
    total = sum(used.values())
    effective = {name: round(weight / total, 4) for name, weight in used.items()}
    overall = round(sum(scores[name] * weight for name, weight in effective.items()), 1)
    category = "High" if overall >= 80 else "Moderate" if overall >= 60 else "Low"

    season = season_label(d["sowing_month"])
    explanations = {
        "soil_ph": (
            "Preferred band: pH 7.5 to 8.0 (TNAU). If this value came from the soil "
            "map, it is a modelled estimate at 10 cm depth, not a current lab test."
        ),
        "rainfall": (
            f"Rain over the crop season ({season}). Reference: 500 to 750 mm for a "
            "rainfed crop (TNAU). The crop prefers a relatively dry season, so when "
            "the rain falls matters as well as the total."
        ),
        "temperature": (
            f"Mean temperature over the crop season ({season}). Preferred: 20 to "
            "35 °C (TNAU). The crop tolerates about 10 to 38 °C."
        ),
        "soil_texture": (
            "Sandy loam or light soil with good drainage is preferred (TNAU). Texture "
            "here is a modelled estimate at 10 cm depth. Scores for other classes are "
            "prototype choices."
        ),
        "soil_moisture": (
            "Context only. SMAP measures regional surface moisture at coarse "
            "resolution; it is not an Ashwagandha root-zone requirement."
        ),
        "vegetation_index": (
            "Context only. NDVI describes vegetation greenness and does not "
            "independently measure soil quality or suitability."
        ),
        "organic_carbon": "Context only. Modelled soil organic carbon at 10 cm depth, in g/kg.",
        "elevation": "Context only. TNAU: grows from sea level up to about 1500 m, and better at 600 to 1200 m.",
        "slope": "Context only. Very flat land can hold water; steep land can erode.",
    }

    drainage = None
    if d.get("soil_texture"):
        drainage = drainage_risk(d["soil_texture"], d.get("slope_deg"))

    return {
        "location": d["location"],
        "coordinates": {"latitude": d["latitude"], "longitude": d["longitude"]},
        "herb": "Ashwagandha",
        "prototype_score": overall,
        "category": category,
        "parameter_scores": scores,
        "parameter_explanations": explanations,
        "context": {"drainage": drainage},
        "season": {"sowing_month": d["sowing_month"], "label": season},
        "scoring_method": {
            "core_parameters": list(used),
            "factors_missing": [name for name in WEIGHTS if name not in used],
            "context_only_parameters": ["soil_moisture", "vegetation_index", "organic_carbon", "elevation", "slope"],
            "weights": effective,
            "reference_basis": (
                "Reference bands follow Tamil Nadu Agricultural University guidance for "
                "Ashwagandha. Curves, weights and texture scores are prototype design "
                "choices that have not been calibrated against field yields."
            ),
        },
        "warning": (
            "Preliminary screening prototype only; not a validated or field-calibrated "
            "prediction. Rainfall and temperature describe a wide area, and soil pH and "
            "texture are modelled estimates. Confirm soil pH, texture and drainage with "
            "a laboratory soil test and local agronomic advice."
        ),
    }
