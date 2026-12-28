"""Crop-season summaries from monthly rainfall and temperature. Pure Python."""

SEASON_LENGTH = 6  # months; Ashwagandha is ready 150 to 170 days after sowing (TNAU)


def season_keys(start_year, sowing_month, length=SEASON_LENGTH):
    """(year, month) pairs for one season, which may run into the next year."""
    keys = []
    for step in range(length):
        index = sowing_month - 1 + step
        keys.append((start_year + index // 12, index % 12 + 1))
    return keys


def _mean(values):
    return sum(values) / len(values)


def summarise(rain, temp, sowing_month, first_year, last_year):
    """
    rain / temp map (year, month) -> mm / degrees C.
    Averages every complete season that starts between first_year and last_year.
    """
    seasons = []
    for year in range(first_year, last_year + 1):
        keys = season_keys(year, sowing_month)
        if all(k in rain and k in temp for k in keys):
            seasons.append({
                "start_year": year,
                "rainfall_mm": round(sum(rain[k] for k in keys), 1),
                "temp_c": round(_mean([temp[k] for k in keys]), 2),
                "final_months_rain_mm": round(sum(rain[k] for k in keys[-2:]), 1),
            })
    if not seasons:
        raise ValueError("No complete crop season is available in the data window.")

    rains = [s["rainfall_mm"] for s in seasons]
    temps = [s["temp_c"] for s in seasons]

    monthly = []
    for month in range(1, 13):
        r = [v for (y, m), v in rain.items() if m == month]
        t = [v for (y, m), v in temp.items() if m == month]
        monthly.append({
            "month": month,
            "rainfall_mm": round(_mean(r), 1) if r else None,
            "temp_c": round(_mean(t), 2) if t else None,
        })

    return {
        "sowing_month": sowing_month,
        "season_months": [m for _, m in season_keys(0, sowing_month)],
        "season_rainfall_mm": round(_mean(rains), 1),
        "season_rainfall_range": [min(rains), max(rains)],
        "season_temp_c": round(_mean(temps), 2),
        "season_temp_range": [min(temps), max(temps)],
        "final_months_rain_mm": round(_mean([s["final_months_rain_mm"] for s in seasons]), 1),
        "seasons": seasons,
        "monthly": monthly,
    }
