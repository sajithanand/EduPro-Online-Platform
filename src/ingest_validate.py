from pathlib import Path
import pandas as pd

RAW_PATH = Path("data/raw/edupro_data.xlsx")
OUT_DIR = Path("data/processed")
OUT_DIR.mkdir(parents=True, exist_ok=True)


def load_sheets(path: Path) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Load Teachers, Courses, and Transactions sheets from Excel."""
    if not path.exists():
        raise FileNotFoundError(f"Missing workbook at {path.resolve()}")

    xl = pd.ExcelFile(path)
    print("Sheets found:", xl.sheet_names)

    # Match sheet names case-insensitively to avoid brittle failures
    name_map = {s.strip().lower(): s for s in xl.sheet_names}
    teachers = pd.read_excel(xl, sheet_name=name_map["teachers"])
    courses = pd.read_excel(xl, sheet_name=name_map["courses"])
    transactions = pd.read_excel(xl, sheet_name=name_map["transactions"])
    return teachers, courses, transactions


def audit_table(name: str, df: pd.DataFrame, pk: str) -> None:
    """Report row/column counts, missing values, and primary-key duplicates."""
    print(f"\n=== Audit: {name} ({df.shape[0]} rows x {df.shape[1]} cols) ===")
    nulls = df.isna().sum()
    nulls = nulls[nulls > 0]
    print("Nulls:", nulls.to_dict() if not nulls.empty else "None")

    if pk in df.columns:
        dup_count = int(df[pk].duplicated().sum())
        print(f"Duplicate {pk}: {dup_count}")
    else:
        print(f"WARNING: '{pk}' missing. Columns: {list(df.columns)}")


def main() -> None:
    teachers, courses, transactions = load_sheets(RAW_PATH)

    for df in (teachers, courses, transactions):
        df.columns = df.columns.str.strip()

    audit_table("Teachers", teachers, "TeacherID")
    audit_table("Courses", courses, "CourseID")
    audit_table("Transactions", transactions, "TransactionID")

    # Foreign-key integrity checks
    orphan_teachers = sorted(
        set(transactions["TeacherID"].dropna()) - set(teachers["TeacherID"].dropna())
    )
    orphan_courses = sorted(
        set(transactions["CourseID"].dropna()) - set(courses["CourseID"].dropna())
    )
    print(f"\nOrphan TeacherIDs: {len(orphan_teachers)}")
    print(f"Orphan CourseIDs:  {len(orphan_courses)}")

    # Deduplicate exact transaction keys (keep first; log count for report caveats)
    before_tx = len(transactions)
    tx_clean = transactions.drop_duplicates(subset=["TransactionID"]).copy()
    print(f"Transactions deduplicated: {before_tx} -> {len(tx_clean)}")

    # Grain 1: Transaction-level table (enrollment volume & demand analysis)
    tx_enriched = tx_clean.merge(
        courses, on="CourseID", how="left", suffixes=("", "_course")
    ).merge(
        teachers, on="TeacherID", how="left", suffixes=("", "_teacher")
    )

    # Grain 2: Course-Instructor pair table (rating averages without volume skew)
    ci_grain = (
        tx_clean.groupby(["CourseID", "TeacherID"], as_index=False)
        .agg(EnrollmentCount=("TransactionID", "count"))
        .merge(courses, on="CourseID", how="left")
        .merge(teachers, on="TeacherID", how="left")
    )

    tx_path = OUT_DIR / "transactions_enriched.parquet"
    ci_path = OUT_DIR / "course_instructor_grain.parquet"
    tx_csv_path = OUT_DIR / "transactions_enriched.csv"
    ci_csv_path = OUT_DIR / "course_instructor_grain.csv"
    tx_enriched.to_parquet(tx_path, index=False)
    ci_grain.to_parquet(ci_path, index=False)
    tx_enriched.to_csv(tx_csv_path, index=False)
    ci_grain.to_csv(ci_csv_path, index=False)

    # Save a compact JSON/text audit summary for your paper's data-quality section
    audit_summary = [
        f"teachers_rows={len(teachers)}",
        f"courses_rows={len(courses)}",
        f"transactions_raw={before_tx}",
        f"transactions_clean={len(tx_clean)}",
        f"orphan_teachers={len(orphan_teachers)}",
        f"orphan_courses={len(orphan_courses)}",
        f"course_instructor_pairs={len(ci_grain)}",
    ]
    (OUT_DIR / "audit_summary.txt").write_text("\n".join(audit_summary) + "\n", encoding="utf-8")
    print(
        f"\nWrote:\n- {tx_path}\n- {ci_path}\n- {tx_csv_path}\n- {ci_csv_path}\n- {OUT_DIR / 'audit_summary.txt'}"
    )


if __name__ == "__main__":
    main()