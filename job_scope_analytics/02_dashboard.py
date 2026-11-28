# =============================================================================
# Job Scope, Career Demand and Skills Gap Analytics (2023–2025)
# FILE: 02_dashboard.py
# DESCRIPTION: Interactive Streamlit dashboard
# RUN: streamlit run 02_dashboard.py
# =============================================================================

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import os

# ─── PAGE CONFIG ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Job Scope Analytics 2023–2025",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── CUSTOM CSS ──────────────────────────────────────────────────────────────
st.markdown("""
<style>
  .main { background-color: #f7f8fa; }
  .kpi-card {
    background: white;
    border-radius: 10px;
    padding: 20px 16px;
    text-align: center;
    box-shadow: 0 2px 8px rgba(0,0,0,0.07);
    border-left: 5px solid #3b82d4;
  }
  .kpi-value {
    font-size: 2rem;
    font-weight: 700;
    color: #1f2328;
  }
  .kpi-label {
    font-size: 0.85rem;
    color: #57606a;
    margin-top: 4px;
  }
  .section-title {
    font-size: 1.2rem;
    font-weight: 600;
    color: #1f2328;
    border-bottom: 2px solid #3b82d4;
    padding-bottom: 6px;
    margin-bottom: 16px;
  }
</style>
""", unsafe_allow_html=True)

# ─── DATA LOADER ─────────────────────────────────────────────────────────────
@st.cache_data
def load_data():
    # Try local path first, then relative path
    paths = [
        r"C:\Users\User\Downloads\job_scope_career_demand_skills_gap_2023_2025.xlsx",
        os.path.join(os.path.dirname(__file__), "..", "job_scope_career_demand_skills_gap_2023_2025.xlsx"),
    ]
    df = None
    for p in paths:
        if os.path.exists(p):
            df = pd.read_excel(p, sheet_name="Job_Postings")
            break
    if df is None:
        st.error("Dataset file not found. Please ensure the .xlsx file is in the correct location.")
        st.stop()

    # --- Cleaning ---
    df.drop_duplicates(inplace=True)
    str_cols = df.select_dtypes(include="object").columns
    for col in str_cols:
        df[col] = df[col].astype(str).str.strip()
    for col in ["Job_Role", "Work_Mode", "Experience_Level", "Location", "Industry"]:
        if col in df.columns:
            df[col] = df[col].str.title()
    df["Year"] = pd.to_numeric(df["Year"], errors="coerce").astype("Int64")
    df["Salary_Min_LPA"] = pd.to_numeric(df["Salary_Min_LPA"], errors="coerce")
    df["Salary_Max_LPA"] = pd.to_numeric(df["Salary_Max_LPA"], errors="coerce")
    df["Salary_Avg_LPA"] = (df["Salary_Min_LPA"] + df["Salary_Max_LPA"]) / 2
    df["Salary_Avg_LPA"].fillna(df["Salary_Avg_LPA"].median(), inplace=True)
    return df

df_full = load_data()

# ─── SKILLS FRAME ────────────────────────────────────────────────────────────
@st.cache_data
def get_skills(df):
    skills = (
        df["Required_Skills"]
        .dropna()
        .str.split(",")
        .explode()
        .str.strip()
        .str.title()
    )
    sc = skills.value_counts().reset_index()
    sc.columns = ["Skill", "Count"]
    sc["Demand_Pct"] = (sc["Count"] / sc["Count"].sum() * 100).round(2)
    return sc

skill_counts_full = get_skills(df_full)

# ─── SIDEBAR FILTERS ─────────────────────────────────────────────────────────
st.sidebar.image("https://raw.githubusercontent.com/streamlit/streamlit/develop/lib/streamlit/static/favicon.png",
                 width=48)
st.sidebar.title("🔍 Filters")

years_all = sorted(df_full["Year"].dropna().unique().astype(int).tolist())
sel_years = st.sidebar.multiselect("Year", options=years_all, default=years_all)

roles_all = sorted(df_full["Job_Role"].dropna().unique().tolist())
sel_roles = st.sidebar.multiselect("Job Role", options=roles_all, default=roles_all)

locs_all = sorted(df_full["Location"].dropna().unique().tolist())
sel_locs = st.sidebar.multiselect("Location", options=locs_all, default=locs_all)

wm_all = sorted(df_full["Work_Mode"].dropna().unique().tolist())
sel_wm = st.sidebar.multiselect("Work Mode", options=wm_all, default=wm_all)

exp_all = sorted(df_full["Experience_Level"].dropna().unique().tolist())
sel_exp = st.sidebar.multiselect("Experience Level", options=exp_all, default=exp_all)

st.sidebar.markdown("---")
st.sidebar.markdown("**Dataset:** Job Postings 2023–2025  \n**Records:** 500 | **Skills:** 37")

# ─── APPLY FILTERS ───────────────────────────────────────────────────────────
mask = (
    df_full["Year"].isin(sel_years) &
    df_full["Job_Role"].isin(sel_roles) &
    df_full["Location"].isin(sel_locs) &
    df_full["Work_Mode"].isin(sel_wm) &
    df_full["Experience_Level"].isin(sel_exp)
)
df = df_full[mask].copy()
skill_counts = get_skills(df)

# ─── HEADER ──────────────────────────────────────────────────────────────────
st.markdown("## 📊 Job Scope, Career Demand & Skills Gap Analytics")
st.markdown("**2023 – 2025 | India IT Job Market | Salary in LPA (Lakhs Per Annum)**")
st.markdown("---")

if df.empty:
    st.warning("No data matches the selected filters. Please adjust the sidebar filters.")
    st.stop()

# ─── KPI CARDS ───────────────────────────────────────────────────────────────
kpi1, kpi2, kpi3, kpi4 = st.columns(4)

total_postings = len(df)
avg_salary     = df["Salary_Avg_LPA"].mean()
unique_roles   = df["Job_Role"].nunique()
unique_skills  = skill_counts["Skill"].nunique()

def kpi_card(col, value, label, color="#3b82d4"):
    col.markdown(f"""
    <div class="kpi-card" style="border-left-color:{color};">
        <div class="kpi-value" style="color:{color};">{value}</div>
        <div class="kpi-label">{label}</div>
    </div>
    """, unsafe_allow_html=True)

kpi_card(kpi1, f"{total_postings:,}",    "Total Job Postings",     "#3b82d4")
kpi_card(kpi2, f"{avg_salary:.2f} LPA",  "Overall Avg Salary",     "#10b981")
kpi_card(kpi3, f"{unique_roles}",         "Unique Job Roles",       "#7c5cd8")
kpi_card(kpi4, f"{unique_skills}",        "Unique In-Demand Skills","#f59e0b")

st.markdown("<br>", unsafe_allow_html=True)

# ─── ROW 1: DEMAND + SALARY ───────────────────────────────────────────────────
col1, col2 = st.columns(2)

with col1:
    st.markdown('<p class="section-title">📌 Career Demand by Job Role</p>', unsafe_allow_html=True)
    demand = (
        df.groupby("Job_Role").size().reset_index(name="Postings")
          .sort_values("Postings", ascending=True)
    )
    fig = px.bar(
        demand, x="Postings", y="Job_Role", orientation="h",
        color="Postings", color_continuous_scale="Blues",
        text="Postings", labels={"Job_Role": "Job Role", "Postings": "Job Postings"},
    )
    fig.update_traces(textposition="outside")
    fig.update_layout(
        plot_bgcolor="white", paper_bgcolor="white",
        coloraxis_showscale=False, height=420,
        margin=dict(l=10, r=30, t=20, b=10),
        font_family="Segoe UI",
    )
    st.plotly_chart(fig, use_container_width=True)

with col2:
    st.markdown('<p class="section-title">💰 Average Salary by Job Role (LPA)</p>', unsafe_allow_html=True)
    sal_role = (
        df.groupby("Job_Role")["Salary_Avg_LPA"].mean().reset_index()
          .rename(columns={"Salary_Avg_LPA": "Avg_Salary"})
          .sort_values("Avg_Salary", ascending=True)
    )
    sal_role["Avg_Salary_Rounded"] = sal_role["Avg_Salary"].round(2)
    fig2 = px.bar(
        sal_role, x="Avg_Salary_Rounded", y="Job_Role", orientation="h",
        color="Avg_Salary_Rounded", color_continuous_scale="Greens",
        text="Avg_Salary_Rounded",
        labels={"Job_Role": "Job Role", "Avg_Salary_Rounded": "Avg Salary (LPA)"},
    )
    fig2.update_traces(textposition="outside")
    fig2.update_layout(
        plot_bgcolor="white", paper_bgcolor="white",
        coloraxis_showscale=False, height=420,
        margin=dict(l=10, r=30, t=20, b=10),
        font_family="Segoe UI",
    )
    st.plotly_chart(fig2, use_container_width=True)

# ─── ROW 2: SKILLS + TREND ────────────────────────────────────────────────────
col3, col4 = st.columns(2)

with col3:
    st.markdown('<p class="section-title">🔧 Top 10 Most In-Demand Skills</p>', unsafe_allow_html=True)
    top10 = skill_counts.head(10).sort_values("Count", ascending=True)
    fig3 = px.bar(
        top10, x="Count", y="Skill", orientation="h",
        color="Count", color_continuous_scale="Oranges",
        text="Count",
        labels={"Count": "Frequency", "Skill": "Skill"},
        hover_data={"Demand_Pct": True},
    )
    fig3.update_traces(textposition="outside")
    fig3.update_layout(
        plot_bgcolor="white", paper_bgcolor="white",
        coloraxis_showscale=False, height=420,
        margin=dict(l=10, r=30, t=20, b=10),
        font_family="Segoe UI",
    )
    st.plotly_chart(fig3, use_container_width=True)

with col4:
    st.markdown('<p class="section-title">📈 Year-wise Job Demand Trend</p>', unsafe_allow_html=True)
    year_data = (
        df.groupby("Year").size().reset_index(name="Postings")
          .sort_values("Year")
    )
    year_data["Year_str"] = year_data["Year"].astype(str)
    fig4 = px.line(
        year_data, x="Year_str", y="Postings",
        markers=True, text="Postings",
        labels={"Year_str": "Year", "Postings": "Job Postings"},
        color_discrete_sequence=["#3b82d4"],
    )
    fig4.update_traces(
        textposition="top center", textfont_size=13,
        line=dict(width=3), marker=dict(size=12),
    )
    fig4.add_traces(
        go.Scatter(
            x=year_data["Year_str"], y=year_data["Postings"],
            fill="tozeroy", fillcolor="rgba(59,130,212,0.08)",
            line_color="rgba(255,255,255,0)", showlegend=False,
        )
    )
    fig4.update_layout(
        plot_bgcolor="white", paper_bgcolor="white",
        height=420, margin=dict(l=10, r=30, t=20, b=10),
        font_family="Segoe UI", yaxis=dict(rangemode="tozero"),
    )
    st.plotly_chart(fig4, use_container_width=True)

# ─── ROW 3: SALARY RANGE + WORK MODE ─────────────────────────────────────────
col5, col6 = st.columns([2, 1])

with col5:
    st.markdown('<p class="section-title">📦 Salary Range by Job Role (Min–Avg–Max)</p>', unsafe_allow_html=True)
    sal_range = df.groupby("Job_Role").agg(
        Min_LPA=("Salary_Min_LPA", "mean"),
        Avg_LPA=("Salary_Avg_LPA", "mean"),
        Max_LPA=("Salary_Max_LPA", "mean"),
    ).reset_index().sort_values("Avg_LPA", ascending=False)
    sal_range = sal_range.melt(id_vars="Job_Role", var_name="Metric", value_name="Salary")
    fig5 = px.bar(
        sal_range, x="Job_Role", y="Salary", color="Metric",
        barmode="group",
        color_discrete_map={"Min_LPA": "#93c5fd", "Avg_LPA": "#3b82f6", "Max_LPA": "#1e3a8a"},
        labels={"Job_Role": "Job Role", "Salary": "Salary (LPA)"},
    )
    fig5.update_layout(
        plot_bgcolor="white", paper_bgcolor="white",
        height=380, xaxis_tickangle=-35,
        margin=dict(l=10, r=10, t=20, b=80),
        font_family="Segoe UI",
    )
    st.plotly_chart(fig5, use_container_width=True)

with col6:
    st.markdown('<p class="section-title">🏢 Work Mode Split</p>', unsafe_allow_html=True)
    wm = df["Work_Mode"].value_counts().reset_index()
    wm.columns = ["Work_Mode", "Count"]
    fig6 = px.pie(wm, values="Count", names="Work_Mode",
                  color_discrete_sequence=px.colors.qualitative.Set2,
                  hole=0.4)
    fig6.update_layout(
        plot_bgcolor="white", paper_bgcolor="white",
        height=380, margin=dict(l=0, r=0, t=20, b=20),
        font_family="Segoe UI",
    )
    st.plotly_chart(fig6, use_container_width=True)

# ─── ROW 4: EXPERIENCE LEVEL + HEATMAP ───────────────────────────────────────
col7, col8 = st.columns(2)

with col7:
    st.markdown('<p class="section-title">🎓 Avg Salary by Experience Level</p>', unsafe_allow_html=True)
    exp_sal = (
        df.groupby("Experience_Level")["Salary_Avg_LPA"].mean().reset_index()
          .rename(columns={"Salary_Avg_LPA": "Avg_Salary"})
          .sort_values("Avg_Salary", ascending=False)
    )
    fig7 = px.bar(
        exp_sal, x="Experience_Level", y="Avg_Salary",
        color="Avg_Salary", color_continuous_scale="Purples",
        text=exp_sal["Avg_Salary"].round(2),
        labels={"Experience_Level": "Experience Level", "Avg_Salary": "Avg Salary (LPA)"},
    )
    fig7.update_traces(textposition="outside")
    fig7.update_layout(
        plot_bgcolor="white", paper_bgcolor="white",
        coloraxis_showscale=False, height=380,
        margin=dict(l=10, r=10, t=20, b=20),
        font_family="Segoe UI",
    )
    st.plotly_chart(fig7, use_container_width=True)

with col8:
    st.markdown('<p class="section-title">🗺️ Job Demand: Year × Role Heatmap</p>', unsafe_allow_html=True)
    pivot_df = df.groupby(["Year", "Job_Role"]).size().reset_index(name="Postings")
    pivot = pivot_df.pivot(index="Year", columns="Job_Role", values="Postings").fillna(0)
    fig8 = px.imshow(
        pivot, color_continuous_scale="Blues", aspect="auto",
        text_auto=True, labels={"x": "Job Role", "y": "Year", "color": "Postings"},
    )
    fig8.update_layout(
        plot_bgcolor="white", paper_bgcolor="white",
        height=380, margin=dict(l=10, r=10, t=20, b=60),
        font_family="Segoe UI",
        xaxis_tickangle=-35,
    )
    st.plotly_chart(fig8, use_container_width=True)

# ─── ROW 5: SALARY KPI CARDS ─────────────────────────────────────────────────
st.markdown("---")
st.markdown("### 💡 Salary Statistics")
s1, s2, s3, s4, s5 = st.columns(5)
kpi_card(s1, f"{df['Salary_Avg_LPA'].mean():.2f} LPA",   "Overall Avg Salary",    "#3b82d4")
kpi_card(s2, f"{df['Salary_Min_LPA'].min():.1f} LPA",    "Lowest Salary",         "#ef4444")
kpi_card(s3, f"{df['Salary_Max_LPA'].max():.1f} LPA",    "Highest Salary",        "#10b981")
kpi_card(s4, f"{df['Salary_Avg_LPA'].median():.2f} LPA", "Median Salary",         "#f59e0b")
top_role = sal_role.sort_values("Avg_Salary", ascending=False).iloc[0]
kpi_card(s5, top_role["Job_Role"],                        "Highest-Paying Role",   "#7c5cd8")

# ─── RAW DATA TABLE ──────────────────────────────────────────────────────────
st.markdown("---")
with st.expander("📋 View Filtered Raw Data"):
    st.dataframe(df.reset_index(drop=True), use_container_width=True, height=300)
    st.caption(f"Showing {len(df):,} records after applying filters.")

# ─── FOOTER ──────────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(
    '<p style="text-align:center;color:#57606a;font-size:12px;">'
    'Job Scope, Career Demand & Skills Gap Analytics (2023–2025) · '
    'Dataset: 500 Job Postings · Salary in LPA (Lakhs Per Annum) · '
    'Made with IBM Bob</p>',
    unsafe_allow_html=True,
)
