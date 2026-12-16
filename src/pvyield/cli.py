from __future__ import annotations

import argparse
import csv
import json
import sys
from collections.abc import Sequence

from pvyield import __version__
from pvyield.economics import Economics, Payback, payback
from pvyield.pvgis import PVGISError, SystemSpec, fetch
from pvyield.results import YieldEstimate, parse

BAR_WIDTH = 36
COMPASS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="pvyield",
        description="Estimate monthly and annual PV production with PVGIS.",
    )
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    site = p.add_argument_group("system")
    site.add_argument("--lat", type=float, required=True)
    site.add_argument("--lon", type=float, required=True)
    site.add_argument("--kwp", type=float, required=True, help="installed peak power, kWp")
    site.add_argument("--tilt", type=float, default=30.0, help="panel tilt in degrees")
    site.add_argument("--azimuth", type=float, default=0.0, help="0 = south, -90 = east, 90 = west")
    site.add_argument(
        "--optimal", action="store_true", help="let PVGIS pick the best tilt and azimuth"
    )
    site.add_argument("--loss", type=float, default=14.0, help="system losses, %% (default 14)")
    site.add_argument("--roof", action="store_true", help="roof-mounted (less ventilation)")

    money = p.add_argument_group("economics (optional)")
    money.add_argument("--price", type=float, help="electricity price per kWh")
    money.add_argument("--cost", type=float, help="installed cost per kWp")
    money.add_argument("--currency", default="TRY")
    money.add_argument("--degradation", type=float, default=0.5, help="%% per year")
    money.add_argument("--escalation", type=float, default=0.0, help="price increase, %% per year")
    money.add_argument("--years", type=int, default=25)

    out = p.add_argument_group("output")
    out.add_argument("--json", action="store_true", help="print JSON instead of text")
    out.add_argument("--csv", metavar="FILE", help="also write the monthly table to a CSV file")
    return p


def main(argv: Sequence[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    parser = build_parser()
    args = parser.parse_args(argv)
    if (args.price is None) != (args.cost is None):
        parser.error("--price and --cost must be given together")

    try:
        spec = SystemSpec(
            lat=args.lat,
            lon=args.lon,
            peak_kw=args.kwp,
            loss_pct=args.loss,
            tilt=args.tilt,
            azimuth=args.azimuth,
            mounting="roof" if args.roof else "free",
            optimal=args.optimal,
        )
        econ = None
        if args.price is not None:
            econ = Economics(
                price_per_kwh=args.price,
                cost_per_kwp=args.cost,
                degradation_pct=args.degradation,
                price_escalation_pct=args.escalation,
                years=args.years,
            )
        result = parse(fetch(spec))
    except (ValueError, PVGISError) as exc:
        print(f"pvyield: error: {exc}", file=sys.stderr)
        return 1

    pb = payback(result.annual_kwh, result.peak_kw, econ) if econ else None

    if args.csv:
        write_csv(result, args.csv)
    if args.json:
        data = result.to_dict()
        if pb:
            data["economics"] = {
                "currency": args.currency,
                "investment": round(pb.investment, 2),
                "first_year_savings": round(pb.first_year_savings, 2),
                "lifetime_savings": round(pb.lifetime_savings, 2),
                "payback_years": round(pb.payback_years, 2) if pb.payback_years else None,
            }
        print(json.dumps(data, indent=2, ensure_ascii=False))
    else:
        print(format_estimate(result))
        if pb:
            print()
            print(format_payback(pb, args.currency, econ.years))
    return 0


def format_estimate(r: YieldEstimate) -> str:
    angles = "optimal " if r.optimal else ""
    lines = [
        f"Location   {r.lat:.3f}, {r.lon:.3f} ({r.elevation_m:.0f} m), data: {r.radiation_db}",
        f"System     {r.peak_kw:g} kWp, {angles}tilt {r.tilt:g}°, azimuth {r.azimuth:g}° "
        f"({direction(r.azimuth)}), {r.mounting}",
        "",
        f"{'Month':<6}{'kWh':>8}",
    ]
    top = r.best_month.energy_kwh
    for m in r.monthly:
        bar = "█" * round(m.energy_kwh / top * BAR_WIDTH)
        lines.append(f"{m.name:<6}{m.energy_kwh:>8,.0f}  {bar}")
    lines += [
        "",
        f"Annual production   {r.annual_kwh:>10,.0f} kWh  (±{r.annual_std_kwh:,.0f} year to year)",
        f"Specific yield      {r.specific_yield:>10,.0f} kWh/kWp",
        f"Performance ratio   {r.performance_ratio:>10.2f}",
        f"Plane irradiation   {r.annual_irradiation_kwh_m2:>10,.0f} kWh/m²",
        f"Total losses        {r.total_loss_pct:>10.1f} %",
    ]
    return "\n".join(lines)


def format_payback(pb: Payback, currency: str, years: int) -> str:
    if pb.payback_years is None:
        payback_text = f"not within {years} years"
    else:
        payback_text = f"{pb.payback_years:.1f} years"
    rows = [
        ("Investment", f"{pb.investment:,.0f} {currency}"),
        ("First-year savings", f"{pb.first_year_savings:,.0f} {currency}"),
        (f"{years}-year savings", f"{pb.lifetime_savings:,.0f} {currency}"),
        ("Payback", payback_text),
        ("ROI", f"{pb.roi_pct:.0f} %"),
    ]
    return "\n".join(f"{label:<20}{value:>16}" for label, value in rows)


def write_csv(r: YieldEstimate, path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["month", "energy_kwh", "irradiation_kwh_m2", "std_kwh"])
        for m in r.monthly:
            w.writerow([m.month, m.energy_kwh, m.irradiation_kwh_m2, m.std_kwh])


def direction(azimuth: float) -> str:
    # PVGIS azimuth is measured from south, compass bearing from north
    bearing = (azimuth + 180) % 360
    return COMPASS[round(bearing / 45) % 8]


if __name__ == "__main__":
    sys.exit(main())
