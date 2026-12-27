
import json


# One contract definition used by both the prompt and validator.
CONTRACT = {
    "reasoning": {
        "type": "string",
        "description": "One sentence explaining the classification."
    },
    "customer_name": {
        "type": ["string", "null"]
    },
    "product": {
        "type": ["string", "null"]
    },
    "issue_type": {
        "type": "string",
        "allowed": ["billing", "technical", "cancellation", "other"]
    },
    "urgency": {
        "type": "string",
        "allowed": ["urgent", "normal", "low"]
    },
    "refund_requested": {
        "type": "boolean"
    },
    "amount_inr": {
        "type": ["number", "null"]
    }
}


def clean_for_prompt(text):
    """Remove exclamation marks and normalise whitespace."""
    return " ".join(text.replace("!", "").split())


def build_prompt(text, feedback=""):
    """Build the extraction prompt from the shared contract."""
    contract_text = json.dumps(CONTRACT, indent=2)

    prompt = (
        "Extract the customer-care ticket information.\n"
        "Write only valid JSON following this contract:\n"
        f"{contract_text}\n"
    )

    if feedback:
        prompt += feedback.strip() + "\n"

    prompt += f"MESSAGE: {text}"

    return prompt


def parse(raw):
    """Parse strict JSON. Do not repair malformed responses."""
    try:
        result = json.loads(raw)
    except (json.JSONDecodeError, TypeError) as exc:
        raise ValueError(f"JSON parse failure: {exc}") from exc

    if not isinstance(result, dict):
        raise ValueError("Response must be a JSON object")

    return result


def check(result):
    """Return a list of validation problems."""
    problems = []

    for key, rule in CONTRACT.items():

        if key not in result:
            problems.append(f"Missing key: {key}")
            continue

        value = result[key]
        expected = rule["type"]

        # String or null
        if expected == ["string", "null"]:
            if value is not None and not isinstance(value, str):
                problems.append(f"{key} must be a string or null")

        # String
        elif expected == "string":
            if not isinstance(value, str):
                problems.append(f"{key} must be a string")

        # Boolean
        elif expected == "boolean":
            if not isinstance(value, bool):
                problems.append(f"{key} must be a boolean")

        # Number or null (boolean must not count as a number)
        elif expected == ["number", "null"]:
            if value is not None and (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
            ):
                problems.append(f"{key} must be a number or null")

        # Allowed values
        if "allowed" in rule and value not in rule["allowed"]:
            problems.append(
                f"{key} must be one of {rule['allowed']}"
            )

    return problems

