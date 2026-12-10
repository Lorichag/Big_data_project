# dashboard.py
import pandas as pd
import plotly.express as px
import streamlit as st
from sqlalchemy import create_engine

st.set_page_config(page_title="NYC Taxi", layout="wide")

@st.cache_resource
def get_engine():
    return create_engine("postgresql+psycopg2://admin:admin@localhost:5432/nyc_taxi_dw")

@st.cache_data(ttl=3600)
def query(sql: str) -> pd.DataFrame:
    return pd.read_sql(sql, get_engine())

st.title("NYC Yellow Taxi")

st.header("Analyse général")

# Indicateurs globaux
kpi = query("""
    SELECT count(*) AS trajets,
           round(sum(total_amount)) AS ca,
           round(avg(trip_distance), 2) AS distance_moyenne
    FROM dw.fact_trip
    WHERE trip_distance BETWEEN 0 AND 100 AND fare_amount >= 0
""").iloc[0]

c1, c2, c3 = st.columns(3)
c1.metric("Trajets", f"{int(kpi.trajets):,}".replace(",", " "))
c2.metric("Chiffre d'affaires ($)", f"{int(kpi.ca):,}".replace(",", " "))
c3.metric("Distance moyenne (mi)", kpi.distance_moyenne)

st.header("Analyse géographique")
par_quartier = query("""
    SELECT b.borough_name AS quartier,
           count(*)                      AS trajets,
           round(avg(f.total_amount), 2) AS montant_moyen
    FROM dw.fact_trip f
    JOIN dw.dim_location l ON l.location_key = f.pickup_location_key
    JOIN dw.dim_borough  b ON b.borough_key  = l.borough_key
    GROUP BY b.borough_name
    ORDER BY trajets DESC
""")

st.plotly_chart(
    px.pie(par_quartier, names="quartier", values="trajets",
           title="Nombre de trajets par borough"),
    use_container_width=True,
)
st.header("Analyse temporelle")

# Trajets par heure
par_heure = query("""
    SELECT t.hour_number AS heure, count(*) AS trajets
    FROM dw.fact_trip f
    JOIN dw.dim_time t ON t.time_key = f.pickup_time_key
    GROUP BY t.hour_number ORDER BY t.hour_number
""")
st.plotly_chart(px.bar(par_heure, x="heure", y="trajets",
                       title="Trajets par heure de prise en charge"),
                use_container_width=True)

st.header("Analyse économique")

# Par type de paiement
par_paiement = query("""
    SELECT p.payment_label AS paiement, count(*) AS trajets
    FROM dw.fact_trip f
    JOIN dw.dim_payment_type p ON p.payment_type_key = f.payment_type_key
    GROUP BY p.payment_label ORDER BY trajets DESC
""")
st.plotly_chart(px.pie(par_paiement, names="paiement", values="trajets",
                       title="Répartition par mode de paiement"),
                use_container_width=True)