from backend.app import looksmax


def measurements(right=5.0, left=5.0):
    return {"angles_deg": {"right_canthal_tilt": right, "left_canthal_tilt": left}}


def fake_presets(count):
    return {
        f"m{i}": {
            "label": f"metric {i}",
            "get": lambda m: 5.0,
            "cutoffs": [0, 1, 2, 3, 4],
        }
        for i in range(count)
    }


def test_one_real_metric_gives_no_tier():
    result = looksmax.evaluate(measurements())

    assert result["tier"] is None
    assert result["metrics_used"] == 1
    assert "Insufficient" in result["message"]


def test_enough_metrics_give_a_tier():
    result = looksmax.evaluate({}, presets=fake_presets(4))

    assert result["tier"] == "Chad"  # value 5 is above every cutoff
    assert result["metrics_used"] == 4


def test_three_metrics_are_not_enough():
    assert looksmax.evaluate({}, presets=fake_presets(3))["tier"] is None


def test_missing_metric_is_left_out_not_scored_poor():
    result = looksmax.evaluate({"angles_deg": {}})

    assert result["metrics"] == []
    assert result["metrics_used"] == 0


def test_tier_boundaries():
    cutoffs = [0, 1, 2, 3, 4]

    assert looksmax._tier_index(-5, cutoffs) == 0
    assert looksmax._tier_index(0, cutoffs) == 1
    assert looksmax._tier_index(3.9, cutoffs) == 4
    assert looksmax._tier_index(4, cutoffs) == 5
    assert looksmax.TIERS[5] == "Chad"


def test_placeholder_ranges_are_flagged():
    result = looksmax.evaluate(measurements())

    assert result["metrics"][0]["placeholder_range"] is True


def duplicate_presets():
    same = {"label": "x", "get": lambda m: 5.0, "cutoffs": [0, 1, 2, 3, 4]}
    return {"alar_base_width": dict(same), "nasal_width": dict(same)}


def test_the_same_value_under_two_names_counts_once():
    result = looksmax.evaluate({}, presets=duplicate_presets(), min_metrics=2)

    assert result["metrics_used"] == 1
    assert result["tier"] is None
    assert "Insufficient" in result["message"]


def test_a_real_second_metric_still_meets_the_minimum():
    presets = duplicate_presets()
    presets["mean_canthal_tilt"] = {"label": "y", "get": lambda m: 5.0, "cutoffs": [0, 1, 2, 3, 4]}

    result = looksmax.evaluate({}, presets=presets, min_metrics=2)

    assert result["metrics_used"] == 2
    assert result["tier"] == "Chad"
