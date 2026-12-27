# Airtel Customer Retention Capstone

## Project Overview

This project focuses on preparing, validating, and analysing Airtel customer data to support customer retention analysis.

The project uses Python, Pandas, SQLite, and SQL to ingest data, clean datasets, create a relational database, test database constraints, and generate analytical outputs.

---

# Part A – Data Ingestion, Cleaning and Database Creation

## Step 1: Project Setup

Created the project folder and organised the files into separate directories for raw data, cleaned data, and outputs.

The project structure includes:

- `data/` – Source CSV files.
- `data/clean/` – Cleaned datasets.
- `outputs/` – Generated reports and analysis outputs.
- `schema.sql` – SQL database schema.
- `part_a_ingest.py` – Data ingestion process.
- `part_a_clean.py` – Data cleaning process.
- `build_db.py` – SQLite database creation and loading.
- `test_constraints.py` – Database constraint testing.

## Step 2: Data Ingestion

Implemented the data ingestion process using Python.

The ingestion workflow includes:

- Reading source data.
- Implementing pagination.
- Handling retries for unsuccessful requests.
- Removing duplicate records.
- Preparing the ingested data for further processing.

## Step 3: Data Cleaning

Used Python and Pandas to clean and prepare the datasets.

The cleaning process included:

- Handling missing values.
- Identifying and managing invalid values.
- Preparing subscriber information.
- Cleaning monthly usage records.
- Cleaning customer support ticket records.
- Creating cleaned CSV files in `data/clean/`.

The cleaned datasets include:

- `subscribers.csv`
- `monthly_usage.csv`
- `tickets.csv`

## Step 4: Database Schema Creation

Created `schema.sql` to define the relational database structure.

The database contains five tables:

1. `plans`
2. `subscribers`
3. `agents`
4. `tickets`
5. `monthly_usage`

The schema uses:

- Primary keys.
- Foreign key relationships.
- NOT NULL constraints.
- UNIQUE constraints.
- Default values.
- A composite primary key for monthly usage records.

## Step 5: SQLite Database Creation

Created `build_db.py` to build and populate the SQLite database.

The script:

- Reads the SQL schema.
- Creates the database `care.db`.
- Loads data into the tables in the required order.
- Enables foreign key enforcement.
- Checks foreign key integrity.
- Generates a database row-count report.

### Database row counts

| Table | Records |
|---|---:|
| plans | 8 |
| subscribers | 2,388 |
| agents | 30 |
| tickets | 3,568 |
| monthly_usage | 14,328 |

The row counts are saved in:

`outputs/db_counts.csv`

## Step 6: Database Constraint Testing

Created `test_constraints.py` to verify database constraints.

The tests cover:

- Foreign key validation for an unknown plan.
- Foreign key validation for an unknown subscriber in tickets.
- Duplicate subscriber primary key.
- Duplicate subscriber phone number.
- NOT NULL validation for subscriber name.
- Default values for country and support calls.

The results are saved in:

`outputs/constraint_tests.csv`

---

# Part B – SQL Analysis

## Step 1: Creating SQL Queries

Created `queries.sql` containing nine named SQL queries.

Each query is identified using the required naming convention:

`-- name: query_name`

## Step 2: Q01 – Subscriber Filtering

Query name: `q01_filter`

Filtered subscribers based on:

- City: Delhi or Pune.
- Monthly charges between ₹600 and ₹900.
- Names beginning with the letter A.

Used:

- `IN`
- `BETWEEN`
- `LIKE`
- `ORDER BY`
- `LIMIT`
- `OFFSET`

The query returns the required 10 records.

## Step 3: Q02 – Plan Summary

Query name: `q02_plan_summary`

Calculated plan-level customer statistics, including:

- Number of subscribers per plan.
- Average monthly charges.
- Customer churn percentage.

Used:

- `INNER JOIN`
- `GROUP BY`
- `COUNT()`
- `AVG()`
- `SUM()`

## Step 4: Q03 – Include All Plans

Query name: `q03_plan_leftjoin`

Retrieved all available plans, including plans with no matching subscribers.

Used:

- `LEFT JOIN`
- `COUNT()`
- `GROUP BY`

## Step 5: Q04 – Identify Idle Agents

Query name: `q04_idle_agents`

Identified agents who have not handled any customer support tickets.

Used:

- `LEFT JOIN`
- `IS NULL`

## Step 6: Q05 – SQL Set Operations

Query name: `q05_set_operations`

Compared subscribers associated with billing and router support tickets.

Used:

- `UNION ALL`
- `UNION`
- `INTERSECT`
- `EXCEPT`
- Common Table Expressions (CTEs)

Calculated the number of subscribers in each set operation.

## Step 7: Q06 – Slow Billing Ticket Resolution

Query name: `q06_slow_billing_subscribers`

Identified the five subscribers with the highest average resolution times for closed billing tickets, where their averages exceeded the overall average.

Used:

- Common Table Expressions (CTEs).
- `AVG()`
- `COUNT()`
- Subqueries.
- `ORDER BY`
- `LIMIT`

## Step 8: Q07 – Top Subscribers by City

Query name: `q07_top_per_city`

Identified the top three subscribers in each city based on monthly charges.

Calculated city-level average monthly charges.

Used:

- `ROW_NUMBER()`
- `RANK()`
- `DENSE_RANK()`
- Window functions.
- `PARTITION BY`

## Step 9: Q08 – Monthly Usage Trend

Query name: `q08_usage_trend`

Compared October data usage with September usage for every subscriber.

Calculated:

- October usage.
- September usage.
- Percentage change in usage.
- Three-month moving average.

Used:

- `LAG()`
- `AVG() OVER()`
- Window functions.
- `ROWS BETWEEN 2 PRECEDING AND CURRENT ROW`

## Step 10: Q09 – Subscriber Feature Dataset

Query name: `q09_features`

Combined subscriber, plan, support ticket, and monthly usage information into a single subscriber-level dataset.

The query includes:

- Subscriber details.
- Plan line and contract information.
- Monthly charges and support calls.
- Ticket counts.
- Average ticket resolution time.
- High-priority ticket counts.
- Monthly usage trends.
- Cancellation and churn information.

Used:

- Common Table Expressions (CTEs).
- `INNER JOIN`
- `LEFT JOIN`
- Window functions.
- `LAG()`
- Moving averages.
- Aggregate functions.

The intended output is:

`outputs/subscriber_features.csv`

---

# Technologies Used

- Python
- Pandas
- SQLite
- SQL
- CSV
- Visual Studio Code

# Project Outputs

The project generates the following outputs:

| Output file | Description |
|---|---|
| `outputs/db_counts.csv` | Database table row counts |
| `outputs/constraint_tests.csv` | Database constraint test results |
| `outputs/q01_unpaged_rows.txt` | Q01 result count without pagination |
| `outputs/subscriber_features.csv` | Subscriber-level feature dataset |
| `outputs/sql_pandas_reconciliation.csv` | SQL and Pandas reconciliation |
| `outputs/engine_comparison.csv` | Query execution time comparison |

# Project Status

### Completed or drafted

- Data ingestion workflow.
- Data cleaning workflow.
- SQLite database creation.
- Database row-count verification.
- Initial constraint testing.
- Nine named SQL queries drafted in `queries.sql`.

### Remaining verification and tasks

- Complete the country default constraint test.
- Execute and validate all nine SQL queries.
- Generate the Q01 unpaged row count.
- Export the Q09 subscriber feature dataset.
- Reconcile selected SQL results against Pandas.
- Reconcile Q07 using DuckDB.
- Compare query execution times across SQLite, Pandas, and DuckDB.
- Verify all final output files against the assignment acceptance criteria.

---

## Conclusion

This project establishes a data preparation and analytical workflow for Airtel customer retention. It combines Python-based data processing with relational database design and SQL analytics to prepare customer-level information for further retention analysis.