import pytest

from pvyield import Economics, payback


def test_simple_payback_without_degradation():
    econ = Economics(price_per_kwh=2, cost_per_kwp=10_000, degradation_pct=0)
    pb = payback(annual_kwh=10_000, peak_kw=10, econ=econ)
    assert pb.investment == 100_000
    assert pb.first_year_savings == 20_000
    assert pb.payback_years == pytest.approx(5.0)
    assert pb.lifetime_savings == pytest.approx(500_000)
    assert pb.roi_pct == pytest.approx(400)


def test_degradation_slows_payback():
    econ = Economics(price_per_kwh=2, cost_per_kwp=10_000, degradation_pct=2)
    pb = payback(10_000, 10, econ)
    assert pb.payback_years > 5
    assert pb.yearly_savings[1] == pytest.approx(19_600)


def test_price_escalation_speeds_payback():
    econ = Economics(
        price_per_kwh=2, cost_per_kwp=10_000, degradation_pct=0, price_escalation_pct=10
    )
    assert payback(10_000, 10, econ).payback_years < 5


def test_no_payback_within_lifetime():
    econ = Economics(price_per_kwh=0.1, cost_per_kwp=50_000, years=10)
    pb = payback(1_000, 1, econ)
    assert pb.payback_years is None
    assert pb.net_gain < 0
    assert len(pb.yearly_savings) == 10


@pytest.mark.parametrize(
    "kwargs",
    [
        {"price_per_kwh": 0},
        {"cost_per_kwp": -1},
        {"degradation_pct": 100},
        {"years": 0},
    ],
)
def test_validation(kwargs):
    base = {"price_per_kwh": 1, "cost_per_kwp": 1}
    with pytest.raises(ValueError):
        Economics(**{**base, **kwargs})
