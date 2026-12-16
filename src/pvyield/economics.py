from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Economics:
    price_per_kwh: float
    cost_per_kwp: float
    degradation_pct: float = 0.5
    price_escalation_pct: float = 0.0
    years: int = 25

    def __post_init__(self) -> None:
        if self.price_per_kwh <= 0 or self.cost_per_kwp <= 0:
            raise ValueError("price_per_kwh and cost_per_kwp must be positive")
        if not 0 <= self.degradation_pct < 100:
            raise ValueError("degradation_pct must be between 0 and 100")
        if self.years < 1:
            raise ValueError("years must be at least 1")


@dataclass(frozen=True)
class Payback:
    investment: float
    first_year_savings: float
    lifetime_savings: float
    payback_years: float | None
    yearly_savings: list[float] = field(repr=False)

    @property
    def net_gain(self) -> float:
        return self.lifetime_savings - self.investment

    @property
    def roi_pct(self) -> float:
        return self.net_gain / self.investment * 100


def payback(annual_kwh: float, peak_kw: float, econ: Economics) -> Payback:
    investment = peak_kw * econ.cost_per_kwp
    yearly = []
    for year in range(econ.years):
        energy = annual_kwh * (1 - econ.degradation_pct / 100) ** year
        price = econ.price_per_kwh * (1 + econ.price_escalation_pct / 100) ** year
        yearly.append(energy * price)

    payback_years = None
    cumulative = 0.0
    for year, saving in enumerate(yearly):
        if cumulative + saving >= investment:
            payback_years = year + (investment - cumulative) / saving
            break
        cumulative += saving

    return Payback(
        investment=investment,
        first_year_savings=yearly[0],
        lifetime_savings=sum(yearly),
        payback_years=payback_years,
        yearly_savings=yearly,
    )
