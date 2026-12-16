from pvyield.economics import Economics, Payback, payback
from pvyield.pvgis import PVGISError, SystemSpec, fetch
from pvyield.results import MonthlyYield, YieldEstimate, parse

__version__ = "0.1.0"


def estimate(spec: SystemSpec, session=None) -> YieldEstimate:
    return parse(fetch(spec, session=session))


__all__ = [
    "Economics",
    "MonthlyYield",
    "PVGISError",
    "Payback",
    "SystemSpec",
    "YieldEstimate",
    "estimate",
    "fetch",
    "parse",
    "payback",
]
