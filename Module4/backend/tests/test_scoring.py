import pytest

import scoring
import seasons
from geometry import area_ha, parse_polygon


def test_texture_classes_match_usda_triangle():
    cases = {
        (65, 10): "sandy loam", (90, 5): "sand", (85, 8): "loamy sand", (40, 20): "loam",
        (20, 50): "clay", (10, 45): "silty clay", (30, 30): "clay loam", (10, 30): "silty clay loam",
        (60, 25): "sandy clay loam",
        (15, 5): "silt", (20, 15): "silt loam", (55, 40): "sandy clay",
    }
    for (sand, clay), expected in cases.items():
        assert scoring.usda_texture(sand, clay) == expected, (sand, clay)


def test_every_texture_class_has_a_score():
    assert set(scoring.TEXTURE_SCORES) >= {"sandy loam", "clay", "sand", "loam", "silt"}


def test_drainage_flags_flat_heavy_soil():
    assert scoring.drainage_risk("clay", 0.4)["level"] == "Higher"
    assert scoring.drainage_risk("sandy loam", 5)["level"] == "Lower"
    assert scoring.drainage_risk("clay", None)["level"] == "Moderate"


BASE = {"location": "x", "latitude": 1, "longitude": 2, "soil_ph": 6.2, "season_rainfall_mm": 600,
        "season_temp_c": 28, "soil_texture": "sandy loam", "sowing_month": 8}


def test_weighted_score_with_all_four_factors():
    report = scoring.analyze(BASE)
    assert report["prototype_score"] == pytest.approx(87.8, abs=0.1)  # 0.25*51 + 0.30*100 + 0.20*100 + 0.25*100
    assert report["scoring_method"]["factors_missing"] == []


def test_missing_texture_rescales_weights():
    report = scoring.analyze({**BASE, "soil_texture": None})
    assert report["prototype_score"] == 83.7
    assert report["scoring_method"]["factors_missing"] == ["soil_texture"]
    assert sum(report["scoring_method"]["weights"].values()) == pytest.approx(1, abs=0.001)


def test_context_inputs_do_not_change_the_score():
    plain = scoring.analyze(BASE)["prototype_score"]
    extra = scoring.analyze({**BASE, "soil_moisture_pct": 5, "ndvi": 0.9, "slope_deg": 30})["prototype_score"]
    assert plain == extra


def test_category_thresholds():
    assert scoring.analyze({**BASE, "soil_ph": 7.8})["category"] == "High"
    assert scoring.analyze({**BASE, "soil_ph": 3, "season_rainfall_mm": 100})["category"] == "Low"


def test_season_label_wraps_the_year():
    assert scoring.season_label(8) == "August to January"
    assert scoring.season_label(1) == "January to June"


def test_season_keys_run_into_next_year():
    assert seasons.season_keys(2024, 10) == [(2024, 10), (2024, 11), (2024, 12), (2025, 1), (2025, 2), (2025, 3)]


def test_summarise_averages_complete_seasons_only():
    rain = {(y, m): 100.0 for y in (2023, 2024) for m in range(1, 13)}
    temp = {(y, m): 25.0 for y in (2023, 2024) for m in range(1, 13)}
    rain[(2024, 8)] = 400.0  # one wet month in the 2024 season
    result = seasons.summarise(rain, temp, 8, 2023, 2025)
    starts = [s["start_year"] for s in result["seasons"]]
    assert starts == [2023]  # 2024 season runs into 2025, which has no data
    assert result["season_rainfall_mm"] == 600.0
    assert result["season_months"] == [8, 9, 10, 11, 12, 1]
    assert len(result["monthly"]) == 12


def test_summarise_without_a_complete_season_fails():
    with pytest.raises(ValueError):
        seasons.summarise({(2024, 1): 1.0}, {(2024, 1): 20.0}, 8, 2024, 2024)


SQUARE = "79.000,12.000;79.001,12.000;79.001,12.001;79.000,12.001"


def test_polygon_area_of_a_100_metre_square_is_about_one_hectare():
    points = parse_polygon("79.0,12.0;79.000919,12.0;79.000919,12.000904;79.0,12.000904")
    assert area_ha(points) == pytest.approx(1.0, rel=0.03)


@pytest.mark.parametrize("bad", ["", "1,2;3,4", "a,b;c,d;e,f", "79,12;79,12;79,12", "200,12;79,12;79,13",
                                 "79,12;80,12;80,13;79,13"])
def test_bad_polygons_are_rejected(bad):
    with pytest.raises(ValueError):
        parse_polygon(bad)


def test_closing_point_is_dropped():
    assert len(parse_polygon(SQUARE + ";79.000,12.000")) == 4
