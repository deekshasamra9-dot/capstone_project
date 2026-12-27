
import os
import pandas as pd


def is_missing(series):
    """Identify empty values and common missing-value placeholders."""
    return (
        series.astype(str).str.strip().eq("")
        | series.astype(str).str.strip().str.lower().isin(
            ["na", "null", "none"]
        )
    )


def audit_subscribers():
    # Read raw data without automatically converting placeholders to NaN
    df = pd.read_csv(
        "data/raw_subscribers.csv",
        dtype=str,
        keep_default_na=False
    )

    # Convert numeric columns safely for audit calculations
    tenure = pd.to_numeric(df["tenure_months"], errors="coerce")
    charges = pd.to_numeric(df["monthly_charges_inr"], errors="coerce")
    total_billed = pd.to_numeric(df["total_billed_inr"], errors="coerce")

    # Load valid plan IDs
    plans = pd.read_csv(
        "data/plans.csv",
        dtype=str,
        keep_default_na=False
    )
    valid_plan_ids = set(plans["plan_id"])

    # Count exact duplicate rows
    exact_duplicates = int(df.duplicated().sum())

    # Count repeated subscriber IDs after exact duplicates are removed
    without_exact = df.drop_duplicates()
    key_duplicates = int(
        without_exact["subscriber_id"].duplicated().sum()
    )

    # Check missing values
    missing_tenure = int(is_missing(df["tenure_months"]).sum())
    missing_charges = int(is_missing(df["monthly_charges_inr"]).sum())
    missing_calls = int(is_missing(df["support_calls_30d"]).sum())
    missing_plan = int(is_missing(df["plan_id"]).sum())

    # Count raw distinct values, including spaces and case
    contract_distinct = int(df["contract"].nunique())
    city_distinct = int(df["city"].nunique())

    # Tenure outside the valid range
    tenure_out_of_range = int(
        ((tenure < 1) | (tenure > 72)).sum()
    )

    # Monthly charges that are zero or negative
    charges_not_positive = int((charges <= 0).sum())

    # Billing mismatch only for valid tenure and positive charges
    valid_billing_rows = (
        tenure.between(1, 72)
        & (charges > 0)
        & total_billed.notna()
    )

    billing_mismatch = int(
        (
            valid_billing_rows
            & (total_billed != tenure * charges)
        ).sum()
    )

    # Dates that pandas cannot parse
    parsed_dates = pd.to_datetime(
        df["signup_date"],
        errors="coerce"
    )
    invalid_dates = int(parsed_dates.isna().sum())

    # Non-empty plan IDs that do not exist in plans.csv
    nonempty_plans = ~is_missing(df["plan_id"])
    unknown_plans = int(
        (
            nonempty_plans
            & ~df["plan_id"].isin(valid_plan_ids)
        ).sum()
    )

    # Build the report in the exact required order
    report = [
        ("rows", len(df)),
        ("exact_duplicate_rows", exact_duplicates),
        ("key_duplicate_rows_after_exact", key_duplicates),
        ("missing_tenure_months", missing_tenure),
        ("missing_monthly_charges_inr", missing_charges),
        ("missing_support_calls_30d", missing_calls),
        ("missing_plan_id", missing_plan),
        ("contract_distinct_raw", contract_distinct),
        ("city_distinct_raw", city_distinct),
        ("tenure_out_of_range", tenure_out_of_range),
        ("monthly_charges_not_positive", charges_not_positive),
        ("billing_total_mismatch", billing_mismatch),
        ("unparseable_signup_date", invalid_dates),
        ("unknown_plan_id", unknown_plans)
    ]

    # Save the report
    os.makedirs("outputs", exist_ok=True)

    report_df = pd.DataFrame(report, columns=["check", "value"])
    report_df.to_csv(
        "outputs/audit_report.csv",
        index=False
    )

    print("Subscriber audit completed!")
    print(report_df.to_string(index=False))


def clean_subscribers():
    """Clean subscriber data and save the cleaned dataset."""

    import re

    # Read raw data
    df = pd.read_csv(
        "data/raw_subscribers.csv",
        dtype=str,
        keep_default_na=False
    )

    # Clean spaces in all columns
    for col in df.columns:
        df[col] = (
            df[col]
            .str.strip()
            .str.replace(r"\s+", " ", regex=True)
        )

    # Convert common missing-value placeholders
    for col in df.columns:
        if col != "cancellation_reason":
            df[col] = df[col].replace(
                ["", "NA", "na", "null", "None"],
                pd.NA
            )

    # Standardise names and cities
    df["name"] = df["name"].str.title()
    df["city"] = df["city"].str.title()

    # Standardise phone numbers
    df["phone"] = df["phone"].apply(
        lambda x: re.sub(r"\D", "", str(x))[-10:]
    )

    # Standardise contract values
    df["contract"] = (
        df["contract"]
        .str.lower()
        .str.replace(" ", "-", regex=False)
    )

    df["contract"] = df["contract"].replace({
        "mnth-to-month": "month-to-month"
    })

    # Remove exact duplicate rows
    exact_before = len(df)
    df = df.drop_duplicates(keep="first").copy()
    exact_duplicates = exact_before - len(df)

    # Keep the latest record for each subscriber
    df["_row_order"] = range(len(df))

    df = df.sort_values(
        ["last_updated", "_row_order"]
    )

    before_key_dedup = len(df)

    df = df.drop_duplicates(
        subset=["subscriber_id"],
        keep="last"
    ).copy()

    stale_duplicates = before_key_dedup - len(df)
    df = df.drop(columns=["_row_order"])

    # Load valid plan IDs
    plans = pd.read_csv(
        "data/plans.csv",
        dtype=str
    )

    valid_plans = set(plans["plan_id"])

    # Reject missing or unknown plan IDs
    missing_plan = df["plan_id"].isna()
    unknown_plan = (
        df["plan_id"].notna()
        & ~df["plan_id"].isin(valid_plans)
    )

    rejected = []

    for _, row in df[missing_plan].iterrows():
        rejected.append({
            "entity": "subscriber",
            "record_id": row["subscriber_id"],
            "reason": "missing_plan_id"
        })

    for _, row in df[unknown_plan].iterrows():
        rejected.append({
            "entity": "subscriber",
            "record_id": row["subscriber_id"],
            "reason": "unknown_plan_id"
        })

    df = df[~(missing_plan | unknown_plan)].copy()

    # Convert numeric columns
    numeric_cols = [
        "tenure_months",
        "monthly_charges_inr",
        "support_calls_30d"
    ]

    for col in numeric_cols:
        df[col] = pd.to_numeric(
            df[col], errors="coerce"
        )

    # Mark invalid tenure and charges as missing
    df.loc[
        ~df["tenure_months"].between(1, 72),
        "tenure_months"
    ] = pd.NA

    df.loc[
        df["monthly_charges_inr"] <= 0,
        "monthly_charges_inr"
    ] = pd.NA

    # Create imputation flags
    for col in numeric_cols:
        df[col + "_imputed"] = df[col].isna()

    # Impute tenure using median
    df["tenure_months"] = df["tenure_months"].fillna(
        df["tenure_months"].median()
    )

    # Impute monthly charges using plan-wise median
    df["monthly_charges_inr"] = (
        df.groupby("plan_id")["monthly_charges_inr"]
        .transform(lambda x: x.fillna(x.median()))
    )

    # Impute support calls using median
    df["support_calls_30d"] = (
        df["support_calls_30d"].fillna(
            df["support_calls_30d"].median()
        )
    )

    # Parse signup dates
    dates = pd.to_datetime(
        df["signup_date"],
        errors="coerce"
    )

    df["signup_date_invalid"] = dates.isna()

    df["signup_date"] = (
        dates.dt.strftime("%Y-%m-%d").fillna("")
    )

    # Flag billing mismatches only where values were not imputed
    total = pd.to_numeric(
        df["total_billed_inr"], errors="coerce"
    )

    valid_billing = (
        ~df["tenure_months_imputed"]
        & ~df["monthly_charges_inr_imputed"]
    )

    df["billing_mismatch"] = False

    df.loc[valid_billing, "billing_mismatch"] = (
        total[valid_billing]
        != (
            df.loc[valid_billing, "tenure_months"]
            * df.loc[valid_billing, "monthly_charges_inr"]
        )
    )

    # Convert integer columns
    for col in [
        "tenure_months",
        "support_calls_30d",
        "retention_offer_declined",
        "churned"
    ]:
        df[col] = df[col].astype(int)

    # Required output columns
    columns = [
        "subscriber_id",
        "name",
        "phone",
        "city",
        "plan_id",
        "contract",
        "tenure_months",
        "monthly_charges_inr",
        "support_calls_30d",
        "autopay",
        "signup_date",
        "cancellation_reason",
        "retention_offer_declined",
        "churned",
        "tenure_months_imputed",
        "monthly_charges_inr_imputed",
        "support_calls_30d_imputed",
        "billing_mismatch",
        "signup_date_invalid"
    ]

    df = df[columns].sort_values(
        "subscriber_id"
    ).reset_index(drop=True)

    # Save cleaned subscriber data
    os.makedirs("data/clean", exist_ok=True)
    os.makedirs("outputs", exist_ok=True)

    df.to_csv(
        "data/clean/subscribers.csv",
        index=False
    )

    # Save rejected subscriber records
    pd.DataFrame(
        rejected,
        columns=["entity", "record_id", "reason"]
    ).to_csv(
        "outputs/rejected_rows.csv",
        index=False
    )

    print("\nSubscriber cleaning completed!")
    print("Exact duplicates removed:", exact_duplicates)
    print("Stale duplicates removed:", stale_duplicates)
    print("Rejected subscribers:", len(rejected))
    print("Clean subscribers:", len(df))



def clean_monthly_usage():

    print("\nCleaning monthly usage data...")

    # Read raw monthly usage
    df = pd.read_csv(
        "data/monthly_usage.csv",
        dtype=str
    )

    # Remove extra spaces
    for col in df.columns:
        df[col] = df[col].str.strip()

    # Get valid subscriber IDs
    subscribers = pd.read_csv(
        "data/clean/subscribers.csv",
        dtype=str
    )

    valid_ids = set(subscribers["subscriber_id"].str.strip())

    # Identify usage records belonging to rejected subscribers
    orphan_mask = ~df["subscriber_id"].isin(valid_ids)

    rejected = df.loc[orphan_mask].copy()

    # Record rejected usage rows
    rejected_log = pd.DataFrame({
        "entity": "monthly_usage",
        "record_id": (
            rejected["subscriber_id"].astype(str)
            + "|"
            + rejected["month"].astype(str)
        ),
        "reason": "orphan_subscriber"
    })

    os.makedirs("outputs", exist_ok=True)

    if len(rejected_log) > 0:
        path = "outputs/rejected_rows.csv"
        write_header = (
            not os.path.exists(path)
            or os.path.getsize(path) == 0
        )

        rejected_log.to_csv(
            path,
            mode="a",
            header=write_header,
            index=False
        )

    # Keep only valid subscriber records
    df = df.loc[~orphan_mask].copy()

    # Sort records
    df = df.sort_values(
        ["subscriber_id", "month"]
    ).reset_index(drop=True)

    # Save cleaned usage
    os.makedirs("data/clean", exist_ok=True)

    df.to_csv(
        "data/clean/monthly_usage.csv",
        index=False
    )

    print("Monthly usage cleaning completed!")
    print("Rejected usage rows:", len(rejected))
    print("Clean monthly usage rows:", len(df))

def clean_tickets():

    print("\nCleaning ticket data...")

    # Read ticket records
    df = pd.read_json(
        "data/ticket_store.json",
        convert_dates=False
    )

    # Clean spaces
    for col in df.columns:
        if df[col].dtype == "object":
            df[col] = df[col].str.strip()

    # Get valid subscriber IDs
    subscribers = pd.read_csv(
        "data/clean/subscribers.csv",
        dtype=str
    )

    valid_ids = set(subscribers["subscriber_id"].str.strip())

    # Identify orphan tickets
    orphan_mask = ~df["subscriber_id"].astype(str).str.strip().isin(valid_ids)

    rejected = df.loc[orphan_mask].copy()

    # Record rejected tickets
    rejected_log = pd.DataFrame({
        "entity": "ticket",
        "record_id": rejected["ticket_id"].astype(str),
        "reason": "orphan_subscriber"
    })

    os.makedirs("outputs", exist_ok=True)

    if len(rejected_log) > 0:
        path = "outputs/rejected_rows.csv"
        write_header = (
            not os.path.exists(path)
            or os.path.getsize(path) == 0
        )

        rejected_log.to_csv(
            path,
            mode="a",
            header=write_header,
            index=False
        )

    # Keep only tickets belonging to clean subscribers
    df = df.loc[~orphan_mask].copy()

    # Parse ticket dates
    df["created_at"] = pd.to_datetime(
        df["created_at"],
        errors="raise",
        utc=True
    ).dt.strftime("%Y-%m-%dT%H:%M:%SZ")

    # Keep resolution_hours empty for open tickets
    df["resolution_hours"] = (
        df["resolution_hours"]
        .where(df["resolution_hours"].notna(), "")
    )

    # Sort tickets
    df = df.sort_values(
        "ticket_id"
    ).reset_index(drop=True)

    # Save cleaned tickets
    os.makedirs("data/clean", exist_ok=True)

    df.to_csv(
        "data/clean/tickets.csv",
        index=False
    )

    print("Ticket cleaning completed!")
    print("Rejected tickets:", len(rejected))
    print("Clean ticket rows:", len(df))

    
if __name__ == "__main__":

    audit_subscribers()

    clean_subscribers()

    clean_monthly_usage()

    clean_tickets()
