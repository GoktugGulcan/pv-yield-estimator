import pandas as pd
import streamlit as st

from pvyield import Economics, PVGISError, SystemSpec, estimate, payback
from pvyield.cli import direction

st.set_page_config(page_title="PV Yield Estimator", page_icon="☀️", layout="wide")


@st.cache_data(show_spinner="Asking PVGIS...", ttl=24 * 3600)
def run(spec: SystemSpec):
    return estimate(spec)


with st.sidebar:
    st.header("Location")
    lat = st.number_input("Latitude", -90.0, 90.0, 39.93, format="%.4f")
    lon = st.number_input("Longitude", -180.0, 180.0, 32.86, format="%.4f")

    st.header("System")
    kwp = st.number_input("Peak power (kWp)", 0.1, 100_000.0, 10.0, step=1.0)
    optimal = st.checkbox("Optimal tilt and azimuth", value=False)
    tilt = st.slider("Tilt (°)", 0, 90, 30, disabled=optimal)
    azimuth = st.slider("Azimuth (°, 0 = south)", -180, 180, 0, step=5, disabled=optimal)
    st.caption(f"Facing {direction(azimuth)}")
    roof = st.toggle("Roof-mounted", value=False)
    loss = st.slider("System losses (%)", 0, 40, 14)

    st.header("Economics")
    currency = st.text_input("Currency", "TRY")
    price = st.number_input(f"Electricity price ({currency}/kWh)", 0.01, 1000.0, 3.5)
    cost = st.number_input(f"Installed cost ({currency}/kWp)", 1.0, 1_000_000.0, 25_000.0)
    escalation = st.slider("Price increase per year (%)", 0.0, 50.0, 0.0, step=0.5)

st.title("☀️ PV Yield Estimator")
st.caption("Monthly production from the EU JRC PVGIS database")

spec = SystemSpec(
    lat=lat,
    lon=lon,
    peak_kw=kwp,
    loss_pct=loss,
    tilt=tilt,
    azimuth=azimuth,
    mounting="roof" if roof else "free",
    optimal=optimal,
)

try:
    result = run(spec)
except PVGISError as exc:
    st.error(f"PVGIS: {exc}")
    st.stop()

pb = payback(
    result.annual_kwh,
    result.peak_kw,
    Economics(price_per_kwh=price, cost_per_kwp=cost, price_escalation_pct=escalation),
)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Annual (kWh)", f"{result.annual_kwh:,.0f}")
c2.metric("kWh/kWp", f"{result.specific_yield:,.0f}")
c3.metric("Perf. ratio", f"{result.performance_ratio:.2f}")
c4.metric("Payback", f"{pb.payback_years:.1f} yr" if pb.payback_years else "> 25 yr")

if result.optimal:
    st.info(f"PVGIS optimal angles: tilt {result.tilt:g}°, azimuth {result.azimuth:g}°")

monthly = pd.DataFrame(
    {
        "Month": [m.name for m in result.monthly],
        "Energy (kWh)": [m.energy_kwh for m in result.monthly],
        "Irradiation (kWh/m²)": [m.irradiation_kwh_m2 for m in result.monthly],
    }
)

left, right = st.columns([2, 1])
with left:
    st.subheader("Monthly production")
    st.bar_chart(monthly, x="Month", y="Energy (kWh)", sort=False)
with right:
    st.subheader("Location")
    st.map(pd.DataFrame({"lat": [lat], "lon": [lon]}), zoom=5)

st.subheader("Cumulative savings")
savings = pd.DataFrame(
    {
        "Year": range(1, len(pb.yearly_savings) + 1),
        "Savings": pd.Series(pb.yearly_savings).cumsum(),
        "Investment": pb.investment,
    }
)
st.line_chart(savings, x="Year", y=["Savings", "Investment"])

with st.expander("Monthly table"):
    st.dataframe(monthly, hide_index=True, use_container_width=True)
    st.download_button(
        "Download CSV",
        monthly.to_csv(index=False).encode(),
        file_name="pv_yield.csv",
        mime="text/csv",
    )
