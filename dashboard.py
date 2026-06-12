import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Bike Sharing Dashboard",
    page_icon="🚲",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Load & cache data ─────────────────────────────────────────────────────────
@st.cache_data
def load_data():
    df = pd.read_csv("main_data.csv")
    df["dteday"] = pd.to_datetime(df["dteday"])
    return df

df = load_data()

# ── Sidebar ───────────────────────────────────────────────────────────────────
st.sidebar.image(
    "https://upload.wikimedia.org/wikipedia/commons/thumb/1/10/Capital_Bikeshare_logo.svg/320px-Capital_Bikeshare_logo.svg.png",
    use_container_width=True,
)
st.sidebar.title("🚲 Filter Data")

# Date range filter
min_date = df["dteday"].min()
max_date = df["dteday"].max()
date_range = st.sidebar.date_input(
    "Rentang Tanggal",
    value=[min_date, max_date],
    min_value=min_date,
    max_value=max_date,
)

# Season filter
season_options = sorted(df["season_label"].unique())
selected_seasons = st.sidebar.multiselect(
    "Pilih Musim",
    options=season_options,
    default=season_options,
)

# Day type filter
day_type_options = df["day_type"].unique().tolist()
selected_day_types = st.sidebar.multiselect(
    "Tipe Hari",
    options=day_type_options,
    default=day_type_options,
)

st.sidebar.markdown("---")
st.sidebar.info("📊 **Sumber Data:** Capital Bikeshare, Washington D.C.\n\n📅 **Periode:** 2011–2012")

# ── Apply filters ─────────────────────────────────────────────────────────────
if len(date_range) == 2:
    start_date, end_date = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
else:
    start_date, end_date = min_date, max_date

mask = (
    (df["dteday"] >= start_date) &
    (df["dteday"] <= end_date) &
    (df["season_label"].isin(selected_seasons)) &
    (df["day_type"].isin(selected_day_types))
)
df_filtered = df[mask].copy()

# ── Header ────────────────────────────────────────────────────────────────────
st.title("🚲 Bike Sharing Analytics Dashboard")
st.markdown(
    "Dashboard ini menyajikan analisis interaktif dataset Capital Bikeshare "
    "Washington D.C. (2011–2012). Gunakan filter di sidebar untuk mengeksplorasi data."
)
st.markdown("---")

# ── KPI Metrics ───────────────────────────────────────────────────────────────
col1, col2, col3, col4 = st.columns(4)

total_rental   = df_filtered["cnt"].sum()
avg_daily      = df_filtered["cnt"].mean()
total_casual   = df_filtered["casual"].sum()
total_reg      = df_filtered["registered"].sum()

col1.metric("🔢 Total Rental", f"{total_rental:,.0f}")
col2.metric("📅 Rata-rata Harian", f"{avg_daily:,.0f}")
col3.metric("👤 Total Casual", f"{total_casual:,.0f}", f"{total_casual/total_rental*100:.1f}% dari total")
col4.metric("🏅 Total Registered", f"{total_reg:,.0f}", f"{total_reg/total_rental*100:.1f}% dari total")

st.markdown("---")

# ── Section 1: Hourly Pattern ────────────────────────────────────────────────
st.subheader("📈 Pertanyaan 1: Pola Penggunaan Jam antara Casual & Registered")
st.markdown(
    "**Bagaimana pola penggunaan sepeda per jam antara pengguna casual vs registered "
    "pada hari kerja vs weekend/holiday?**"
)

# Load hour data for hourly analysis
@st.cache_data
def load_hour():
    df_h = pd.read_csv("main_data.csv")
    df_h["dteday"] = pd.to_datetime(df_h["dteday"])
    return df_h

df_hour_all = load_hour()

# Filter by date
df_hour_filt = df_hour_all[
    (df_hour_all["dteday"] >= start_date) &
    (df_hour_all["dteday"] <= end_date) &
    (df_hour_all["day_type"].isin(selected_day_types))
]

# Since main_data is daily, we need hourly; load it separately
@st.cache_data
def load_hour_raw():
    try:
        df_h = pd.read_csv("data/hour.csv")
        df_h["dteday"] = pd.to_datetime(df_h["dteday"])
        season_map  = {1:"Spring",2:"Summer",3:"Fall",4:"Winter"}
        weather_map = {1:"Cerah",2:"Mendung/Berkabut",3:"Hujan Ringan",4:"Hujan Lebat"}
        yr_map = {0:"2011",1:"2012"}
        df_h["season_label"]  = df_h["season"].map(season_map)
        df_h["weather_label"] = df_h["weathersit"].map(weather_map)
        df_h["year_label"]    = df_h["yr"].map(yr_map)
        df_h["day_type"]      = df_h["workingday"].map({1:"Hari Kerja",0:"Weekend/Holiday"})
        # fix hum=0
        median_hum = df_h[df_h["hum"]>0].groupby("hr")["hum"].median()
        df_h["hum"] = df_h.apply(lambda r: median_hum[r["hr"]] if r["hum"]==0 else r["hum"], axis=1)
        return df_h
    except Exception:
        return None

df_hr = load_hour_raw()

if df_hr is not None:
    df_hr_filt = df_hr[
        (df_hr["dteday"] >= start_date) &
        (df_hr["dteday"] <= end_date) &
        (df_hr["day_type"].isin(selected_day_types))
    ]
    hourly = df_hr_filt.groupby(["hr", "day_type"])[["casual","registered"]].mean().reset_index()

    fig1, axes = plt.subplots(1, 2, figsize=(16, 5), sharey=False)
    colors_reg = {"Hari Kerja": "#1f77b4", "Weekend/Holiday": "#aec7e8"}
    colors_cas = {"Hari Kerja": "#d62728", "Weekend/Holiday": "#f7b6d2"}

    for day_type, color in colors_reg.items():
        d = hourly[hourly["day_type"] == day_type]
        if not d.empty:
            axes[0].plot(d["hr"], d["registered"], marker="o", markersize=4,
                        color=color, label=day_type, linewidth=2)
    axes[0].set_title("Pengguna Registered per Jam", fontsize=12, fontweight="bold")
    axes[0].set_xlabel("Jam"); axes[0].set_ylabel("Rata-rata Rental")
    axes[0].set_xticks(range(0, 24)); axes[0].legend(title="Tipe Hari")
    axes[0].grid(True, alpha=0.3)

    for day_type, color in colors_cas.items():
        d = hourly[hourly["day_type"] == day_type]
        if not d.empty:
            axes[1].plot(d["hr"], d["casual"], marker="s", markersize=4,
                        color=color, label=day_type, linewidth=2)
    axes[1].set_title("Pengguna Casual per Jam", fontsize=12, fontweight="bold")
    axes[1].set_xlabel("Jam"); axes[1].set_ylabel("Rata-rata Rental")
    axes[1].set_xticks(range(0, 24)); axes[1].legend(title="Tipe Hari")
    axes[1].grid(True, alpha=0.3)

    plt.tight_layout()
    st.pyplot(fig1)
    plt.close()

    # Insight box
    with st.expander("💡 Insight Visualisasi 1"):
        st.markdown("""
        - **Pengguna Registered (Hari Kerja):** Menunjukkan pola bimodal — puncak jam **08:00** (berangkat kerja) dan **17:00** (pulang kerja). Ini mengkonfirmasi penggunaan untuk **komuter**.
        - **Pengguna Casual (Weekend/Holiday):** Puncak tunggal di siang hari (~13:00–15:00), mencerminkan penggunaan untuk **rekreasi**.
        - Pada weekend/holiday, pengguna casual meningkat drastis, sementara registered justru lebih rendah.
        """)
else:
    st.warning("File hour.csv tidak ditemukan. Letakkan di folder `data/`.")

st.markdown("---")

# ── Section 2: Weather & Season ──────────────────────────────────────────────
st.subheader("🌤️ Pertanyaan 2: Pengaruh Cuaca & Musim terhadap Total Rental Harian")
st.markdown(
    "**Faktor cuaca dan musim apa yang paling signifikan memengaruhi total rental harian 2011–2012?**"
)

col_left, col_right = st.columns(2)

with col_left:
    st.markdown("#### Berdasarkan Kondisi Cuaca")
    weather_order = ["Cerah", "Mendung/Berkabut", "Hujan Ringan"]
    weather_colors = ["#2ecc71", "#f39c12", "#3498db"]

    df_w = df_filtered[df_filtered["weather_label"].isin(weather_order)]
    if df_w.empty:
        st.info("Tidak ada data untuk filter ini.")
    else:
        w_avg = df_w.groupby("weather_label")["cnt"].mean().reindex(
            [w for w in weather_order if w in df_w["weather_label"].unique()]
        )
        fig2, ax2 = plt.subplots(figsize=(7, 5))
        bars = ax2.bar(w_avg.index, w_avg.values,
                       color=[weather_colors[weather_order.index(w)] for w in w_avg.index],
                       edgecolor="white", width=0.5)
        for bar in bars:
            ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 50,
                    f'{bar.get_height():,.0f}', ha='center', va='bottom', fontsize=11, fontweight='bold')
        ax2.set_xlabel("Kondisi Cuaca"); ax2.set_ylabel("Rata-rata Rental Harian")
        ax2.set_title("Rata-rata Rental per Cuaca", fontweight="bold")
        ax2.set_ylim(0, max(w_avg.values) * 1.2)
        ax2.grid(axis='y', alpha=0.3)
        plt.tight_layout()
        st.pyplot(fig2)
        plt.close()

with col_right:
    st.markdown("#### Berdasarkan Musim")
    season_order_plot = ["Fall", "Summer", "Winter", "Spring"]
    season_colors_plot = ["#e74c3c", "#f1c40f", "#3498db", "#2ecc71"]

    df_s = df_filtered[df_filtered["season_label"].isin(selected_seasons)]
    if df_s.empty:
        st.info("Tidak ada data untuk filter ini.")
    else:
        s_avg = df_s.groupby("season_label")["cnt"].mean().reindex(
            [s for s in season_order_plot if s in df_s["season_label"].unique()]
        )
        fig3, ax3 = plt.subplots(figsize=(7, 5))
        bars2 = ax3.bar(s_avg.index, s_avg.values,
                        color=[season_colors_plot[season_order_plot.index(s)] for s in s_avg.index],
                        edgecolor="white", width=0.5)
        for bar in bars2:
            ax3.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 50,
                    f'{bar.get_height():,.0f}', ha='center', va='bottom', fontsize=11, fontweight='bold')
        ax3.set_xlabel("Musim"); ax3.set_ylabel("Rata-rata Rental Harian")
        ax3.set_title("Rata-rata Rental per Musim", fontweight="bold")
        ax3.set_ylim(0, max(s_avg.values) * 1.2 if not s_avg.empty else 7000)
        ax3.grid(axis='y', alpha=0.3)
        plt.tight_layout()
        st.pyplot(fig3)
        plt.close()

with st.expander("💡 Insight Visualisasi 2"):
    st.markdown("""
    - **Cuaca Cerah** menghasilkan rata-rata ~4.876 rental/hari, hampir **3× lebih tinggi** dari cuaca Hujan Ringan (~1.804/hari).
    - **Fall (Gugur)** adalah musim tertinggi (~5.644/hari), sementara **Spring (Semi)** terendah (~2.605/hari).
    - Implikasi: Perencanaan kapasitas armada harus disesuaikan dengan prakiraan cuaca dan musim.
    """)

st.markdown("---")

# ── Section 3: Monthly Trend ─────────────────────────────────────────────────
st.subheader("📅 Tren Rental Bulanan: 2011 vs 2012")

monthly = df[df["dteday"] >= start_date].copy()
monthly = monthly[monthly["dteday"] <= end_date]
monthly["month"] = monthly["dteday"].dt.month
monthly["year"]  = monthly["dteday"].dt.year
m_agg = monthly.groupby(["year","month"])["cnt"].sum().reset_index()

fig4, ax4 = plt.subplots(figsize=(14, 5))
month_labels_full = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
for yr, color, marker in [(2011, "#3498db", "o"), (2012, "#e74c3c", "s")]:
    d = m_agg[m_agg["year"] == yr].sort_values("month")
    if not d.empty:
        ax4.plot(d["month"], d["cnt"], marker=marker, markersize=7,
                color=color, label=str(yr), linewidth=2.5)
        for _, row in d.iterrows():
            ax4.annotate(f'{row["cnt"]/1000:.1f}K', (row["month"], row["cnt"]),
                        textcoords='offset points', xytext=(0, 8),
                        ha='center', fontsize=8, color=color)
ax4.set_xticks(range(1, 13))
ax4.set_xticklabels(month_labels_full)
ax4.set_title("Tren Total Rental Sepeda Bulanan", fontsize=13, fontweight="bold")
ax4.set_xlabel("Bulan"); ax4.set_ylabel("Total Rental")
ax4.legend(title="Tahun", fontsize=11)
ax4.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f'{x/1000:.0f}K'))
ax4.grid(True, alpha=0.3)
plt.tight_layout()
st.pyplot(fig4)
plt.close()

# ── Section 4: Correlation Heatmap ───────────────────────────────────────────
st.subheader("🔗 Korelasi Variabel Numerik terhadap Total Rental")
num_cols = ["temp","atemp","hum","windspeed","casual","registered","cnt"]
corr_df = df_filtered[num_cols].corr()

fig5, ax5 = plt.subplots(figsize=(10, 7))
mask = np.triu(np.ones_like(corr_df, dtype=bool))
sns.heatmap(corr_df, mask=mask, annot=True, fmt=".2f", cmap="coolwarm",
            center=0, ax=ax5, linewidths=0.5, vmin=-1, vmax=1)
ax5.set_title("Korelasi Antar Variabel Numerik", fontsize=13, fontweight="bold")
plt.tight_layout()
st.pyplot(fig5)
plt.close()

# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(
    "<div style='text-align:center; color:#888; font-size:0.85em;'>"
    "📊 Bike Sharing Dashboard | Data: Capital Bikeshare 2011–2012 | "
    "Dibuat dengan Streamlit & Python"
    "</div>",
    unsafe_allow_html=True,
)
