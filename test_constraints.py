
import sqlite3
import csv
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "care.db"
OUTPUT_DIR = BASE_DIR / "outputs"

OUTPUT_DIR.mkdir(exist_ok=True)

conn = sqlite3.connect(DB_PATH)
conn.execute("PRAGMA foreign_keys = ON")

results = []


def run_test(test_name, sql, params=()):
    try:
        conn.execute("SAVEPOINT constraint_test")
        conn.execute(sql, params)
        conn.execute("ROLLBACK TO constraint_test")
        conn.execute("RELEASE constraint_test")

        results.append({
            "test_name": test_name,
            "raised": False,
            "message": "No error raised"
        })

    except sqlite3.IntegrityError as error:
        conn.execute("ROLLBACK TO constraint_test")
        conn.execute("RELEASE constraint_test")

        results.append({
            "test_name": test_name,
            "raised": True,
            "message": str(error)
        })


# Get an existing subscriber for duplicate tests
existing = conn.execute("""
    SELECT subscriber_id, phone, city, plan_id, contract, autopay
    FROM subscribers
    LIMIT 1
""").fetchone()

subscriber_id, existing_phone, city, plan_id, contract, autopay = existing

# Get a valid agent ID for the ticket foreign-key test
agent_id = conn.execute("""
    SELECT agent_id FROM agents LIMIT 1
""").fetchone()[0]


# 1. Foreign key: unknown plan
run_test(
    "fk_unknown_plan",
    """
    INSERT INTO subscribers (
        subscriber_id, name, phone, city,
        plan_id, contract, autopay
    )
    VALUES (?, ?, ?, ?, ?, ?, ?)
    """,
    ("TEST_FK_PLAN", "Test User", "9000000001",
     "Delhi", "INVALID_PLAN", "monthly", 1)
)


# 2. Foreign key: unknown subscriber in tickets
run_test(
    "fk_unknown_subscriber",
    """
    INSERT INTO tickets (
        ticket_id, subscriber_id, created_at,
        category, channel, priority, city, agent_id
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """,
    ("TEST_FK_TICKET", "UNKNOWN_SUBSCRIBER",
     "2026-12-27", "billing", "phone", "High",
     "Delhi", agent_id)
)


# 3. Duplicate subscriber primary key
run_test(
    "duplicate_subscriber_id",
    """
    INSERT INTO subscribers (
        subscriber_id, name, phone, city,
        plan_id, contract, autopay
    )
    VALUES (?, ?, ?, ?, ?, ?, ?)
    """,
    (subscriber_id, "Test User", "9000000002",
     city, plan_id, contract, autopay)
)


# 4. Duplicate subscriber phone
run_test(
    "duplicate_subscriber_phone",
    """
    INSERT INTO subscribers (
        subscriber_id, name, phone, city,
        plan_id, contract, autopay
    )
    VALUES (?, ?, ?, ?, ?, ?, ?)
    """,
    ("TEST_DUP_PHONE", "Test User", existing_phone,
     city, plan_id, contract, autopay)
)


# 5. NOT NULL: missing subscriber name
run_test(
    "not_null_subscriber_name",
    """
    INSERT INTO subscribers (
        subscriber_id, name, phone, city,
        plan_id, contract, autopay
    )
    VALUES (?, ?, ?, ?, ?, ?, ?)
    """,
    ("TEST_NULL_NAME", None, "9000000003",
     city, plan_id, contract, autopay)
)


# 6. Check default values
try:
    conn.execute("SAVEPOINT default_test")

    conn.execute("""
        INSERT INTO subscribers (
            subscriber_id, name, phone, city,
            plan_id, contract, autopay
        )
        VALUES (
            'TEST_DEFAULTS', 'Default Test',
            '9000000004', 'Delhi',
            'P01', 'monthly', 1
        )
    """)

    country, support_calls = conn.execute("""
        SELECT country, support_calls_30d
        FROM subscribers
        WHERE subscriber_id = 'TEST_DEFAULTS'
    """).fetchone()

    results.append({
        "test_name": "defaults",
        "raised": False,
        "message": f"country={country};support_calls_30d={support_calls}"
    })

    conn.execute("ROLLBACK TO default_test")
    conn.execute("RELEASE default_test")

except sqlite3.Error as error:
    conn.execute("ROLLBACK TO default_test")
    conn.execute("RELEASE default_test")

    results.append({
        "test_name": "defaults",
        "raised": False,
        "message": str(error)
    })


# Save report
output_file = OUTPUT_DIR / "constraint_tests.csv"

with open(output_file, "w", newline="", encoding="utf-8") as file:
    writer = csv.DictWriter(
        file,
        fieldnames=["test_name", "raised", "message"]
    )
    writer.writeheader()
    writer.writerows(results)


# Display results
for result in results:
    print(
        result["test_name"],
        "| raised:", result["raised"],
        "|", result["message"]
    )

conn.close()

print("\nConstraint testing completed!")
print("Report saved to:", output_file)