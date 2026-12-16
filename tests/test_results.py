import pytest

from pvyield import parse


def test_parse_fixed(fixed_data):
    r = parse(fixed_data)
    assert (r.lat, r.lon, r.elevation_m) == (39.93, 32.86, 867)
    assert (r.tilt, r.azimuth, r.optimal) == (30, 0, False)
    assert r.mounting == "free-standing"
    assert r.radiation_db == "PVGIS-SARAH3"
    assert len(r.monthly) == 12
    assert r.monthly[0].name == "Jan"
    assert r.annual_kwh == pytest.approx(14721.28)
    assert r.annual_irradiation_kwh_m2 == pytest.approx(1881.5)
    assert r.total_loss_pct == pytest.approx(21.76)


def test_monthly_sum_matches_annual(fixed_data):
    r = parse(fixed_data)
    assert sum(m.energy_kwh for m in r.monthly) == pytest.approx(r.annual_kwh, rel=1e-3)


def test_derived_metrics(fixed_data):
    r = parse(fixed_data)
    assert r.specific_yield == pytest.approx(1472.128)
    assert r.performance_ratio == pytest.approx(14721.28 / 18815)
    assert r.best_month.name in {"Jun", "Jul", "Aug"}
    assert r.worst_month.name in {"Dec", "Jan"}


def test_parse_optimal(optimal_data):
    r = parse(optimal_data)
    assert r.optimal
    assert r.tilt == 33
    assert r.azimuth == -5


def test_to_dict_round_numbers(fixed_data):
    d = parse(fixed_data).to_dict()
    assert d["specific_yield_kwh_kwp"] == 1472.1
    assert d["performance_ratio"] == 0.782
    assert len(d["monthly"]) == 12


def test_parse_rejects_garbage():
    with pytest.raises(ValueError, match="unexpected PVGIS response"):
        parse({"inputs": {}})
