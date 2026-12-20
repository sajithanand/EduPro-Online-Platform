# EduPro: Instructor Performance & Course Quality Evaluation

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Dashboard-Streamlit-FF4B4B.svg)](https://streamlit.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

An end-to-end statistical evaluation pipeline and interactive Streamlit dashboard analyzing **10,000 course transactions** on the EduPro online learning platform. This project investigates whether higher instructor ratings actually drive enrollment volume, isolates the primary statistical drivers of pricing and faculty ratings, and surfaces instructor concentration risks for institutional governance.

> **Live Demo:** `[Add your Streamlit Community Cloud URL here once deployed]`

---

## Key Findings at a Glance

| Evaluation Dimension | Metric / Driver | Verified Result | Strategic Takeaway |
| :--- | :--- | :--- | :--- |
| **Enrollment Influence Ratio (EIR)** | High-tier vs. Low-tier tx/course | **`0.986`** (`55.65` vs `56.42` tx/course) | Higher instructor ratings alone **do not** lift per-course enrollment volume. |
| **Pricing Variance Driver** | `CourseType` → `Amount` | **$\epsilon^2 = 0.9370$** (93.7% variance) | Delivery tier pricing dominates spend; `CourseCategory` accounts for $\epsilon^2 = 0.2299$. |
| **Instructor Rating Driver** | `Expertise` → `TeacherRating` | **$\epsilon^2 = 0.4306$** (43.1% variance) | Domain expertise is the primary rating factor; `Gender` shows a small signal ($\epsilon^2 = 0.0304$) requiring tenure/domain controls. |
| **Pareto Concentration Risk** | Top 2 instructors' volume share | **`6,086 / 10,000` (`60.86%`)** | Heavy single-point dependency on **Yolanda Levine** (`TC00042`, `3,061` tx) and **Kimberly Miller** (`TC00040`, `3,025` tx). |
| **Remediation Priority** | Lowest-performing domain | **`Business`** (`1.95` avg rating, `258` tx) | Trails across both faculty rating quality and transaction volume. |

---

## Pipeline Architecture

The repository separates ingestion, KPI aggregation, non-parametric statistical testing, and presentation into modular stages:

```text
data/raw/edupro_data.xlsx
        │
        ▼
src/ingest_validate.py   ──► Schema enforcement, type normalization, data integrity checks
        │
        ▼
src/kpis.py              ──► Dual-grain KPI tables (course-level & transaction-level), EIR calculation
        │
        ▼
src/stats_analysis.py    ──► Kruskal-Wallis H tests, epsilon-squared (ε²) effect sizes, concentration rankings
        │
        ├──► data/processed/        (Generated CSV/Parquet artifacts; ignored in Git)
        ├──► reports/               (Research paper & executive governance summary)
        └──► app/streamlit_app.py   (Interactive 3-tab Plotly + Streamlit dashboard)
