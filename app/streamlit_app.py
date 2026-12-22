from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="EduPro Performance & Quality", layout="wide")

BASE = Path(__file__).resolve().parent.parent
PROC = BASE / "data" / "processed"


@st.cache_data
def load_data():
    tx = pd.read_csv(PROC / "transactions_enriched.csv")
    ci = pd.read_csv(PROC / "course_instructor_grain.csv")
    kpi_summary = pd.read_csv(PROC / "kpis" / "kpi_summary.csv")
    kruskal = pd.read_csv(PROC / "stats" / "kruskal_tests.csv")
    expertise = pd.read_csv(PROC / "stats" / "expertise_matrix.csv")
    volume = pd.read_csv(PROC / "stats" / "teacher_volume_ranking.csv")
    return tx, ci, kpi_summary, kruskal, expertise, volume


def render_table(df: pd.DataFrame) -> None:
    """Render a small HTML table without Streamlit's PyArrow dataframe serializer."""
    st.markdown(df.to_html(index=False, escape=True, border=0), unsafe_allow_html=True)


tx, ci, kpi_summary, kruskal, expertise, volume = load_data()

st.title("EduPro Instructor Performance & Course Quality")
st.caption("Backed by validated CSV data grains and precomputed KPI/statistical tables.")

# Sidebar filters
exp_opts = sorted(tx["Expertise"].dropna().unique())
cat_opts = sorted(tx["CourseCategory"].dropna().unique())
lvl_opts = sorted(tx["CourseLevel"].dropna().unique())

sel_exp = st.sidebar.multiselect("Expertise", exp_opts, default=exp_opts)
sel_cat = st.sidebar.multiselect("Course Category", cat_opts, default=cat_opts)
sel_lvl = st.sidebar.multiselect("Course Level", lvl_opts, default=lvl_opts)
min_tx = st.sidebar.slider("Min Transactions (Leaderboard)", 1, 500, 50)

f_tx = tx[
    tx["Expertise"].isin(sel_exp)
    & tx["CourseCategory"].isin(sel_cat)
    & tx["CourseLevel"].isin(sel_lvl)
]
f_ci = ci[
    ci["Expertise"].isin(sel_exp)
    & ci["CourseCategory"].isin(sel_cat)
    & ci["CourseLevel"].isin(sel_lvl)
]

if f_tx.empty:
    st.warning("No rows match the current filter combination. Widen your sidebar selection.")
    st.stop()

# Top KPI row
c1, c2, c3, c4 = st.columns(4)
c1.metric("Transactions", f"{len(f_tx):,}")
c2.metric("Total Revenue", f"${f_tx['Amount'].sum():,.0f}")
c3.metric("Avg Teacher Rating", f"{f_ci['TeacherRating'].mean():.2f}")
c4.metric("Avg Course Rating", f"{f_ci['CourseRating'].mean():.2f}")

tab1, tab2, tab3 = st.tabs(["Leaderboard & Concentration", "Experience vs. Rating", "Category & Effect Sizes"])

with tab1:
    lb = (
        f_tx.groupby(["TeacherID", "TeacherName", "Expertise", "TeacherRating"], as_index=False)
        .agg(transactions=("TransactionID", "count"), revenue=("Amount", "sum"))
    )
    lb = lb[lb["transactions"] >= min_tx].sort_values("transactions", ascending=False)
    render_table(lb)

    fig_conc = px.bar(
        volume.head(10),
        x="TeacherName",
        y="transactions",
        color="Expertise",
        title="Top 10 Instructors by Transaction Volume (Concentration Check)",
    )
    st.plotly_chart(fig_conc, width="stretch")

with tab2:
    fig_scatter = px.scatter(
        f_ci.drop_duplicates("TeacherID"),
        x="YearsOfExperience",
        y="TeacherRating",
        color="Expertise",
        hover_data=["TeacherName"],
        trendline="ols",
        title="Years of Experience vs. Teacher Rating",
    )
    st.plotly_chart(fig_scatter, width="stretch")

with tab3:
    heat = f_tx.pivot_table(
        index="CourseCategory", columns="CourseLevel", values="CourseRating", aggfunc="mean"
    )
    st.plotly_chart(
        px.imshow(heat, text_auto=".2f", aspect="auto", title="Mean Course Rating Heatmap"),
        width="stretch",
    )
    st.subheader("Kruskal-Wallis Effect Sizes (Full Dataset)")
    render_table(kruskal)