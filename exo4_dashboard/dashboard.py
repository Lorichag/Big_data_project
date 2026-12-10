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


# Durées plausibles : on exclut les 0 min (flaggés par Main) et > 24 h
FILTRE = "trip_duration_min > 0 AND trip_duration_min < 1440"

stats = query(f"""
    SELECT count(*)                           AS trajets,
           round(avg(trip_duration_min), 2)   AS moyenne,
           percentile_cont(ARRAY[0.5, 0.9, 0.95, 0.99])
               WITHIN GROUP (ORDER BY trip_duration_min) AS q
    FROM dw.fact_trip
    WHERE {FILTRE}
""").iloc[0]

mediane, p90, p95, p99 = stats.q

c1, c2, c3, c4 = st.columns(4)
c1.metric("Moyenne (min)", f"{float(stats.moyenne):.1f}")
c2.metric("Médiane (min)", f"{mediane:.1f}")
c3.metric("90e percentile (min)", f"{p90:.1f}")
c4.metric("99e percentile (min)", f"{p99:.1f}")

# Une seule requête : trajets par minute entière, jusqu'à 3 h
par_minute = query(f"""
    SELECT floor(trip_duration_min)::int AS minute,
           count(*)                      AS trajets
    FROM dw.fact_trip
    WHERE trip_duration_min > 0 AND trip_duration_min < 180
    GROUP BY 1
    ORDER BY 1
""")

col_a, col_b = st.columns(2)
largeur = 2
max_affiche = 60

d = par_minute[par_minute.minute < max_affiche].copy()
d["debut"] = (d.minute // largeur) * largeur
agg = d.groupby("debut", as_index=False)["trajets"].sum()

fig = px.line(agg, x="debut", y="trajets", markers=True,
              labels={"debut": "Durée du trajet (début d'intervalle, min)",
                      "trajets": "Nombre de trajets"},
              title=f"Trajets par durée (intervalles de {largeur} min)")
st.plotly_chart(fig, use_container_width=True)

# Transparence sur ce qui est exclu
affiches = int(d.trajets.sum())
st.caption(f"{affiches:,} trajets affichés sur {int(stats.trajets):,} "
           f"({affiches / int(stats.trajets):.1%}). Durées nulles et supérieures "
           "à 24 h exclues des statistiques.".replace(",", " "))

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