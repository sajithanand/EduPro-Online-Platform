from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

PROC_DIR = Path("data/processed")
TX_PATH = PROC_DIR / "transactions_enriched.parquet"
CI_PATH = PROC_DIR / "course_instructor_grain.parquet"
OUT_DIR = Path("data/processed/kpis")


def _resolve_col(df: pd.DataFrame, candidates: list[str], label: str) -> str:
    """Return the first matching column name (case-insensitive)."""
    lower_map = {c.lower(): c for c in df.columns}
    for cand in candidates:
        if cand.lower() in lower_map:
            return lower_map[cand.lower()]
    raise KeyError(f"Could not find {label} column. Available: {list(df.columns)}")


def _weighted_mean(values: pd.Series, weights: pd.Series) -> float:
    mask = values.notna() & weights.notna() & (weights > 0)
    if not mask.any():
        return float("nan")
    return float(np.average(values[mask], weights=weights[mask]))


def compute_kpis(tx_df: pd.DataFrame, ci_df: pd.DataFrame) -> dict:
    teacher_id_col = _resolve_col(ci_df, ["TeacherID", "teacher_id"], "TeacherID")
    course_id_col = _resolve_col(ci_df, ["CourseID", "course_id"], "CourseID")
    t_rating_col = _resolve_col(
        ci_df, ["TeacherRating", "teacher_rating", "InstructorRating"], "TeacherRating"
    )
    c_rating_col = _resolve_col(
        ci_df, ["CourseRating", "course_rating"], "CourseRating"
    )
    exp_col = _resolve_col(
        ci_df, ["YearsOfExperience", "Experience", "years_of_experience"], "YearsOfExperience"
    )
    enroll_col = _resolve_col(
        ci_df, ["EnrollmentCount", "enrollments", "tx_count"], "EnrollmentCount"
    )

    # 1. Rating averages (unweighted pair/entity vs enrollment-weighted)
    avg_teacher_unweighted = float(ci_df.groupby(teacher_id_col)[t_rating_col].mean().mean())
    avg_teacher_weighted = _weighted_mean(ci_df[t_rating_col], ci_df[enroll_col])

    avg_course_unweighted = float(ci_df.groupby(course_id_col)[c_rating_col].mean().mean())
    avg_course_weighted = _weighted_mean(ci_df[c_rating_col], ci_df[enroll_col])

    # 2. Rating Consistency Index per instructor (shrinkage-guarded 0-100 scale)
    t_spread = (
        ci_df.groupby(teacher_id_col, as_index=False)
        .agg(
            n_pairs=(course_id_col, "nunique"),
            total_enrollments=(enroll_col, "sum"),
            mean_teacher_rating=(t_rating_col, "mean"),
            std_teacher_rating=(t_rating_col, "std"),
            mean_course_rating=(c_rating_col, "mean"),
            std_course_rating=(c_rating_col, "std"),
        )
    )
    t_spread["std_teacher_rating"] = t_spread["std_teacher_rating"].fillna(0.0)
    # Normalize dispersion assuming a 5-point scale max spread (~2.5) and apply sample guard
    dispersion_penalty = np.clip(t_spread["std_teacher_rating"] / 2.5, 0.0, 1.0)
    sample_confidence = t_spread["n_pairs"] / (t_spread["n_pairs"] + 2.0)
    t_spread["rating_consistency_index"] = np.round(
        (1.0 - dispersion_penalty) * sample_confidence * 100.0, 2
    )

    # 3. Experience Impact Score (tenure vs instructor & course ratings)
    exp_clean = ci_df[[exp_col, t_rating_col, c_rating_col]].dropna()
    t_pearson_r, t_pearson_p = stats.pearsonr(exp_clean[exp_col], exp_clean[t_rating_col])
    t_spearman_rho, t_spearman_p = stats.spearmanr(exp_clean[exp_col], exp_clean[t_rating_col])
    c_pearson_r, c_pearson_p = stats.pearsonr(exp_clean[exp_col], exp_clean[c_rating_col])

    # 4. Enrollment Influence Ratio (High / Mid / Low instructor rating tiers)
    tx_t_col = _resolve_col(tx_df, ["TeacherID", "teacher_id"], "TeacherID")
    tx_r_col = _resolve_col(
        tx_df, ["TeacherRating", "teacher_rating", "InstructorRating"], "TeacherRating"
    )
    tx_c_col = _resolve_col(tx_df, ["CourseID", "course_id"], "CourseID")

    tier_df = tx_df[[tx_t_col, tx_c_col, tx_r_col]].dropna().copy()
    tier_df["rating_tier"] = pd.qcut(
        tier_df[tx_r_col], q=3, labels=["Low", "Mid", "High"], duplicates="drop"
    )
    tier_summary = (
        tier_df.groupby("rating_tier", observed=False)
        .agg(
            transactions=(tx_c_col, "count"),
            unique_courses=(tx_c_col, "nunique"),
            unique_teachers=(tx_t_col, "nunique"),
        )
    )
    tier_summary["tx_per_course"] = (
        tier_summary["transactions"] / tier_summary["unique_courses"].replace(0, np.nan)
    )

    high_vol = float(tier_summary.loc["High", "tx_per_course"]) if "High" in tier_summary.index else np.nan
    low_vol = float(tier_summary.loc["Low", "tx_per_course"]) if "Low" in tier_summary.index else np.nan
    enrollment_influence_ratio = (
        round(high_vol / low_vol, 3) if low_vol and not np.isnan(low_vol) else np.nan
    )

    return {
        "summary": {
            "avg_teacher_rating_unweighted": round(avg_teacher_unweighted, 4),
            "avg_teacher_rating_weighted": round(avg_teacher_weighted, 4),
            "avg_course_rating_unweighted": round(avg_course_unweighted, 4),
            "avg_course_rating_weighted": round(avg_course_weighted, 4),
            "mean_rating_consistency_index": round(float(t_spread["rating_consistency_index"].mean()), 2),
            "experience_teacher_pearson_r": round(float(t_pearson_r), 4),
            "experience_teacher_pearson_p": float(t_pearson_p),
            "experience_teacher_spearman_rho": round(float(t_spearman_rho), 4),
            "experience_teacher_spearman_p": float(t_spearman_p),
            "experience_course_pearson_r": round(float(c_pearson_r), 4),
            "experience_course_pearson_p": float(c_pearson_p),
            "enrollment_influence_ratio_high_vs_low": enrollment_influence_ratio,
        },
        "teacher_kpis": t_spread.sort_values(
            ["rating_consistency_index", "total_enrollments"], ascending=[False, False]
        ),
        "tier_summary": tier_summary.reset_index(),
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    tx_df = pd.read_parquet(TX_PATH)
    ci_df = pd.read_parquet(CI_PATH)

    results = compute_kpis(tx_df, ci_df)

    print("=== Core KPI Summary ===")
    for k, v in results["summary"].items():
        print(f"{k}: {v}")

    print("\n=== Enrollment Influence by Rating Tier ===")
    print(results["tier_summary"].to_string(index=False))

    results["teacher_kpis"].to_csv(OUT_DIR / "teacher_kpis.csv", index=False)
    results["tier_summary"].to_csv(OUT_DIR / "tier_summary.csv", index=False)
    pd.DataFrame([results["summary"]]).to_csv(OUT_DIR / "kpi_summary.csv", index=False)
    print(f"\nSaved KPI tables to {OUT_DIR.resolve()}")


if __name__ == "__main__":
    main()