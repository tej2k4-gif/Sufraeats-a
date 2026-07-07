
import streamlit as st
import pandas as pd
import numpy as np

st.set_page_config(page_title="SufraEats", layout="wide")

@st.cache_data
def load_clean():
    orders = pd.read_csv("sufraeats_orders.csv").drop_duplicates("order_id").copy()
    for c in ["customer_type","order_channel","order_status","payment_method","device_platform"]:
        orders[c] = orders[c].str.strip()
    bt = (orders.order_channel=="Delivery") & ((orders.delivery_time_min<0)|(orders.delivery_time_min>180))
    orders.loc[bt,"delivery_time_min"] = np.nan
    bd = orders.discount_amount > orders.basket_value
    orders.loc[bd,"discount_amount"] = orders.loc[bd,"basket_value"]
    orders["date"] = pd.to_datetime(orders["date"], errors="coerce")
    orders["is_realised"] = orders.order_status=="Delivered"
    orders["net_revenue"] = (orders.basket_value-orders.discount_amount).where(orders.is_realised,0)
    rest = pd.read_csv("sufraeats_restaurants.csv").drop_duplicates("restaurant_id").copy()
    rest["zone"] = rest.zone.str.strip().replace({"JLT":"Jumeirah Lake Towers"})
    rest["cuisine"] = rest.cuisine.str.strip()
    df = orders.merge(rest, on="restaurant_id", how="left")
    return df[df.zone.notnull()].copy()

df = load_clean()
st.title("SufraEats — Where Should We Grow Next?")

# ---- sidebar filters ----
zones = st.sidebar.multiselect("Zone", sorted(df.zone.unique()), default=sorted(df.zone.unique()))
cuis  = st.sidebar.multiselect("Cuisine", sorted(df.cuisine.unique()), default=sorted(df.cuisine.unique()))
f = df[df.zone.isin(zones) & df.cuisine.isin(cuis)]

# ---- headline metrics ----
c1,c2,c3,c4 = st.columns(4)
c1.metric("Orders", f"{len(f):,}")
c2.metric("Realised revenue", f"AED {f.net_revenue.sum():,.0f}")
c3.metric("Avg rating", f"{f.rating.mean():.2f}")
c4.metric("Cancel/refund rate", f"{(f.order_status!='Delivered').mean():.1%}")

# ---- charts ----
st.subheader("Realised revenue by zone")
st.bar_chart(f.groupby("zone").net_revenue.sum().sort_values(ascending=False))
st.subheader("Orders by month")
st.bar_chart(f.groupby(f.date.dt.month).order_id.count())
st.subheader("Top cuisines by realised revenue")
st.bar_chart(f.groupby("cuisine").net_revenue.sum().sort_values(ascending=False).head(8))
st.subheader("Avg delivery time by zone (min)")
st.bar_chart(f.groupby("zone").delivery_time_min.mean())
