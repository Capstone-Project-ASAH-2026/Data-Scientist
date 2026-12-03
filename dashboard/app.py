import pandas as pd
import plotly.express as px
import streamlit as st

REQUIRED_COLUMNS = [
    "order_id",
    "channel",
    "order_date",
    "product_name",
    "category",
    "quantity",
    "gross_amount",
    "order_status",
]

st.set_page_config(
    page_title="Analitik Multi-Kanal Gerai Muslim",
    layout="wide",
)

st.title("Dashboard Analitik Multi-Kanal — Gerai Muslim")
st.caption(
    "Unggah file CSV (UTF-8) atau Excel (.xlsx, sheet 'Data Analitik (8 Kolom)') "
    "dari ekspor Admin Website, Shopee, dan Tokopedia."
)

uploaded_files = st.file_uploader(
    "Pilih satu atau beberapa file laporan transaksi",
    type=["csv", "xlsx"],
    accept_multiple_files=True,
)

if not uploaded_files:
    st.info("Silakan unggah minimal satu file CSV atau Excel dengan skema 8 kolom standar.")
    st.stop()

frames = []
for file in uploaded_files:
    if file.name.lower().endswith(".xlsx"):
        df_part = pd.read_excel(file, sheet_name="Data Analitik (8 Kolom)")
    else:
        df_part = pd.read_csv(file)

    missing = [col for col in REQUIRED_COLUMNS if col not in df_part.columns]
    if missing:
        st.error(f"File '{file.name}' kekurangan kolom: {', '.join(missing)}")
        st.stop()

    frames.append(df_part[REQUIRED_COLUMNS])

df = pd.concat(frames, ignore_index=True)
df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")

col1, col2, col3 = st.columns(3)
col1.metric("Total Pesanan Unik", f"{df['order_id'].nunique():,}")
col2.metric("Total Item Terjual", f"{int(df['quantity'].sum()):,}")
col3.metric("Total Omzet Kotor", f"Rp {int(df['gross_amount'].sum()):,}")

by_channel = df.groupby("channel", as_index=False)["gross_amount"].sum()
fig = px.bar(by_channel, x="channel", y="gross_amount", title="Omzet per Kanal Penjualan")
st.plotly_chart(fig, use_container_width=True)

st.dataframe(df, use_container_width=True)
