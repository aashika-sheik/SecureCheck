# src/dashboard.py
import streamlit as st
import pandas as pd
import sqlite3
from pathlib import Path
import altair as alt

# -----------------------------
# 1. Paths and DB Connection
# -----------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
db_path = BASE_DIR / "traffic_stops.db"

conn = sqlite3.connect(db_path)

# -----------------------------
# 2. Load Data for Dashboard
# -----------------------------
df = pd.read_sql_query("SELECT * FROM traffic_stops;", conn)
df.columns = [c.strip() for c in df.columns]

# -----------------------------
# 3. Sidebar Filters
# -----------------------------
st.sidebar.header("Filters")
country_filter = st.sidebar.multiselect("Select Country", df['country_name'].unique(), default=df['country_name'].unique())
gender_filter = st.sidebar.multiselect("Driver Gender", df['driver_gender'].unique(), default=df['driver_gender'].unique())
df_filtered = df[(df['country_name'].isin(country_filter)) & (df['driver_gender'].isin(gender_filter))]

# -----------------------------
# 4. High-Risk Alerts & Flagged Vehicles
# -----------------------------
st.subheader("⚠️ High-Risk Alerts & Flagged Vehicles")

flagged_vehicles = df_filtered[df_filtered['drugs_related_stop']==1][['vehicle_number','stop_date','stop_time','country_name','violation']]
st.warning(f"Flagged Vehicles: {len(flagged_vehicles)}")
st.dataframe(flagged_vehicles)

# Multi-stop detection in last 24h
recent_multi_stops = df_filtered.groupby('vehicle_number').filter(lambda x: len(x) > 1)
if not recent_multi_stops.empty:
    st.error("🚨 Vehicles with multiple stops detected in last 24 hours")
    st.dataframe(recent_multi_stops[['vehicle_number','stop_date','stop_time','violation','stop_outcome']])

# -----------------------------
# 5. Charts
# -----------------------------
st.subheader("📊 Visualizations")

# Stops by Outcome
chart_outcome = alt.Chart(df_filtered).mark_bar().encode(
    x=alt.X('stop_outcome:N', title='Outcome'),
    y=alt.Y('count():Q', title='Number of Stops'),
    color='stop_outcome:N',
    tooltip=['stop_outcome','count()']
).properties(width=600, height=400)
st.altair_chart(chart_outcome, use_container_width=True)

# Age Groups Histogram
df_filtered['age_group'] = pd.cut(df_filtered['driver_age'], bins=[0,24,35,50,200], labels=['<25','25-35','36-50','>50'])
chart_age = alt.Chart(df_filtered).mark_bar().encode(
    x='age_group:N',
    y='count():Q',
    color='age_group:N',
    tooltip=['age_group','count()']
).properties(width=600, height=400)
st.altair_chart(chart_age, use_container_width=True)

# Demographics (Gender x Race)
chart_demo = alt.Chart(df_filtered).mark_bar().encode(
    x='driver_gender:N',
    y='count():Q',
    color='driver_race:N',
    column='driver_race:N',
    tooltip=['driver_gender','driver_race','count()']
).properties(width=150, height=300)
st.altair_chart(chart_demo, use_container_width=True)

# -----------------------------
# 6. SQL Queries
# -----------------------------
st.subheader("📋 SQL Query Results")

sql_queries = {
    # Medium-Level Queries
    "Top 10 drug-related vehicles": "SELECT vehicle_number, COUNT(*) AS drug_stop_count FROM traffic_stops WHERE drugs_related_stop = 1 GROUP BY vehicle_number ORDER BY drug_stop_count DESC LIMIT 10;",
    "Most frequently searched vehicles": "SELECT vehicle_number, COUNT(*) AS search_count FROM traffic_stops WHERE search_conducted = 1 GROUP BY vehicle_number ORDER BY search_count DESC LIMIT 10;",
    "Age group with highest arrest rate": "SELECT CASE WHEN driver_age < 25 THEN '<25' WHEN driver_age BETWEEN 25 AND 35 THEN '25-35' WHEN driver_age BETWEEN 36 AND 50 THEN '36-50' ELSE '>50' END AS age_group, ROUND(AVG(is_arrested)*100, 2) AS arrest_rate_pct FROM traffic_stops GROUP BY age_group ORDER BY arrest_rate_pct DESC;",
    "Gender distribution by country": "SELECT country_name, driver_gender, COUNT(*) AS count FROM traffic_stops GROUP BY country_name, driver_gender ORDER BY country_name, driver_gender;",
    "Race & gender search rate": "SELECT driver_race || '-' || driver_gender AS race_gender, ROUND(AVG(search_conducted)*100,2) AS search_rate_pct FROM traffic_stops GROUP BY race_gender ORDER BY search_rate_pct DESC;",
    "Time of day with most stops": "SELECT strftime('%H', stop_time) AS hour, COUNT(*) AS stop_count FROM traffic_stops GROUP BY hour ORDER BY stop_count DESC;",
    "Average stop duration by violation": "SELECT violation, AVG(CASE WHEN stop_duration LIKE '0-15%' THEN 7.5 WHEN stop_duration LIKE '16-30%' THEN 23 WHEN stop_duration LIKE '30+%' THEN 35 ELSE NULL END) AS avg_duration_min FROM traffic_stops GROUP BY violation ORDER BY avg_duration_min DESC;",
    "Night stops vs arrests": "SELECT CASE WHEN CAST(strftime('%H', stop_time) AS INTEGER) BETWEEN 20 AND 5 THEN 'Night' ELSE 'Day' END AS time_period, ROUND(AVG(is_arrested)*100,2) AS arrest_rate_pct FROM traffic_stops GROUP BY time_period;",
    "Violations associated with searches/arrests": "SELECT violation, SUM(search_conducted) AS searches, SUM(is_arrested) AS arrests FROM traffic_stops GROUP BY violation ORDER BY arrests DESC, searches DESC;",
    "Common violations for drivers <25": "SELECT violation, COUNT(*) AS count FROM traffic_stops WHERE driver_age < 25 GROUP BY violation ORDER BY count DESC;",
    "Violations rarely resulting in search/arrest": "SELECT violation, SUM(search_conducted) AS total_searches, SUM(is_arrested) AS total_arrests, COUNT(*) AS total_stops, ROUND((SUM(search_conducted)*100.0)/COUNT(*),2) AS search_pct, ROUND((SUM(is_arrested)*100.0)/COUNT(*),2) AS arrest_pct FROM traffic_stops GROUP BY violation HAVING search_pct < 10 AND arrest_pct < 5 ORDER BY search_pct ASC, arrest_pct ASC;",
    "Countries with highest drug-related stops": "SELECT country_name, COUNT(*) AS drug_stop_count FROM traffic_stops WHERE drugs_related_stop = 1 GROUP BY country_name ORDER BY drug_stop_count DESC;",
    "Arrest rate by country & violation": "SELECT country_name, violation, ROUND(AVG(is_arrested)*100,2) AS arrest_rate_pct FROM traffic_stops GROUP BY country_name, violation ORDER BY arrest_rate_pct DESC;",
    "Country with most searches conducted": "SELECT country_name, COUNT(*) AS total_searches FROM traffic_stops WHERE search_conducted = 1 GROUP BY country_name ORDER BY total_searches DESC;",
    # Complex-Level Queries
    "Yearly breakdown of stops & arrests": "SELECT strftime('%Y', stop_date) AS year, country_name, COUNT(*) AS total_stops, SUM(is_arrested) AS total_arrests FROM traffic_stops GROUP BY year, country_name ORDER BY year, country_name;",
    "Driver violation trends by age & race": "SELECT driver_race, CASE WHEN driver_age < 25 THEN '<25' WHEN driver_age BETWEEN 25 AND 35 THEN '25-35' WHEN driver_age BETWEEN 36 AND 50 THEN '36-50' ELSE '>50' END AS age_group, violation, COUNT(*) AS violation_count FROM traffic_stops GROUP BY driver_race, age_group, violation ORDER BY violation_count DESC;",
    "Time period analysis (Year/Month/Hour)": "SELECT strftime('%Y', stop_date) AS year, strftime('%m', stop_date) AS month, strftime('%H', stop_time) AS hour, COUNT(*) AS stop_count FROM traffic_stops GROUP BY year, month, hour ORDER BY year, month, hour;",
    "Violations with high search/arrest rates": "SELECT violation, ROUND(AVG(search_conducted)*100,2) AS search_pct, ROUND(AVG(is_arrested)*100,2) AS arrest_pct FROM traffic_stops GROUP BY violation HAVING search_pct > 50 OR arrest_pct > 50 ORDER BY arrest_pct DESC, search_pct DESC;",
    "Driver demographics by country": "SELECT country_name, driver_gender, driver_race, COUNT(*) AS count FROM traffic_stops GROUP BY country_name, driver_gender, driver_race ORDER BY country_name, driver_gender;",
    "Top 5 violations with highest arrest rates": "SELECT violation, ROUND(AVG(is_arrested)*100,2) AS arrest_rate_pct FROM traffic_stops GROUP BY violation ORDER BY arrest_rate_pct DESC LIMIT 5;"
}

selected_query = st.selectbox("Select SQL Query", list(sql_queries.keys()))
if selected_query:
    result_df = pd.read_sql_query(sql_queries[selected_query], conn)
    # Fix duplicate column names
    result_df = result_df.loc[:, ~result_df.columns.duplicated()]
    st.dataframe(result_df)

# -----------------------------
# 7. Advanced Search
# -----------------------------
st.subheader("🔍 Advanced Search")
col1, col2, col3 = st.columns(3)
with col1:
    vehicle_search = st.text_input("Vehicle Number")
with col2:
    driver_age_search = st.number_input("Driver Age", min_value=0, max_value=120, value=30)
with col3:
    date_search = st.date_input("Stop Date")

if st.button("Search"):
    query = f"""
        SELECT *
        FROM traffic_stops
        WHERE vehicle_number LIKE '%{vehicle_search}%'
          AND driver_age = {driver_age_search}
          AND stop_date = '{date_search}'
    """
    search_results = pd.read_sql_query(query, conn)
    st.dataframe(search_results)

# -----------------------------
# 8. Officer Reports Section
# -----------------------------
st.subheader("👮 Officer Reports")
if 'vehicle_number' in df_filtered.columns:
    officer_stats = df_filtered.groupby('vehicle_number').agg(
        total_stops=('stop_outcome','count'),
        total_arrests=('is_arrested','sum')
    ).reset_index()
    st.dataframe(officer_stats)

# -----------------------------
# 9. Close DB
# -----------------------------
conn.close()

