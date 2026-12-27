# capstone_project
# Capstone Project: Data Audit, Engineering & Customer Support Analytics

## Part A: Data Quality Audit & Imputation

### A-1. Audit Findings Impacting Churn Modeling
An initial data quality audit revealed three primary anomalies capable of distorting downstream churn predictions:
* **Duplicate Subscriber Records:** Identified 30 exact duplicate rows and 20 additional duplicate subscriber keys, which would disproportionately weight certain customers during model training.
* **Billing Inconsistencies:** Found 90 mismatches between total billed amounts, tenure, and monthly charges, compromising the reliability of customer-spend features.
* **Missing & Invalid Values:** Detected 60 missing monthly charges, 8 non-positive monthly charges, and 90 missing tenure values. Left untreated, these gaps would skew customer lifetime value (CLV) and lifecycle patterns.

### A-2. Imputation Trade-Off Analysis
To handle missing or invalid `monthly_charges_inr` values, records were imputed using the median monthly charge grouped by `plan_id` (`plan_median`). In a 200-record validation experiment, this approach significantly outperformed global benchmarks:

| Imputation Method | Mean Absolute Error (MAE) | Error Increase vs. Plan Median |
| :--- | :--- | :--- |
| **Plan-Specific Median (`plan_median`)** | **₹50.25** | — |
| Global Median | ₹187.15 | +₹136.90 / subscriber |
| Global Mean | ₹194.38 | +₹144.13 / subscriber |

* **Trade-off:** While `plan_median` delivers substantially higher accuracy, a global median remains a practical fallback for newly introduced or niche plans that lack enough observations to compute a reliable group-level median.

---

## Part B: Data Engineering & Schema Integrity

### B-1. Query Engine Selection & Set Operations (`UNION` vs. `UNION ALL`)
* **Analytical Engine Trade-Off:** For a nightly batch job processing 100 million rows, **DuckDB** is the optimal choice. Its columnar storage and vectorized execution engine handle large-scale aggregations and window functions efficiently. By contrast, **Pandas** risks memory bottlenecks at 100M rows, while **SQLite** is better suited for lightweight transactional lookups than heavy analytical scans. *(Note: Benchmark timings from queries `q07` and `q08` were captured on a small sample and serve only as baseline comparisons rather than production latency estimates.)*
* **`UNION` vs. `UNION ALL` (`q05`):** Executing `UNION ALL` returned **1,501 records**, whereas `UNION` returned **1,261 distinct records** (removing 240 duplicates). `UNION ALL` should be used when total event volume across datasets must be preserved, while `UNION` is required when deduplicating subscriber IDs.

### B-2. Database Constraint Verification
Five negative test cases confirmed that schema constraints actively protect relational integrity:
1. **`fk_unknown_plan`:** Blocks assigning subscribers to non-existent plans, preserving accurate plan-level reporting.
2. **`fk_unknown_subscriber`:** Prevents orphaned support tickets tied to invalid subscriber IDs, maintaining complete customer histories.
3. **`duplicate_subscriber_id`:** Enforces primary-key uniqueness so individual customers cannot generate conflicting records or inflated headcounts.
4. **`duplicate_subscriber_phone`:** Prevents multiple accounts from sharing a phone number, avoiding ambiguity in customer identification and outreach.
5. **`not_null_subscriber_name`:** Rejects incomplete subscriber entries lacking identity details.

---

## Part C: Statistical Analysis of Customer Support Operations

An analysis of **3,492 closed customer-support tickets** evaluated Airtel’s resolution efficiency across metro cities and communication channels.

### 1. Overall Resolution Performance
* **Mean Resolution Time:** 26.07 hours
* **Median Resolution Time:** 21.90 hours
* **Standard Deviation:** 16.71 hours
* **Skewness:** 2.06 (strongly right-skewed)

**Takeaway:** While half of all tickets are resolved within 21.9 hours, a long right tail of severely delayed tickets pulls the average up to 26.07 hours. Operational teams should monitor tail latency rather than relying solely on overall averages.

### 2. Outlier Detection
| Detection Method | Outliers Identified |
| :--- | :--- |
| IQR (1.0×) | 254 |
| IQR (1.5×) | 160 |
| Z-Score (3.0) | 64 |
| IQR (3.0×) | 34 |

**Takeaway:** Even under the conservative `3.0× IQR` threshold, 34 extreme delays appear. Because these reflect genuine customer pain points (such as complex escalations or workflow bottlenecks), they should be audited for root causes rather than discarded.

### 3. Sampling Methodology Comparison
| Sampling Method | Mean Error (Hours) | City Distribution Error (TVD) |
| :--- | :--- | :--- |
| **Simple Random** | **0.49** | 0.0632 |
| **Stratified** | 1.36 | **0.0024** |
| Convenience | 2.94 | 0.8276 |

**Takeaway:** Convenience sampling introduces severe geographic bias (TVD = 0.8276) and should be avoided. **Stratified sampling** is recommended for regional comparisons, while **simple random sampling** accurately estimates global averages.

### 4. Central Limit Theorem (CLT) Validation
* **Empirical SD of Sample Means:** 2.434 vs. **Theoretical Standard Error:** 2.362 (Ratio: **1.031**)
* **Skewness Reduction:** Dropped from **2.057** (population) to **0.518** (sample means)

**Takeaway:** Despite strong right-skewness in raw resolution times, sample means converge toward a symmetric normal distribution, validating parametric inference on sufficiently large random samples.

### 5. Hypothesis Testing Summary
| Hypothesis Test | *p*-value | Decision ($\alpha = 0.05$) | Interpretation |
| :--- | :--- | :--- | :--- |
| **T1:** Mean resolution = 24 hrs | $3.44 \times 10^{-13}$ | Reject $H_0$ | Mean resolution (26.07 hrs) significantly exceeds the 24-hr benchmark. |
| **T2:** Weekday vs. weekend | $0.1799$ | Fail to reject $H_0$ | No statistically significant difference between weekday and weekend resolution times. |
| **T3:** Agent hours (before vs. after) | $4.20 \times 10^{-5}$ | Reject $H_0$ | Statistically significant reduction in agent hours following intervention. |
| **T4:** Resolution across 4 cities | $4.96 \times 10^{-8}$ | Reject $H_0$ | Resolution times vary significantly across metro cities. |
| **T5:** City & channel independence | $1.54 \times 10^{-7}$ | Reject $H_0$ | Support channel preferences depend significantly on customer location. |

### 6. City-Level Confidence Intervals (95% CI)
| City | Mean Resolution (Hours) | 95% Confidence Interval |
| :--- | :--- | :--- |
| **Bengaluru** | 23.55 | 22.35 – 24.74 hrs |
| **Mumbai** | 25.83 | 24.57 – 27.10 hrs |
| **Delhi** | 25.84 | 24.49 – 27.20 hrs |
| **Hyderabad** | 30.12 | 28.19 – 32.06 hrs |

**Takeaway:** Hyderabad exhibits the longest average resolution time (30.12 hours), significantly trailing Bengaluru (23.55 hours).

### 7. Statistical Power & Error Rates
| True Mean (Hours) | Sample Size ($n$) | Rejection Rate |
| :--- | :--- | :--- |
| 24 (Null) | 40 | 6.85% (Type I error) |
| 24 (Null) | 160 | 5.55% (Type I error) |
| 28 (Alternative) | 40 | 26.00% (Power) |
| 28 (Alternative) | 160 | **89.15% (Power)** |

**Takeaway:** Increasing sample size from $n = 40$ to $n = 160$ boosts statistical power from 26.00% to 89.15%, ensuring operational shifts of 4+ hours are reliably detected while maintaining a ~5% false-positive rate.

---

## Executive Summary & Recommendations
The statistical evaluation of 3,492 closed tickets shows that Airtel’s average resolution time (**26.07 hours**) significantly exceeds the **24-hour** service benchmark. Performance varies meaningfully across locations—with **Hyderabad (30.12 hours)** experiencing the sharpest delays—and support channel usage shifts significantly by city, whereas weekday versus weekend performance remains consistent. 

*Note: These results establish statistically significant associations rather than direct causal proof. To improve retention and SLA compliance, Airtel should audit regional bottlenecks in Hyderabad, investigate extreme tail-latency tickets, align staffing with city-specific channel preferences, and standardize on stratified sampling for ongoing quality monitoring.*
