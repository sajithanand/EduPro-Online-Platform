# EduPro Instructor Performance & Course Quality Evaluation
End-to-end data pipeline, statistical analysis, Streamlit dashboard, and evaluation reports for EduPro (60 teachers, 60 courses, 10,000 transactions).
## Execution Order
1. `python src/ingest_validate.py`
2. `python src/kpis.py`
3. `python src/stats_analysis.py`
4. `streamlit run app/streamlit_app.py`
## Key Artifacts
- `data/processed/` — Dual-grain Parquet tables, KPI summaries, and Kruskal-Wallis tables.
- `app/streamlit_app.py` — Interactive dashboard with filters, leaderboard, OLS scatter, and heatmap.
- `reports/research_paper.md` — Technical paper, effect sizes, and limitations.
- `reports/exec_summary_gov.md` — Policy/procurement brief.
