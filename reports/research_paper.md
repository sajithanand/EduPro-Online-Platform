# Instructor Performance and Course Quality Evaluation on EduPro
## 1. Abstract & Data Architecture
We evaluated the EduPro workbook (`Users`, `Teachers`, `Courses`, `Transactions`), auditing **60 teachers**, **60 courses**, and **10,000 transactions** with zero nulls, zero duplicate primary keys, and zero orphan foreign keys. To prevent join fan-out and volume skew, we materialized two analytical grains:
- `transactions_enriched.parquet` (transaction grain for demand, revenue, and concentration analysis)
- `course_instructor_grain.parquet` (course-instructor pair grain with `EnrollmentCount` for rating comparisons)
The `Users` sheet was audited as present in the workbook but excluded from primary modeling because learner-level outcomes were outside the core evaluation joins.
## 2. Core KPIs & Rating Dynamics
- **Teacher ratings:** Unweighted mean `3.125` vs. enrollment-weighted mean `4.0878` (`+0.9628` spread).
- **Course ratings:** Unweighted mean `3.0978` vs. enrollment-weighted mean `3.1233`.
- **Rating Consistency Index:** Mean `86.53` (dispersion-penalized, sample-size guarded).
- **Experience impact:** `YearsOfExperience` correlates strongly with `TeacherRating` (Pearson $r = 0.7218$, Spearman $\rho = 0.7533$, $p \ll 0.001$) but shows near-zero association with `CourseRating` ($r = -0.0131$, $p = 0.696$).
- **Enrollment Influence Ratio:** `0.986` (`High` tier `55.65` tx/course vs. `Low` tier `56.42` tx/course), indicating that higher instructor ratings alone do not lift per-course transaction volume.
## 3. Concentration & Non-Parametric Findings
Kruskal-Wallis tests confirm non-uniform distributions across platform segments:
- **Pricing / revenue:** `CourseType` -> `Amount` ($\epsilon^2 = 0.9370$), `CourseCategory` -> `Amount` ($\epsilon^2 = 0.2299$).
- **Instructor ratings:** `Expertise` -> `TeacherRating` ($\epsilon^2 = 0.4306$), `Gender` -> `TeacherRating` ($\epsilon^2 = 0.0304$ — treat as a stratification signal requiring tenure/domain controls).
- **Course ratings:** `CourseCategory` ($\epsilon^2 = 0.0916$) and `CourseLevel` ($\epsilon^2 = 0.0192$).
Transaction volume is heavily concentrated: **Yolanda Levine (`TC00042`, 3,061 tx)** and **Kimberly Miller (`TC00040`, 3,025 tx)** account for **6,086 of 10,000 transactions (60.86%)**.
## 4. Domain Demand vs. Quality Gaps
- **High volume, content-rating drag:** `Cybersecurity` (`$314,216.40`, teacher rating `4.37`, course rating `3.13`) and `Machine Learning` (`$285,836.84`, teacher rating `4.89`, course rating `3.05`).
- **Strong catalog ratings, lighter monetization:** `Marketing` (course rating `3.65`, `$2,564.97`) and `Digital Marketing` (course rating `3.55`, `$29,949.94`).
- **Remediation priority:** `Business` trails on both teacher rating (`1.95`) and volume (`258` tx).
## 5. Limitations & Recommendations
- **Observational scope:** Findings are associative; no completion, refund, or learner-retention telemetry was available.
- **Recommendations:** (1) Pair high-demand technical tracks with instructional-design QA to lift `CourseRating`; (2) reduce single-instructor dependency via co-teaching and backup faculty onboarding; (3) audit `Business` curriculum and instructor coaching before expanding spend.
