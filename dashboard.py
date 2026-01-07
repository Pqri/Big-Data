import sqlite3
import pandas as pd
import streamlit as st
import plotly.express as px

# =========================
# CONFIG
# =========================
st.set_page_config(
    page_title="NYC Taxi Pricing & Revenue Sensitivity",
    layout="wide"
)

# =========================
# LOAD DATA
# =========================
@st.cache_data
def load_data():
    conn = sqlite3.connect("warehouse/taxi_weather_warehouse.db")
    df = pd.read_sql("""
        SELECT
            trip_id,
            total_amount,
            feat_fare_per_km,
            temperature_2m,
            rain,
            snowfall
        FROM fact_trip
    """, conn)
    conn.close()
    return df

df = load_data()

# =========================
# WEATHER LABEL
# =========================
def weather_label(row):
    if row["rain"] > 0 and row["snowfall"] > 0:
        return "Rain + Snow"
    elif row["snowfall"] > 0:
        return "Snow"
    elif row["rain"] > 0:
        return "Rain"
    else:
        return "Clear"

df["weather_condition"] = df.apply(weather_label, axis=1)

# =========================
# SIDEBAR FILTER
# =========================
st.sidebar.header("Filters")

weather_sel = st.sidebar.multiselect(
    "Weather Condition",
    options=df["weather_condition"].unique(),
    default=df["weather_condition"].unique()
)

df_f = df[df["weather_condition"].isin(weather_sel)]

if df_f.empty:
    st.warning("No data available for selected filters.")
    st.stop()

# =========================
# KPI SECTION
# =========================
st.title("🚕 NYC Taxi – Pricing & Revenue Sensitivity (USD)")
st.caption(
    "Dashboard analyzes the impact of weather conditions on taxi revenue "
    "and pricing behavior in New York City using an ETL/ELT pipeline."
)

c1, c2, c3 = st.columns(3)

c1.metric("Total Trips", f"{len(df_f):,}")
c2.metric("Total Revenue (USD)", f"${df_f['total_amount'].sum():,.2f}")
c3.metric("Avg Fare / km (USD)", f"${df_f['feat_fare_per_km'].mean():,.2f}")

# =========================
# CHART 1: AVG REVENUE PER TRIP
# =========================
st.subheader("Average Revenue per Trip by Weather Condition")

avg_rev_weather = (
    df_f
    .groupby("weather_condition")["total_amount"]
    .mean()
    .reset_index()
)

fig_rev = px.bar(
    avg_rev_weather,
    x="weather_condition",
    y="total_amount",
    labels={
        "weather_condition": "Weather Condition",
        "total_amount": "Average Revenue per Trip (USD)"
    },
    title="Average Taxi Revenue per Trip by Weather Condition (NYC)"
)

st.plotly_chart(fig_rev, use_container_width=True)

# =========================
# CHART 2: FARE PER KM DISTRIBUTION
# =========================
st.subheader("Fare per km Distribution by Weather")

fig_km = px.box(
    df_f,
    x="weather_condition",
    y="feat_fare_per_km",
    labels={
        "weather_condition": "Weather Condition",
        "feat_fare_per_km": "Fare per km (USD)"
    },
    title="Fare per km under Different Weather Conditions"
)

st.plotly_chart(fig_km, use_container_width=True)

# =========================
# CHART 3: TEMPERATURE EFFECT
# =========================
st.subheader("Temperature vs Revenue")

fig_temp = px.scatter(
    df_f,
    x="temperature_2m",
    y="total_amount",
    color="weather_condition",
    labels={
        "temperature_2m": "Temperature (°C)",
        "total_amount": "Total Revenue per Trip (USD)"
    },
    title="Relationship Between Temperature and Taxi Revenue"
)

st.plotly_chart(fig_temp, use_container_width=True)
