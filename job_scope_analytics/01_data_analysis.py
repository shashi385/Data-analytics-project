# =============================================================================
# Job Scope, Career Demand and Skills Gap Analytics (2023–2025)
# FILE: 01_data_analysis.py
# DESCRIPTION: Complete data loading, cleaning, SQL analysis, EDA & visualizations
# =============================================================================

# ─── SECTION 0: IMPORTS ──────────────────────────────────────────────────────
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")          # non-interactive backend – safe for all envs
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns
import sqlite3
import os
import warnings

warnings.filterwarnings("ignore")

# ─── PATHS ───────────────────────────────────────────────────────────────────
DATASET_PATH = r"C:\Users\User\Downloads\job_scope_career_demand_skills_gap_2023_2025.xlsx"
OUTPUT_DIR   = os.path.join(os.path.dirname(__file__), "outputs")
os.makedirs(OUTPUT_DIR, exist_ok=True)

def save_fig(name):
    path = os.path.join(OUTPUT_DIR, name)
    plt.tight_layout()
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  → Saved: {path}")

# ─── COLOUR PALETTE ──────────────────────────────────────────────────────────
PALETTE  = sns.color_palette("Blues_d", 12)
ACCENT   = "#3b82d4"
BG_COLOR = "#f7f8fa"

print("=" * 70)
print(" Job Scope, Career Demand & Skills Gap Analytics (2023–2025)")
print("=" * 70)

# =============================================================================
# SECTION 1 — DATASET UNDERSTANDING
# =============================================================================
print("\n── SECTION 1: DATASET UNDERSTANDING ──────────────────────────────────")

df = pd.read_excel(DATASET_PATH, sheet_name="Job_Postings")
print(f"\nShape: {df.shape[0]} rows × {df.shape[1]} columns")
print(f"\nColumn names & dtypes:\n{df.dtypes.to_string()}")
print(f"\nFirst 3 rows:\n{df.head(3).to_string()}")
print(f"\nBasic statistics (numeric):\n{df.describe().to_string()}")

# Missing values
missing = df.isnull().sum()
print(f"\nMissing values per column:\n{missing[missing > 0].to_string() if missing.any() else 'None – dataset is complete.'}")

# Duplicates
dup_count = df.duplicated().sum()
print(f"\nDuplicate rows: {dup_count}")

# =============================================================================
# SECTION 2 — DATA CLEANING
# =============================================================================
print("\n── SECTION 2: DATA CLEANING ───────────────────────────────────────────")

# 2a. Drop true duplicates
before = len(df)
df.drop_duplicates(inplace=True)
print(f"  Duplicates removed: {before - len(df)}  |  Rows remaining: {len(df)}")

# 2b. Strip whitespace from string columns
str_cols = df.select_dtypes(include="object").columns
for col in str_cols:
    df[col] = df[col].astype(str).str.strip()

# 2c. Standardise categorical columns
for col in ["Job_Role", "Work_Mode", "Experience_Level", "Location", "Industry"]:
    if col in df.columns:
        df[col] = df[col].str.title().str.strip()

# 2d. Ensure Year is integer
df["Year"] = pd.to_numeric(df["Year"], errors="coerce").astype("Int64")

# 2e. Salary columns – numeric
for col in ["Salary_Min_LPA", "Salary_Max_LPA"]:
    df[col] = pd.to_numeric(df[col], errors="coerce")

# 2f. Derived columns
df["Salary_Avg_LPA"] = (df["Salary_Min_LPA"] + df["Salary_Max_LPA"]) / 2

# 2g. Handle remaining NaN in Salary_Avg_LPA
sal_median = df["Salary_Avg_LPA"].median()
df["Salary_Avg_LPA"].fillna(sal_median, inplace=True)

# 2h. Posting_Date – Excel serial number to date
if df["Posting_Date"].dtype in [np.float64, np.int64, object]:
    try:
        df["Posting_Date"] = pd.to_datetime(
            df["Posting_Date"].apply(
                lambda x: pd.Timestamp("1899-12-30") + pd.Timedelta(days=int(float(x)))
                if str(x).replace(".", "").isnumeric() else pd.NaT
            )
        )
    except Exception:
        pass

print("  Cleaning complete. Final shape:", df.shape)
print(f"  Salary_Avg_LPA derived – range: {df['Salary_Avg_LPA'].min():.2f} – {df['Salary_Avg_LPA'].max():.2f} LPA")

# =============================================================================
# SECTION 3 — SQL SETUP (in-memory SQLite)
# =============================================================================
print("\n── SECTION 3: SQL ANALYSIS (SQLite in-memory) ─────────────────────────")

conn = sqlite3.connect(":memory:")
df.to_sql("job_postings", conn, index=False, if_exists="replace")

def run_sql(label, query):
    result = pd.read_sql_query(query, conn)
    print(f"\n--- {label} ---")
    print(result.to_string(index=False))
    return result

# SQL 3a – Overview
run_sql("Total Records & Unique Roles", """
SELECT
    COUNT(*)                      AS Total_Records,
    COUNT(DISTINCT Job_Role)      AS Unique_Job_Roles,
    COUNT(DISTINCT Location)      AS Unique_Locations,
    COUNT(DISTINCT Work_Mode)     AS Unique_Work_Modes,
    COUNT(DISTINCT Experience_Level) AS Unique_Exp_Levels
FROM job_postings
""")

# SQL 3b – Career demand by job role (top 10)
df_demand = run_sql("Career Demand by Job Role (Top 10)", """
SELECT
    Job_Role,
    COUNT(*) AS Job_Postings,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM job_postings), 2) AS Pct_Share,
    ROUND(AVG(Salary_Avg_LPA), 2) AS Avg_Salary_LPA,
    MIN(Salary_Min_LPA)           AS Min_Salary_LPA,
    MAX(Salary_Max_LPA)           AS Max_Salary_LPA,
    SUM(Vacancies)                AS Total_Vacancies
FROM job_postings
GROUP BY Job_Role
ORDER BY Job_Postings DESC
LIMIT 10
""")

# SQL 3c – Average salary by job role
df_sal_role = run_sql("Avg Salary by Job Role (Ranked)", """
SELECT
    Job_Role,
    ROUND(AVG(Salary_Min_LPA), 2) AS Avg_Min_LPA,
    ROUND(AVG(Salary_Max_LPA), 2) AS Avg_Max_LPA,
    ROUND(AVG(Salary_Avg_LPA), 2) AS Avg_Salary_LPA,
    RANK() OVER (ORDER BY AVG(Salary_Avg_LPA) DESC) AS Salary_Rank
FROM job_postings
GROUP BY Job_Role
ORDER BY Avg_Salary_LPA DESC
""")

# SQL 3d – Overall salary KPIs
df_kpi = run_sql("Overall Salary KPIs", """
SELECT
    COUNT(*)                        AS Total_Postings,
    ROUND(AVG(Salary_Avg_LPA), 2)  AS Avg_Salary_LPA,
    MIN(Salary_Min_LPA)             AS Min_Salary_LPA,
    MAX(Salary_Max_LPA)             AS Max_Salary_LPA
FROM job_postings
""")

# SQL 3e – Year-wise demand
df_yearly = run_sql("Year-wise Job Demand", """
SELECT
    Year,
    COUNT(*) AS Job_Postings,
    SUM(Vacancies) AS Total_Vacancies,
    ROUND(AVG(Salary_Avg_LPA), 2) AS Avg_Salary_LPA
FROM job_postings
GROUP BY Year
ORDER BY Year
""")

# SQL 3f – Year-over-year growth via window function
run_sql("Year-over-Year Growth", """
WITH yearly AS (
    SELECT Year, COUNT(*) AS postings FROM job_postings GROUP BY Year
)
SELECT
    Year,
    postings,
    LAG(postings) OVER (ORDER BY Year) AS prev_year,
    ROUND(
        100.0 * (postings - LAG(postings) OVER (ORDER BY Year))
              / LAG(postings) OVER (ORDER BY Year),
        2
    ) AS YoY_Growth_Pct
FROM yearly
ORDER BY Year
""")

# SQL 3g – Work-mode distribution
run_sql("Work Mode Distribution", """
SELECT
    Work_Mode,
    COUNT(*) AS Postings,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM job_postings), 2) AS Pct
FROM job_postings
GROUP BY Work_Mode
ORDER BY Postings DESC
""")

# SQL 3h – Experience level distribution
run_sql("Experience Level Distribution", """
SELECT
    Experience_Level,
    COUNT(*) AS Postings,
    ROUND(AVG(Salary_Avg_LPA), 2) AS Avg_Salary_LPA
FROM job_postings
GROUP BY Experience_Level
ORDER BY Avg_Salary_LPA DESC
""")

# SQL 3i – Top 5 companies by postings
run_sql("Top 5 Companies by Postings", """
SELECT Company, COUNT(*) AS Postings
FROM job_postings
GROUP BY Company
ORDER BY Postings DESC
LIMIT 5
""")

# SQL 3j – CASE statement: salary band categorization
run_sql("Salary Band Categorization", """
SELECT
    CASE
        WHEN Salary_Avg_LPA < 5  THEN '< 5 LPA (Entry)'
        WHEN Salary_Avg_LPA < 10 THEN '5–10 LPA (Mid)'
        WHEN Salary_Avg_LPA < 15 THEN '10–15 LPA (Senior)'
        ELSE '15+ LPA (Expert)'
    END AS Salary_Band,
    COUNT(*) AS Postings,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM job_postings), 2) AS Pct
FROM job_postings
GROUP BY Salary_Band
ORDER BY MIN(Salary_Avg_LPA)
""")

# =============================================================================
# SECTION 4 — PYTHON ANALYSIS: SKILLS EXTRACTION
# =============================================================================
print("\n── SECTION 4: SKILLS EXTRACTION ───────────────────────────────────────")

skills_series = (
    df["Required_Skills"]
    .dropna()
    .str.split(",")
    .explode()
    .str.strip()
    .str.title()
)

skill_counts = skills_series.value_counts().reset_index()
skill_counts.columns = ["Skill", "Count"]
skill_counts["Demand_Pct"] = (skill_counts["Count"] / skill_counts["Count"].sum() * 100).round(2)
top10_skills = skill_counts.head(10)

print(f"\nTotal unique skills: {skill_counts['Skill'].nunique()}")
print(f"\nTop 10 In-Demand Skills:\n{top10_skills.to_string(index=False)}")

# =============================================================================
# SECTION 5 — VISUALIZATIONS
# =============================================================================
print("\n── SECTION 5: VISUALIZATIONS ──────────────────────────────────────────")

# ── Helper to style axes ──────────────────────────────────────────────────────
def style_ax(ax, title, xlabel="", ylabel=""):
    ax.set_title(title, fontsize=14, fontweight="bold", pad=12)
    ax.set_xlabel(xlabel, fontsize=11)
    ax.set_ylabel(ylabel, fontsize=11)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_facecolor(BG_COLOR)

# ─ 5A. Career Demand by Job Role (Horizontal Bar) ────────────────────────────
print("\n  Generating: career_demand_by_role.png")
demand_data = (
    df.groupby("Job_Role")
      .size()
      .reset_index(name="Postings")
      .sort_values("Postings", ascending=True)
)
fig, ax = plt.subplots(figsize=(10, 7))
fig.patch.set_facecolor("white")
bars = ax.barh(demand_data["Job_Role"], demand_data["Postings"],
               color=sns.color_palette("Blues_d", len(demand_data)), edgecolor="white")
for bar in bars:
    ax.text(bar.get_width() + 0.4, bar.get_y() + bar.get_height() / 2,
            f"{int(bar.get_width())}", va="center", fontsize=9)
style_ax(ax, "Career Demand by Job Role", "Number of Job Postings", "Job Role")
save_fig("career_demand_by_role.png")

# ─ 5B. Average Salary by Job Role (Horizontal Bar) ───────────────────────────
print("  Generating: avg_salary_by_role.png")
sal_data = (
    df.groupby("Job_Role")["Salary_Avg_LPA"]
      .mean()
      .reset_index()
      .rename(columns={"Salary_Avg_LPA": "Avg_Salary"})
      .sort_values("Avg_Salary", ascending=True)
)
fig, ax = plt.subplots(figsize=(10, 7))
fig.patch.set_facecolor("white")
bars = ax.barh(sal_data["Job_Role"], sal_data["Avg_Salary"],
               color=sns.color_palette("Greens_d", len(sal_data)), edgecolor="white")
for bar in bars:
    ax.text(bar.get_width() + 0.05, bar.get_y() + bar.get_height() / 2,
            f"{bar.get_width():.2f}", va="center", fontsize=9)
style_ax(ax, "Average Salary by Job Role (LPA)", "Average Salary (LPA)", "Job Role")
save_fig("avg_salary_by_role.png")

# ─ 5C. Top 10 In-Demand Skills (Horizontal Bar) ───────────────────────────────
print("  Generating: top10_skills.png")
fig, ax = plt.subplots(figsize=(10, 7))
fig.patch.set_facecolor("white")
top10_sorted = top10_skills.sort_values("Count", ascending=True)
bars = ax.barh(top10_sorted["Skill"], top10_sorted["Count"],
               color=sns.color_palette("Oranges_d", 10), edgecolor="white")
for bar in bars:
    ax.text(bar.get_width() + 1, bar.get_y() + bar.get_height() / 2,
            f"{int(bar.get_width())}", va="center", fontsize=9)
style_ax(ax, "Top 10 Most In-Demand Skills", "Frequency in Job Postings", "Skill")
save_fig("top10_skills.png")

# ─ 5D. Year-wise Job Demand Trend (Line Chart) ───────────────────────────────
print("  Generating: yearwise_trend.png")
year_data = df.groupby("Year").size().reset_index(name="Postings").sort_values("Year")
fig, ax = plt.subplots(figsize=(9, 5))
fig.patch.set_facecolor("white")
ax.plot(year_data["Year"].astype(str), year_data["Postings"],
        marker="o", markersize=10, linewidth=2.5, color=ACCENT)
for _, row in year_data.iterrows():
    ax.annotate(f"{int(row['Postings'])}", (str(int(row["Year"])), row["Postings"]),
                textcoords="offset points", xytext=(0, 12),
                ha="center", fontsize=12, fontweight="bold", color=ACCENT)
ax.fill_between(year_data["Year"].astype(str), year_data["Postings"],
                alpha=0.12, color=ACCENT)
style_ax(ax, "Year-wise Job Demand Trend (2023–2025)",
         "Year", "Number of Job Postings")
ax.set_ylim(0, year_data["Postings"].max() * 1.25)
save_fig("yearwise_trend.png")

# ─ 5E. Salary Distribution (Box Plot by Role) ────────────────────────────────
print("  Generating: salary_boxplot.png")
fig, ax = plt.subplots(figsize=(12, 7))
fig.patch.set_facecolor("white")
order = df.groupby("Job_Role")["Salary_Avg_LPA"].median().sort_values(ascending=False).index
sns.boxplot(data=df, x="Job_Role", y="Salary_Avg_LPA", order=order,
            palette="Blues", ax=ax)
ax.set_xticklabels(ax.get_xticklabels(), rotation=40, ha="right", fontsize=9)
style_ax(ax, "Salary Distribution by Job Role", "Job Role", "Avg Salary (LPA)")
save_fig("salary_boxplot.png")

# ─ 5F. Work Mode Distribution (Pie) ─────────────────────────────────────────
print("  Generating: work_mode_pie.png")
wm = df["Work_Mode"].value_counts()
fig, ax = plt.subplots(figsize=(7, 7))
fig.patch.set_facecolor("white")
ax.pie(wm.values, labels=wm.index, autopct="%1.1f%%",
       colors=sns.color_palette("Set2", len(wm)), startangle=140,
       wedgeprops={"edgecolor": "white", "linewidth": 1.5})
ax.set_title("Work Mode Distribution", fontsize=14, fontweight="bold")
save_fig("work_mode_pie.png")

# ─ 5G. Experience Level vs Avg Salary (Bar) ──────────────────────────────────
print("  Generating: exp_level_salary.png")
exp_sal = (
    df.groupby("Experience_Level")["Salary_Avg_LPA"]
      .mean()
      .reset_index()
      .sort_values("Salary_Avg_LPA", ascending=False)
)
fig, ax = plt.subplots(figsize=(8, 5))
fig.patch.set_facecolor("white")
sns.barplot(data=exp_sal, x="Experience_Level", y="Salary_Avg_LPA",
            palette="Purples_d", ax=ax)
for p in ax.patches:
    ax.annotate(f"{p.get_height():.2f}", (p.get_x() + p.get_width() / 2, p.get_height()),
                ha="center", va="bottom", fontsize=10, fontweight="bold")
style_ax(ax, "Avg Salary by Experience Level",
         "Experience Level", "Avg Salary (LPA)")
save_fig("exp_level_salary.png")

# ─ 5H. Year × Role Heatmap ───────────────────────────────────────────────────
print("  Generating: year_role_heatmap.png")
pivot = df.groupby(["Year", "Job_Role"]).size().unstack(fill_value=0)
fig, ax = plt.subplots(figsize=(14, 5))
fig.patch.set_facecolor("white")
sns.heatmap(pivot, annot=True, fmt="d", cmap="Blues", linewidths=0.5,
            linecolor="white", ax=ax)
ax.set_title("Job Postings: Year × Role Heatmap", fontsize=14, fontweight="bold")
ax.set_xlabel("Job Role", fontsize=11)
ax.set_ylabel("Year", fontsize=11)
plt.xticks(rotation=35, ha="right", fontsize=9)
save_fig("year_role_heatmap.png")

# ─ 5I. KPI Summary figure ────────────────────────────────────────────────────
print("  Generating: kpi_summary.png")
total_postings  = len(df)
avg_salary      = df["Salary_Avg_LPA"].mean()
min_salary      = df["Salary_Min_LPA"].min()
max_salary      = df["Salary_Max_LPA"].max()
median_salary   = df["Salary_Avg_LPA"].median()
unique_roles    = df["Job_Role"].nunique()
unique_skills   = skills_series.nunique()

kpis = [
    ("Total Job Postings",    f"{total_postings:,}",       "#3b82d4"),
    ("Avg Salary (LPA)",      f"{avg_salary:.2f}",         "#10b981"),
    ("Unique Job Roles",      f"{unique_roles}",           "#7c5cd8"),
    ("Unique Skills",         f"{unique_skills}",          "#f59e0b"),
    ("Min Salary (LPA)",      f"{min_salary:.1f}",         "#ef4444"),
    ("Max Salary (LPA)",      f"{max_salary:.1f}",         "#06b6d4"),
    ("Median Salary (LPA)",   f"{median_salary:.2f}",      "#84cc16"),
]

fig, axes = plt.subplots(1, len(kpis), figsize=(18, 3))
fig.patch.set_facecolor("white")
for ax, (label, value, color) in zip(axes, kpis):
    ax.set_facecolor(color)
    ax.text(0.5, 0.65, value, ha="center", va="center", fontsize=20,
            fontweight="bold", color="white", transform=ax.transAxes)
    ax.text(0.5, 0.25, label, ha="center", va="center", fontsize=9,
            color="white", alpha=0.9, transform=ax.transAxes, wrap=True)
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)
fig.suptitle("Job Scope Analytics – Key Performance Indicators", fontsize=14, fontweight="bold", y=1.05)
save_fig("kpi_summary.png")

# =============================================================================
# SECTION 6 — PRINT FINAL SUMMARY STATS
# =============================================================================
print("\n── SECTION 6: FINAL SUMMARY STATS ────────────────────────────────────")
print(f"\n  Total Job Postings   : {total_postings}")
print(f"  Avg Salary (LPA)     : {avg_salary:.2f}")
print(f"  Min Salary (LPA)     : {min_salary:.2f}")
print(f"  Max Salary (LPA)     : {max_salary:.2f}")
print(f"  Median Salary (LPA)  : {median_salary:.2f}")
print(f"  Unique Job Roles     : {unique_roles}")
print(f"  Unique Skills        : {unique_skills}")
print(f"\n  Year-wise demand:")
for _, row in df.groupby("Year").size().reset_index(name="n").iterrows():
    print(f"    {int(row['Year'])}: {int(row['n'])} postings")

print(f"\n  Top 3 highest-paying roles:")
for _, r in sal_data.sort_values("Avg_Salary", ascending=False).head(3).iterrows():
    print(f"    {r['Job_Role']}: {r['Avg_Salary']:.2f} LPA")

print(f"\n  Top 3 most demanded roles:")
for _, r in demand_data.sort_values("Postings", ascending=False).head(3).iterrows():
    print(f"    {r['Job_Role']}: {int(r['Postings'])} postings")

print(f"\n  Top 3 in-demand skills:")
for _, r in top10_skills.head(3).iterrows():
    print(f"    {r['Skill']}: {int(r['Count'])} ({r['Demand_Pct']}%)")

conn.close()
print("\n✅  01_data_analysis.py complete. Check the 'outputs/' folder for charts.")
