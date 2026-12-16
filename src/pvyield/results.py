from __future__ import annotations

import calendar
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class MonthlyYield:
    month: int
    energy_kwh: float
    irradiation_kwh_m2: float
    std_kwh: float

    @property
    def name(self) -> str:
        return calendar.month_abbr[self.month]


@dataclass(frozen=True)
class YieldEstimate:
    lat: float
    lon: float
    elevation_m: float
    peak_kw: float
    tilt: float
    azimuth: float
    optimal: bool
    mounting: str
    monthly: tuple[MonthlyYield, ...]
    annual_kwh: float
    annual_irradiation_kwh_m2: float
    annual_std_kwh: float
    total_loss_pct: float
    radiation_db: str

    @property
    def specific_yield(self) -> float:
        return self.annual_kwh / self.peak_kw

    @property
    def performance_ratio(self) -> float:
        # irradiation in kWh/m² equals peak sun hours at 1 kW/m²
        return self.annual_kwh / (self.annual_irradiation_kwh_m2 * self.peak_kw)

    @property
    def best_month(self) -> MonthlyYield:
        return max(self.monthly, key=lambda m: m.energy_kwh)

    @property
    def worst_month(self) -> MonthlyYield:
        return min(self.monthly, key=lambda m: m.energy_kwh)

    def to_dict(self) -> dict[str, Any]:
        return {
            "location": {"lat": self.lat, "lon": self.lon, "elevation_m": self.elevation_m},
            "system": {
                "peak_kw": self.peak_kw,
                "tilt": self.tilt,
                "azimuth": self.azimuth,
                "optimal": self.optimal,
                "mounting": self.mounting,
            },
            "annual_kwh": self.annual_kwh,
            "annual_std_kwh": self.annual_std_kwh,
            "annual_irradiation_kwh_m2": self.annual_irradiation_kwh_m2,
            "specific_yield_kwh_kwp": round(self.specific_yield, 1),
            "performance_ratio": round(self.performance_ratio, 3),
            "total_loss_pct": self.total_loss_pct,
            "radiation_db": self.radiation_db,
            "monthly": [
                {
                    "month": m.month,
                    "energy_kwh": m.energy_kwh,
                    "irradiation_kwh_m2": m.irradiation_kwh_m2,
                    "std_kwh": m.std_kwh,
                }
                for m in self.monthly
            ],
        }


def parse(data: dict[str, Any]) -> YieldEstimate:
    try:
        inputs = data["inputs"]
        mount = inputs["mounting_system"]["fixed"]
        totals = data["outputs"]["totals"]["fixed"]
        monthly = tuple(
            MonthlyYield(
                month=int(m["month"]),
                energy_kwh=float(m["E_m"]),
                irradiation_kwh_m2=float(m["H(i)_m"]),
                std_kwh=float(m["SD_m"]),
            )
            for m in data["outputs"]["monthly"]["fixed"]
        )
        return YieldEstimate(
            lat=float(inputs["location"]["latitude"]),
            lon=float(inputs["location"]["longitude"]),
            elevation_m=float(inputs["location"]["elevation"]),
            peak_kw=float(inputs["pv_module"]["peak_power"]),
            tilt=float(mount["slope"]["value"]),
            azimuth=float(mount["azimuth"]["value"]),
            optimal=bool(mount["slope"]["optimal"]),
            mounting=mount["type"],
            monthly=monthly,
            annual_kwh=float(totals["E_y"]),
            annual_irradiation_kwh_m2=float(totals["H(i)_y"]),
            annual_std_kwh=float(totals["SD_y"]),
            total_loss_pct=abs(float(totals["l_total"])),
            radiation_db=inputs["meteo_data"]["radiation_db"],
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"unexpected PVGIS response: missing or bad field {exc}") from None
