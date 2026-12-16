import csv
import json

import pytest

from pvyield import PVGISError, cli
from pvyield.cli import direction, main

BASE = ["--lat", "39.93", "--lon", "32.86", "--kwp", "10"]


@pytest.fixture(autouse=True)
def fake_pvgis(monkeypatch, fixed_data):
    calls = []

    def fake_fetch(spec):
        calls.append(spec)
        return fixed_data

    monkeypatch.setattr(cli, "fetch", fake_fetch)
    return calls


def test_text_output(capsys):
    assert main(BASE) == 0
    out = capsys.readouterr().out
    assert "Jul" in out
    assert "14,721 kWh" in out
    assert "Performance ratio" in out
    assert "Payback" not in out


def test_spec_built_from_args(fake_pvgis):
    main([*BASE, "--tilt", "20", "--azimuth", "-45", "--roof", "--loss", "10"])
    spec = fake_pvgis[0]
    assert (spec.tilt, spec.azimuth, spec.mounting, spec.loss_pct) == (20, -45, "roof", 10)


def test_economics(capsys):
    assert main([*BASE, "--price", "3.5", "--cost", "25000", "--currency", "TRY"]) == 0
    out = capsys.readouterr().out
    assert "250,000 TRY" in out
    assert "Payback" in out


def test_price_without_cost_is_rejected():
    with pytest.raises(SystemExit):
        main([*BASE, "--price", "3.5"])


def test_json(capsys):
    main([*BASE, "--json", "--price", "3.5", "--cost", "25000"])
    data = json.loads(capsys.readouterr().out)
    assert data["annual_kwh"] == pytest.approx(14721.28)
    assert data["economics"]["investment"] == 250_000


def test_csv(tmp_path, capsys):
    path = tmp_path / "out.csv"
    main([*BASE, "--csv", str(path)])
    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    assert len(rows) == 12
    assert rows[0]["month"] == "1"


def test_pvgis_error(monkeypatch, capsys):
    def boom(spec):
        raise PVGISError("Location over the sea")

    monkeypatch.setattr(cli, "fetch", boom)
    assert main(BASE) == 1
    assert "over the sea" in capsys.readouterr().err


@pytest.mark.parametrize(
    "azimuth, expected", [(0, "S"), (-90, "E"), (90, "W"), (180, "N"), (-45, "SE"), (-180, "N")]
)
def test_direction(azimuth, expected):
    assert direction(azimuth) == expected
