from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import requests

API_URL = "https://re.jrc.ec.europa.eu/api/v5_3/PVcalc"
MOUNTING = {"free": "free", "roof": "building"}


class PVGISError(Exception):
    pass


@dataclass(frozen=True)
class SystemSpec:
    lat: float
    lon: float
    peak_kw: float
    loss_pct: float = 14.0
    tilt: float = 30.0
    azimuth: float = 0.0  # 0 = south, -90 = east, 90 = west
    mounting: str = "free"
    optimal: bool = False

    def __post_init__(self) -> None:
        if not -90 <= self.lat <= 90:
            raise ValueError("lat must be between -90 and 90")
        if not -180 <= self.lon <= 180:
            raise ValueError("lon must be between -180 and 180")
        if self.peak_kw <= 0:
            raise ValueError("peak_kw must be positive")
        if not 0 <= self.loss_pct < 100:
            raise ValueError("loss_pct must be between 0 and 100")
        if not 0 <= self.tilt <= 90:
            raise ValueError("tilt must be between 0 and 90")
        if not -180 <= self.azimuth <= 180:
            raise ValueError("azimuth must be between -180 and 180")
        if self.mounting not in MOUNTING:
            raise ValueError(f"mounting must be one of {', '.join(MOUNTING)}")

    def params(self) -> dict[str, Any]:
        params: dict[str, Any] = {
            "lat": self.lat,
            "lon": self.lon,
            "peakpower": self.peak_kw,
            "loss": self.loss_pct,
            "mountingplace": MOUNTING[self.mounting],
            "outputformat": "json",
        }
        if self.optimal:
            params["optimalangles"] = 1
        else:
            params["angle"] = self.tilt
            params["aspect"] = self.azimuth
        return params


def fetch(spec: SystemSpec, session: Any = None, timeout: float = 30) -> dict[str, Any]:
    http = session or requests
    try:
        resp = http.get(API_URL, params=spec.params(), timeout=timeout)
    except requests.RequestException as exc:
        raise PVGISError(f"could not reach PVGIS: {exc}") from exc

    try:
        data = resp.json()
    except ValueError:
        raise PVGISError(f"PVGIS returned HTTP {resp.status_code} without JSON") from None

    if resp.status_code != 200:
        raise PVGISError(data.get("message", f"PVGIS returned HTTP {resp.status_code}"))
    return data
