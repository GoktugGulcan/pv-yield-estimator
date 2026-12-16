# pv-yield-estimator

[![CI](https://github.com/GoktugGulcan/pv-yield-estimator/actions/workflows/ci.yml/badge.svg)](https://github.com/GoktugGulcan/pv-yield-estimator/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-blue)
![License](https://img.shields.io/badge/license-MIT-green)

How much will a solar system produce, month by month, and when does it pay for itself?

`pvyield` asks the EU Joint Research Centre's [PVGIS](https://joint-research-centre.ec.europa.eu/photovoltaic-geographical-information-system-pvgis_en)
service for an estimate at any location (19 years of satellite irradiance data), then adds
the numbers installers and investors actually look at: specific yield, performance ratio
and a simple payback calculation with degradation and electricity price increases.

It comes as a command line tool, a Python library and a Streamlit web app.

![Streamlit app](docs/screenshot.jpg)

## Install

```bash
git clone https://github.com/GoktugGulcan/pv-yield-estimator.git
cd pv-yield-estimator
pip install ".[app]"     # or just `pip install .` for the CLI and library
```

## Web app

```bash
streamlit run app.py
```

Pick a location, system size, tilt and azimuth (or let PVGIS find the optimal angles),
and enter your electricity price and installation cost.

## Command line

```console
$ pvyield --lat 39.93 --lon 32.86 --kwp 10 --tilt 30 --price 3.5 --cost 25000
Location   39.930, 32.860 (867 m), data: PVGIS-SARAH3
System     10 kWp, tilt 30°, azimuth 0° (S), free-standing

Month      kWh
Jan        692  ███████████████
Feb        873  ██████████████████
Mar      1,154  ████████████████████████
Apr      1,327  ████████████████████████████
May      1,440  ██████████████████████████████
Jun      1,480  ███████████████████████████████
Jul      1,704  ████████████████████████████████████
Aug      1,667  ███████████████████████████████████
Sep      1,473  ███████████████████████████████
Oct      1,213  ██████████████████████████
Nov        976  █████████████████████
Dec        722  ███████████████

Annual production       14,721 kWh  (±461 year to year)
Specific yield           1,472 kWh/kWp
Performance ratio         0.78
Plane irradiation        1,882 kWh/m²
Total losses              21.8 %

Investment               250,000 TRY
First-year savings        51,524 TRY
25-year savings        1,213,708 TRY
Payback                    4.9 years
ROI                            385 %
```

| option | default | |
|---|---|---|
| `--lat`, `--lon`, `--kwp` | required | location and installed peak power |
| `--tilt`, `--azimuth` | 30, 0 | azimuth: 0 = south, -90 = east, 90 = west |
| `--optimal` | off | let PVGIS choose tilt and azimuth |
| `--roof` | off | roof-mounted, less ventilation, slightly lower yield |
| `--loss` | 14 | cabling, inverter, soiling etc., % |
| `--price`, `--cost` | | electricity price per kWh, installed cost per kWp |
| `--currency` | TRY | label only |
| `--degradation` | 0.5 | module degradation, % per year |
| `--escalation` | 0 | electricity price increase, % per year |
| `--years` | 25 | analysis period |
| `--json` | | machine-readable output |
| `--csv FILE` | | write the monthly table to CSV |

## Library

```python
from pvyield import Economics, SystemSpec, estimate, payback

result = estimate(SystemSpec(lat=37.87, lon=32.48, peak_kw=50, optimal=True))
print(result.annual_kwh, result.specific_yield, result.tilt)

pb = payback(result.annual_kwh, result.peak_kw, Economics(price_per_kwh=3.5, cost_per_kwp=22_000))
print(pb.payback_years)
```

## Metrics

| metric | meaning |
|---|---|
| specific yield | annual kWh per installed kWp; lets you compare sites regardless of size |
| performance ratio | actual output / theoretical output from plane-of-array irradiation; 0.75-0.85 is typical |
| ± year to year | standard deviation of annual production over the PVGIS data period |

Payback adds up each year's savings, with production reduced by `--degradation` and the
electricity price raised by `--escalation` every year, and interpolates the year in which
they cover the investment. Financing, taxes, maintenance and inverter replacement are not
included.

## Development

```bash
pip install -e ".[dev,app]"
pytest               # offline, uses recorded PVGIS responses
pytest -m network    # one test against the live API
ruff check . && ruff format --check .
```

## Data

Production estimates come from [PVGIS](https://re.jrc.ec.europa.eu/pvg_tools/en/) by the
European Commission Joint Research Centre. PVGIS is free to use; please cite it if you
publish results.

## License

[MIT](LICENSE)
