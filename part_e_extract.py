
import json
from pathlib import Path

import pandas as pd

from contract import clean_for_prompt, build_prompt, parse, check
from mock_llm import mock_extract


ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "clean"
OUTPUT = ROOT / "outputs"

OUTPUT.mkdir(exist_ok=True)


def extract(ticket_id, text, max_attempts):
    """Extract and validate one ticket, retrying invalid responses."""

    feedback = ""
    total_prompt_chars = 0
    last_failure = ""

    for attempt in range(1, max_attempts + 1):

        prompt = build_prompt(text, feedback)
        total_prompt_chars += len(prompt)

        raw = mock_extract(prompt, ticket_id, attempt)

        try:
            result = parse(raw)

        except ValueError as exc:
            last_failure = f"parse: {exc}"
            feedback = (
                "Your previous response was invalid: "
                + last_failure
            )
            continue

        problems = check(result)

        if problems:
            last_failure = "validation: " + "; ".join(problems)
            feedback = (
                "Your previous response was invalid: "
                + last_failure
            )
            continue

        return {
            "ticket_id": ticket_id,
            "status": "accepted",
            "attempts": attempt,
            "failure_reason": "",
            "issue_type": result["issue_type"],
            "urgency": result["urgency"],
            "prompt_chars": total_prompt_chars
        }

    return {
        "ticket_id": ticket_id,
        "status": "rejected",
        "attempts": max_attempts,
        "failure_reason": last_failure,
        "issue_type": "",
        "urgency": "",
        "prompt_chars": total_prompt_chars
    }


def main():

    # Load and select the first 300 tickets in ticket_id order.
    tickets = pd.read_csv(DATA / "tickets.csv")

    tickets = (
        tickets.sort_values("ticket_id")
        .head(300)
        .copy()
    )

    # Clean ticket text.
    tickets["clean_text"] = tickets["text"].fillna("").apply(
        clean_for_prompt
    )

    # Measure prompt-cleaning savings.
    chars_before = int(
        tickets["text"].fillna("").str.len().sum()
    )

    chars_after = int(
        tickets["clean_text"].str.len().sum()
    )

    reduction_pct = (
        (chars_before - chars_after) / chars_before * 100
        if chars_before else 0
    )

    cleaning_result = {
        "chars_before": chars_before,
        "chars_after": chars_after,
        "reduction_pct": round(reduction_pct, 2)
    }

    with open(OUTPUT / "prompt_cleaning.json", "w") as f:
        json.dump(cleaning_result, f, indent=2)

    # Run extraction with one, two and three attempts.
    tradeoff_rows = []
    results_two_attempts = None

    for max_attempts in [1, 2, 3]:

        results = []

        for _, row in tickets.iterrows():

            result = extract(
                row["ticket_id"],
                row["clean_text"],
                max_attempts
            )

            results.append(result)

        results_df = pd.DataFrame(results)

        accepted = int(
            (results_df["status"] == "accepted").sum()
        )

        rejected = int(
            (results_df["status"] == "rejected").sum()
        )

        total_calls = int(results_df["attempts"].sum())
        total_prompt_chars = int(
            results_df["prompt_chars"].sum()
        )

        tradeoff_rows.append({
            "max_attempts": max_attempts,
            "accepted": accepted,
            "rejected": rejected,
            "mean_attempts": total_calls / len(tickets),
            "prompt_chars": total_prompt_chars
        })

        if max_attempts == 2:
            results_two_attempts = results_df.copy()

    # Save retry trade-off results.
    tradeoff_df = pd.DataFrame(tradeoff_rows)

    tradeoff_df.to_csv(
        OUTPUT / "extraction_tradeoff.csv",
        index=False
    )

    # Save detailed results for two attempts.
    results_two_attempts[
        [
            "ticket_id",
            "status",
            "attempts",
            "failure_reason",
            "issue_type",
            "urgency"
        ]
    ].to_csv(
        OUTPUT / "extraction_results.csv",
        index=False
    )

    # Measure issue-type agreement among accepted tickets.
    category_mapping = {
        "billing": "billing",
        "router": "technical",
        "roaming": "technical",
        "sim": "technical",
        "cancellation": "cancellation",
        "other": "other"
    }

    accepted_results = results_two_attempts[
        results_two_attempts["status"] == "accepted"
    ]

    accepted_with_category = accepted_results.merge(
        tickets[["ticket_id", "category"]],
        on="ticket_id",
        how="left"
    )

    expected_types = (
        accepted_with_category["category"]
        .astype(str)
        .str.lower()
        .map(category_mapping)
        .fillna("other")
    )

    agreement = (
        accepted_with_category["issue_type"].values
        == expected_types.values
    ).mean()

    quality_result = {
        "accepted": int(len(accepted_results)),
        "issue_type_agreement": round(float(agreement), 4)
    }

    with open(OUTPUT / "extraction_quality.json", "w") as f:
        json.dump(quality_result, f, indent=2)

    print("\nE1 extraction completed successfully.")

    print("\nExtraction trade-off:")
    print(tradeoff_df.to_string(index=False))

    print("\nPrompt cleaning:")
    print(json.dumps(cleaning_result, indent=2))

    print("\nExtraction quality:")
    print(json.dumps(quality_result, indent=2))

    print("\nAll four output files saved in:", OUTPUT)


if __name__ == "__main__":
    main()
