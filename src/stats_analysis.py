from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

PROC_DIR = Path("data/processed")
TX_PATH = PROC_DIR / "transactions_enriched.parquet"
CI_PATH = PROC_DIR / "course_instructor_grain.parquet"
OUT_DIR = PROC_DIR / "stats"


def kruskal_table(df: pd.DataFrame, group_col: str, value_col: str) -> dict:
    groups = [
        g[value_col].dropna().to_numpy()
        for _, g in df.groupby(group_col, observed=False)
        if len(g[value_col].dropna()) > 0
    ]
    if len(groups) < 2:
        return {"group_col": group_col, "value_col": value_col, "n_groups": len(groups)}
    stat, p_val = stats.kruskal(*groups)
    n_total = sum(len(g) for g in groups)
    eps_sq = (stat - len(groups) + 1) / max(n_total - len(groups), 1)
    return {
        "group_col": group_col,
        "value_col": value_col,
        "n_groups": len(groups),
        "kruskal_h": round(float(stat), 4),
        "p_value": float(p_val),
        "epsilon_sq": round(float(eps_sq), 4),
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    tx_df = pd.read_parquet(TX_PATH)
    ci_df = pd.read_parquet(CI_PATH)

    # 1. Non-parametric group comparisons (course & instructor grain)
    tests = [
        kruskal_table(ci_df, "CourseCategory", "CourseRating"),
        kruskal_table(ci_df, "CourseLevel", "CourseRating"),
        kruskal_table(ci_df, "Gender", "TeacherRating"),
        kruskal_table(ci_df, "Expertise", "TeacherRating"),
        kruskal_table(tx_df, "CourseCategory", "Amount"),
        kruskal_table(tx_df, "CourseType", "Amount"),
    ]
    tests_df = pd.DataFrame(tests)
    tests_df.to_csv(OUT_DIR / "kruskal_tests.csv", index=False)
    print("=== Kruskal-Wallis Tests ===")
    print(tests_df.to_string(index=False))

    # 2. Top instructors by transaction volume (checks the 'High' tier concentration)
    top_teachers = (
        tx_df.groupby(["TeacherID", "TeacherName", "Expertise", "YearsOfExperience", "TeacherRating"], as_index=False)
        .agg(
            transactions=("TransactionID", "count"),
            unique_courses=("CourseID", "nunique"),
            revenue=("Amount", "sum"),
        )
        .sort_values("transactions", ascending=False)
    )
    top_teachers.to_csv(OUT_DIR / "teacher_volume_ranking.csv", index=False)
    print("\n=== Top 5 Teachers by Transaction Volume ===")
    print(top_teachers.head(5).to_string(index=False))

    # 3. Expertise demand vs. quality matrix
    expertise_matrix = (
        tx_df.groupby("Expertise", as_index=False)
        .agg(
            transactions=("TransactionID", "count"),
            revenue=("Amount", "sum"),
            avg_teacher_rating=("TeacherRating", "mean"),
            avg_course_rating=("CourseRating", "mean"),
        )
        .sort_values("transactions", ascending=False)
    )
    expertise_matrix.to_csv(OUT_DIR / "expertise_matrix.csv", index=False)
    print("\n=== Expertise Demand vs. Quality ===")
    print(expertise_matrix.to_string(index=False))


if __name__ == "__main__":
    main()