
from pathlib import Path
import json

import numpy as np
import pandas as pd
from scipy import stats


# --------------------------------------------------
# 1. Paths and input data
# --------------------------------------------------

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "clean"
OUTPUTS = ROOT / "outputs"
OUTPUTS.mkdir(exist_ok=True)

tickets = pd.read_csv(DATA / "tickets.csv")
agents = pd.read_csv(ROOT / "data" / "agents.csv")

tickets["resolution_hours"] = pd.to_numeric(
    tickets["resolution_hours"], errors="coerce"
)
tickets["created_at"] = pd.to_datetime(
    tickets["created_at"], errors="coerce"
)

# Closed tickets only
df = tickets.dropna(subset=["resolution_hours"]).copy()
values = df["resolution_hours"].to_numpy(dtype=float)

population_mean = values.mean()
population_sd = values.std(ddof=0)
population_skew = pd.Series(values).skew()


# --------------------------------------------------
# 2. Descriptive statistics
# --------------------------------------------------

descriptives = [
    ("n", len(values)),
    ("mean", np.mean(values)),
    ("median", np.median(values)),
    ("std_sample", np.std(values, ddof=1)),
    ("std_population", np.std(values, ddof=0)),
    ("skew", pd.Series(values).skew()),
    ("q1", np.percentile(values, 25)),
    ("q3", np.percentile(values, 75)),
]

pd.DataFrame(
    descriptives, columns=["metric", "value"]
).to_csv(OUTPUTS / "descriptives.csv", index=False)


# --------------------------------------------------
# 3. Outlier counts
# --------------------------------------------------

q1 = np.percentile(values, 25)
q3 = np.percentile(values, 75)
iqr = q3 - q1

outlier_rows = []

for k in [1.0, 1.5, 3.0]:
    upper_fence = q3 + k * iqr
    count = int(np.sum(values > upper_fence))
    outlier_rows.append((f"IQR {k}", k, count))

z_scores = (values - population_mean) / population_sd
z_count = int(np.sum(np.abs(z_scores) > 3))

outlier_rows.append(("z-score", 3, z_count))

pd.DataFrame(
    outlier_rows, columns=["method", "parameter", "count"]
).to_csv(OUTPUTS / "outliers.csv", index=False)


# --------------------------------------------------
# 4. Sampling comparison
# --------------------------------------------------

population_city_share = df["city"].value_counts(normalize=True)

def sampling_metrics(sample):
    sample_mean = sample["resolution_hours"].mean()
    sample_city_share = sample["city"].value_counts(normalize=True)

    all_cities = population_city_share.index.union(
        sample_city_share.index
    )

    city_tvd = 0.5 * sum(
        abs(
            sample_city_share.get(city, 0)
            - population_city_share.get(city, 0)
        )
        for city in all_cities
    )

    return (
        len(sample),
        abs(sample_mean - population_mean),
        city_tvd
    )


srs = df.sample(400, random_state=7)

stratified = (
    df.groupby("city", group_keys=False)
    .sample(frac=400 / len(df), random_state=7)
)

convenience = (
    df.sort_values(["city", "ticket_id"])
    .head(400)
)

sampling_rows = []

for method, sample in [
    ("srs", srs),
    ("stratified", stratified),
    ("convenience", convenience)
]:
    n, mean_error, city_tvd = sampling_metrics(sample)
    sampling_rows.append((method, n, mean_error, city_tvd))

pd.DataFrame(
    sampling_rows,
    columns=["method", "n", "mean_error", "city_tvd"]
).to_csv(OUTPUTS / "sampling.csv", index=False)


# --------------------------------------------------
# 5. Central Limit Theorem simulation
# --------------------------------------------------

rng = np.random.default_rng(42)

sample_means = []

for _ in range(500):
    sample = rng.choice(values, size=50, replace=True)
    sample_means.append(sample.mean())

empirical_sd = np.std(sample_means, ddof=1)
theoretical_se = population_sd / np.sqrt(50)

clt_results = {
    "empirical_sd_of_means": float(empirical_sd),
    "theoretical_se": float(theoretical_se),
    "ratio": float(empirical_sd / theoretical_se),
    "skew_of_means": float(pd.Series(sample_means).skew()),
    "skew_of_population": float(population_skew)
}

with open(OUTPUTS / "clt.json", "w") as f:
    json.dump(clt_results, f, indent=4)


# --------------------------------------------------
# 6. Hypothesis tests
# --------------------------------------------------

test_rows = []

def add_test(test_id, description, statistic, degrees_freedom, p_value):
    decision = (
        "reject_H0" if p_value < 0.05
        else "fail_to_reject_H0"
    )

    test_rows.append((
        test_id,
        description,
        float(statistic),
        degrees_freedom,
        float(p_value),
        decision
    ))


# T1: One-sample t-test against 24 hours
n = len(values)
sample_sd = np.std(values, ddof=1)

t1_stat = (population_mean - 24) / (sample_sd / np.sqrt(n))
t1_p = 2 * stats.t.sf(abs(t1_stat), df=n - 1)

add_test(
    "T1",
    "One-sample test: mean resolution time equals 24 hours",
    t1_stat,
    n - 1,
    t1_p
)


# T2: Weekday against weekend
weekday_mask = df["created_at"].dt.dayofweek < 5

weekday = df.loc[weekday_mask, "resolution_hours"].to_numpy()
weekend = df.loc[~weekday_mask, "resolution_hours"].to_numpy()

n1, n2 = len(weekday), len(weekend)
mean1, mean2 = weekday.mean(), weekend.mean()
var1, var2 = weekday.var(ddof=1), weekend.var(ddof=1)

t2_stat = (mean1 - mean2) / np.sqrt(
    var1 / n1 + var2 / n2
)

t2_df = n1 + n2 - 2
t2_p = 2 * stats.t.sf(abs(t2_stat), df=t2_df)

add_test(
    "T2",
    "Weekday versus weekend mean resolution time",
    t2_stat,
    t2_df,
    t2_p
)


# T3: Paired test for agent hours before and after
before = pd.to_numeric(
    agents["hours_before"], errors="coerce"
).to_numpy(dtype=float)

after = pd.to_numeric(
    agents["hours_after"], errors="coerce"
).to_numpy(dtype=float)

differences = before - after
n3 = len(differences)

t3_stat = differences.mean() / (
    differences.std(ddof=1) / np.sqrt(n3)
)

t3_p = 2 * stats.t.sf(abs(t3_stat), df=n3 - 1)

add_test(
    "T3",
    "Paired test: agent hours before versus after",
    t3_stat,
    n3 - 1,
    t3_p
)


# T4: One-way ANOVA for four metro cities
metro_cities = ["Bengaluru", "Delhi", "Hyderabad", "Mumbai"]

metro_groups = [
    df.loc[df["city"] == city, "resolution_hours"].to_numpy()
    for city in metro_cities
]

t4_result = stats.f_oneway(*metro_groups)

add_test(
    "T4",
    "One-way ANOVA: mean resolution time across four metro cities",
    t4_result.statistic,
    3,
    t4_result.pvalue
)


# T5: Chi-square test of independence: city and channel
metro_tickets = df[df["city"].isin(metro_cities)]

contingency = pd.crosstab(
    metro_tickets["city"],
    metro_tickets["channel"]
)

t5_stat, t5_p, t5_df, expected = stats.chi2_contingency(
    contingency
)

add_test(
    "T5",
    "Chi-square test: city and channel independence",
    t5_stat,
    t5_df,
    t5_p
)


pd.DataFrame(
    test_rows,
    columns=[
        "test_id",
        "description",
        "statistic",
        "df",
        "p_value",
        "decision"
    ]
).to_csv(OUTPUTS / "hypothesis_tests.csv", index=False)


# --------------------------------------------------
# 7. Confidence intervals for four metro cities
# --------------------------------------------------

ci_rows = []

for city in metro_cities:
    city_values = df.loc[
        df["city"] == city, "resolution_hours"
    ].to_numpy(dtype=float)

    n_city = len(city_values)
    mean_city = city_values.mean()
    sd_city = city_values.std(ddof=1)

    critical_t = stats.t.ppf(0.975, df=n_city - 1)
    margin = critical_t * sd_city / np.sqrt(n_city)

    ci_rows.append((
        city,
        n_city,
        mean_city,
        mean_city - margin,
        mean_city + margin
    ))

pd.DataFrame(
    ci_rows,
    columns=["city", "n", "mean", "ci_low", "ci_high"]
).to_csv(OUTPUTS / "confidence_intervals.csv", index=False)


# --------------------------------------------------
# 8. Simulated error rates
# --------------------------------------------------

error_scenarios = [
    (24, 40),
    (28, 40),
    (24, 160),
    (28, 160)
]

error_rows = []

for true_mean, sample_size in error_scenarios:
    rng = np.random.default_rng(11)

    shifted_values = values + (true_mean - population_mean)
    critical_t = stats.t.ppf(
        0.975, df=sample_size - 1
    )

    rejections = 0

    for _ in range(2000):
        sample = rng.choice(
            shifted_values,
            size=sample_size,
            replace=True
        )

        sample_mean = sample.mean()
        sample_sd = sample.std(ddof=1)

        t_stat = (
            sample_mean - 24
        ) / (
            sample_sd / np.sqrt(sample_size)
        )

        if abs(t_stat) > critical_t:
            rejections += 1

    rejection_rate = rejections / 2000

    error_rows.append((
        true_mean,
        sample_size,
        rejection_rate
    ))

pd.DataFrame(
    error_rows,
    columns=["true_mean", "sample_size", "rejection_rate"]
).to_csv(OUTPUTS / "error_rates.csv", index=False)


print("Part C statistical analysis completed.")
print("Closed tickets:", len(df))
print("Output files saved in:", OUTPUTS)
