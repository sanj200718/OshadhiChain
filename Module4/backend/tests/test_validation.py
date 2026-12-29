import pytest

import validation


def row(name, group, rain, temp, ph, texture):
    return {"name": name, "group": group, "latitude": 20, "longitude": 75, "sowing_month": 8,
            "season_rainfall_mm": rain, "season_temp_c": temp, "soil_ph": ph, "soil_texture": texture}


ROWS = [
    row("Good A", "grown", 600, 27, 7.8, "sandy loam"),
    row("Good B", "grown", 650, 26, 7.6, "loamy sand"),
    row("Wet", "expected_unsuitable", 3000, 24, 5.0, "clay"),
    row("Cold", "expected_unsuitable", 200, 2, 7.8, "sand"),
]


def test_auc():
    assert validation.auc([90, 80], [10, 20]) == 1.0
    assert validation.auc([50], [50]) == 0.5
    assert validation.auc([10], [90]) == 0.0


def test_clear_cases_are_separated_under_every_weight_set():
    results = validation.evaluate(ROWS)
    assert set(results) == set(validation.WEIGHT_SETS)
    assert all(r["separates"] and r["auc"] == 1.0 for r in results.values())


def test_needs_both_groups():
    with pytest.raises(ValueError):
        validation.evaluate(ROWS[:2])


def test_report_lists_every_site_and_warns_about_sample_size():
    text = validation.markdown(ROWS)
    assert all(r["name"] in text for r in ROWS)
    assert "plausibility check" in text


def test_value_files_round_trip(tmp_path):
    path = tmp_path / "v.csv"
    validation.write_rows(path, ROWS)
    assert [r["name"] for r in validation.read_rows(path)] == ["Good A", "Good B", "Wet", "Cold"]


def test_reference_site_file_is_readable():
    sites = validation.read_rows(validation.default_paths()[0])
    assert {s["group"] for s in sites} == {"grown", "expected_unsuitable"}
    assert all(-90 <= float(s["latitude"]) <= 90 for s in sites)
