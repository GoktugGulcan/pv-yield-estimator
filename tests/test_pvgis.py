import pytest
import requests

from pvyield import PVGISError, SystemSpec, estimate, fetch
from pvyield.pvgis import API_URL

from .conftest import FakeResponse, FakeSession


def test_params_for_fixed_angles():
    spec = SystemSpec(lat=39.93, lon=32.86, peak_kw=10, tilt=25, azimuth=-90)
    assert spec.params() == {
        "lat": 39.93,
        "lon": 32.86,
        "peakpower": 10,
        "loss": 14.0,
        "mountingplace": "free",
        "outputformat": "json",
        "angle": 25,
        "aspect": -90,
    }


def test_params_for_optimal_angles():
    params = SystemSpec(lat=0, lon=0, peak_kw=1, optimal=True, mounting="roof").params()
    assert params["optimalangles"] == 1
    assert params["mountingplace"] == "building"
    assert "angle" not in params and "aspect" not in params


@pytest.mark.parametrize(
    "kwargs",
    [
        {"lat": 91},
        {"lon": -181},
        {"peak_kw": 0},
        {"loss_pct": 100},
        {"tilt": 95},
        {"azimuth": 200},
        {"mounting": "pole"},
    ],
)
def test_spec_validation(kwargs):
    base = {"lat": 39.9, "lon": 32.8, "peak_kw": 5}
    with pytest.raises(ValueError):
        SystemSpec(**{**base, **kwargs})


def test_fetch_sends_request(fixed_data):
    session = FakeSession(FakeResponse(fixed_data))
    spec = SystemSpec(lat=39.93, lon=32.86, peak_kw=10)
    assert fetch(spec, session=session) == fixed_data
    assert session.calls[0]["url"] == API_URL
    assert session.calls[0]["params"]["peakpower"] == 10


def test_fetch_reports_pvgis_message():
    body = {"message": "Location over the sea. Please, select another location", "status": 400}
    session = FakeSession(FakeResponse(body, status_code=400))
    with pytest.raises(PVGISError, match="over the sea"):
        fetch(SystemSpec(lat=0, lon=-30, peak_kw=1), session=session)


def test_fetch_non_json_error():
    session = FakeSession(FakeResponse(None, status_code=503))
    with pytest.raises(PVGISError, match="HTTP 503"):
        fetch(SystemSpec(lat=0, lon=0, peak_kw=1), session=session)


def test_fetch_network_error():
    session = FakeSession(requests.ConnectionError("boom"))
    with pytest.raises(PVGISError, match="could not reach"):
        fetch(SystemSpec(lat=0, lon=0, peak_kw=1), session=session)


def test_estimate_end_to_end(fixed_data):
    result = estimate(SystemSpec(39.93, 32.86, 10), session=FakeSession(FakeResponse(fixed_data)))
    assert result.annual_kwh == pytest.approx(14721.28)


@pytest.mark.network
def test_live_pvgis():
    result = estimate(SystemSpec(lat=39.93, lon=32.86, peak_kw=1))
    assert 1200 < result.specific_yield < 1800
