
# %% [markdown]
# # Wikimedia Affiliate Data Management & Quality Pipeline
#
# Objective:
# Build a reproducible data pipeline to acquire,
# transform, validate and analyze Wikimedia affiliate data.

# %% 
# 1. Import libraries

import pandas as pd
import numpy as np
import requests

from pathlib import Path
from io import StringIO
from IPython.display import display

from datetime import datetime, timezone

pd.set_option("display.max_columns", None)
pd.set_option("display.max_colwidth", 100)

print("Environment initialized successfully.")

# %% 
# 2. Define project directories

ROOT = Path.cwd()

# If running from the notebooks directory, use its parent
if ROOT.name == "notebooks":
    ROOT = ROOT.parent

RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
REPORT_DIR = ROOT / "reports"

for directory in [RAW_DIR, PROCESSED_DIR, REPORT_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

print("Project directories initialized.")

# %% 
# 3. Define Wikimedia source

SOURCE_URL = (
    "https://meta.wikimedia.org/wiki/"
    "Wikimedia_Affiliates_Data_Portal/Reports"
)

HEADERS = {
    "User-Agent": "AffiliateDataPortfolio/1.0 (educational research)"
}

# %% 
# 4. Acquire real Wikimedia data

response = requests.get(
    SOURCE_URL,
    headers=HEADERS,
    timeout=30
)

response.raise_for_status()

tables = pd.read_html(StringIO(response.text))

print(f"Successfully retrieved {len(tables)} HTML tables.")

# %% 
# 5. Identify affiliate reporting table

df_raw = None

for table in tables:

    columns = [
        str(column).strip().lower()
        for column in table.columns
    ]

    if "affiliate code" in columns and "name" in columns:
        df_raw = table.copy()
        break

if df_raw is None:
    raise ValueError("Affiliate reporting table not found.")

print("Affiliate reporting dataset identified.")

# %% 
# 6. Inspect original data

display(df_raw.head(10))

print("Dataset dimensions:", df_raw.shape)

print("\nColumn names:")
print(df_raw.columns.tolist())

# %% 
# 7. Save original dataset

raw_file = RAW_DIR / "wikimedia_affiliates_raw.csv"

df_raw.to_csv(
    raw_file,
    index=False,
    encoding="utf-8"
)

print(f"Raw dataset saved: {raw_file}")
# %% 
# 8. Dataset structure

print("Dataset dimensions:", df_raw.shape)

print("\nData types:")
display(df_raw.dtypes)

print("\nDataset information:")
df_raw.info()
# %%
# %% 
# 9. Missing value analysis

missing_values = pd.DataFrame({
    "Missing_Count": df_raw.isna().sum(),
    "Missing_Percentage": (
        df_raw.isna().mean() * 100
    ).round(2)
})

missing_values = missing_values.sort_values(
    by="Missing_Percentage",
    ascending=False
)

display(missing_values)
# %%
# %% 
# 10. Duplicate analysis

print(
    "Exact duplicate rows:",
    df_raw.duplicated().sum()
)

print(
    "Duplicate affiliate codes:",
    df_raw["Affiliate Code"].duplicated().sum()
)

print(
    "Duplicate organization names:",
    df_raw["Name"].duplicated().sum()
)

# Inspect potential duplicate affiliate codes
duplicate_codes = df_raw[
    df_raw["Affiliate Code"].duplicated(keep=False)
].sort_values("Affiliate Code")

display(duplicate_codes)
# %%
# %% 
# 11. Categorical distributions

categorical_columns = [
    "Type",
    "Fiscal Year",
    "Reporting Month",
    "Reporting Status",
    "Notes on Reporting"
]

for column in categorical_columns:

    print(f"\nDistribution: {column}")

    display(
        df_raw[column]
        .value_counts(dropna=False)
        .to_frame("Frequency")
    )
# %%
# %% 
# 12. Reporting completeness analysis

reporting_columns = [
    "Activities Reports",
    "Financial Reports"
]

for column in reporting_columns:

    print(f"\n{column}")

    display(
        df_raw[column]
        .value_counts(dropna=False)
        .to_frame("Frequency")
    )
# %%
# 13. Create working dataset

df = df_raw.copy()

# Remove unnecessary whitespace from column names
df.columns = df.columns.str.strip()

# Standardize whitespace in text fields
text_columns = df.select_dtypes(include=["object", "str"]).columns

for column in text_columns:
    df[column] = (
        df[column]
        .astype("string")
        .str.strip()
        .str.replace(r"\s+", " ", regex=True)
    )

print("Working dataset created.")
print("Original records:", len(df_raw))
print("Working records:", len(df))
# %%
# %% 14. Standardize affiliate types

affiliate_type_mapping = {
    "WUG": "Wikimedia User Group",
    "Chap": "Wikimedia Chapter",
    "ThOrg": "Thematic Organization",
    "AOrg": "Other Organization"
}

df["Affiliate Type"] = (
    df["Type"]
    .map(affiliate_type_mapping)
    .fillna("Unknown Type")
)

display(
    df[["Affiliate Code", "Name", "Type", "Affiliate Type"]]
    .head(10)
)
# %% 
# 15. Classify reporting information

def classify_report(value):

    if pd.isna(value):
        return "Missing"

    value = str(value).strip()

    if value == "-":
        return "Unspecified"

    if value.lower() == "not required":
        return "Not Required"

    if value.lower() == "pending report":
        return "Pending"

    return "Report Reference"


report_columns = [
    "Activities Reports",
    "Financial Reports"
]

for column in report_columns:

    new_column = column + " Classification"

    df[new_column] = df[column].apply(classify_report)

display(
    df[
        [
            "Affiliate Code",
            "Activities Reports",
            "Activities Reports Classification",
            "Financial Reports",
            "Financial Reports Classification"
        ]
    ].head(15)
)
# %%
# 16. Investigate reporting status completeness

df["Reporting Status Missing"] = (
    df["Reporting Status"].isna()
)

status_investigation = pd.crosstab(
    df["Reporting Status Missing"],
    df["Notes on Reporting"],
    margins=True
)

display(status_investigation)

print(
    "Missing Reporting Status:",
    df["Reporting Status Missing"].sum()
)
# %%
#  17. Data quality validation

issues = []

def record_issue(row_index, affiliate_code, column,
                 issue_type, original_value, severity):

    issues.append({
        "Row Index": row_index,
        "Affiliate Code": affiliate_code,
        "Column": column,
        "Issue Type": issue_type,
        "Original Value": original_value,
        "Severity": severity
    })


for index, row in df.iterrows():

    code = row["Affiliate Code"]

    # Missing reporting status
    if pd.isna(row["Reporting Status"]):
        record_issue(
            index, code,
            "Reporting Status",
            "Missing Reporting Status",
            None,
            "Medium"
        )

    # Unspecified activity report
    if row["Activities Reports"] == "-":
        record_issue(
            index, code,
            "Activities Reports",
            "Unspecified Report Reference",
            "-",
            "Medium"
        )

    # Unspecified financial report
    if row["Financial Reports"] == "-":
        record_issue(
            index, code,
            "Financial Reports",
            "Unspecified Report Reference",
            "-",
            "Medium"
        )

    # Missing fiscal year
    if row["Fiscal Year"] == "-":
        record_issue(
            index, code,
            "Fiscal Year",
            "Missing Fiscal Year Reference",
            "-",
            "Medium"
        )

    # Missing reporting month
    if row["Reporting Month"] == "-":
        record_issue(
            index, code,
            "Reporting Month",
            "Missing Reporting Month",
            "-",
            "Medium"
        )


issue_log = pd.DataFrame(issues)

display(issue_log.head(20))

print("Total identified issues:", len(issue_log))
# %%
# 18. Data quality summary

quality_summary = (
    issue_log
    .groupby(["Column", "Issue Type"])
    .size()
    .reset_index(name="Issue Count")
    .sort_values("Issue Count", ascending=False)
)

display(quality_summary)

print("Total affiliates:", len(df))
print("Total quality issues:", len(issue_log))
print(
    "Affiliates with at least one flagged issue:",
    issue_log["Affiliate Code"].nunique()
)
# %%
# 19. Export cleaned data and reports

clean_file = PROCESSED_DIR / "wikimedia_affiliates_clean.csv"

issue_file = REPORT_DIR / "data_quality_issues.csv"

summary_file = REPORT_DIR / "data_quality_summary.csv"

df.to_csv(clean_file, index=False)

issue_log.to_csv(issue_file, index=False)

quality_summary.to_csv(summary_file, index=False)

print("Export completed.")

print("Clean dataset:", clean_file)
print("Issue log:", issue_file)
print("Quality summary:", summary_file)
# %%
df[['Affiliate Type','Affiliate Code']].head(10)
# %%
display(quality_summary.sort_values(
    by="Issue Count",
    ascending=False
))
# %%
# 21 - Investigate missing Reporting Status vs Notes on Reporting
reporting_status_check = pd.crosstab(
    df["Reporting Status Missing"],
    df["Notes on Reporting"],
    margins=True
)
display(reporting_status_check)
# %%
# 22 - Inspect '-' values against Notes on Reporting
dash_check_cols = ["Fiscal Year", "Reporting Month", "Financial Reports", "Activities Reports"]

for col in dash_check_cols:
    print(f"\n--- {col} == '-' by Notes on Reporting ---")
    ct = pd.crosstab(df[col] == "-", df["Notes on Reporting"], margins=True)
    display(ct)
# %%
#  - Print '-' breakdown for remaining 3 columns
for col in ["Fiscal Year", "Reporting Month", "Financial Reports"]:
    print(f"\n=== {col} == '-' by Notes on Reporting ===")
    print(pd.crosstab(df[col] == "-", df["Notes on Reporting"], margins=True).to_string())
# %%
# 23 - Finalize QC severity, add provenance checks, and export CSVs
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd

# Automatically locate the project root (Wikimedia_Affiliate_data_pipeline/)
cwd = Path.cwd()
PROJECT_ROOT = cwd.parent if cwd.name == "notebooks" else cwd

DATA_PROCESSED_DIR = PROJECT_ROOT / "data" / "Processed"
REPORTS_DIR = PROJECT_ROOT / "reports"

print(f"Using PROJECT_ROOT: {PROJECT_ROOT}")
print(f"Processed dir:      {DATA_PROCESSED_DIR}")
print(f"Reports dir:        {REPORTS_DIR}")

# 1. Load your existing issue log from the root reports/ folder
issues_log = pd.read_csv(REPORTS_DIR / "data_quality_issues.csv")

# 2. Basic validation checks on df
required_cols = [
    "Affiliate Code", "Name", "Type", "Activities Reports",
    "Financial Reports", "Fiscal Year", "Reporting Month",
    "Reporting Status", "Notes on Reporting"
]
missing_required = [c for c in required_cols if c not in df.columns]
assert not missing_required, f"Missing required columns: {missing_required}"
assert df["Affiliate Code"].is_unique, "Duplicate Affiliate Codes detected!"
assert len(df) > 0, "Dataset is empty!"

# 3. Refined QC severity mapping (using Notes on Reporting context)
notes_map = df.set_index("Affiliate Code")["Notes on Reporting"].to_dict()

def refine_severity(row):
    col = row["Column"]
    note = notes_map.get(row["Affiliate Code"], "")
    if col == "Reporting Status":
        return "Info - Schema Completeness"
    if col == "Financial Reports" and note == "Compliant":
        return "Review - Unspecified Reference"
    if note in ("New affiliate", "Not Required"):
        return "Info - Expected Placeholder"
    return "Review - Check Source"

issues_log["Severity"] = issues_log.apply(refine_severity, axis=1)

# 4. Build refined summary
refined_summary = (
    issues_log.groupby(["Column", "Issue Type", "Severity"], as_index=False)
    .size()
    .rename(columns={"size": "Issue Count"})
    .sort_values(by="Issue Count", ascending=False)
)

# 5. Add provenance metadata
provenance = pd.DataFrame([{
    "source_url": "https://meta.wikimedia.org/wiki/Wikimedia_Affiliates_Data_Portal/Reports",
    "extraction_date_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    "retrieval_timestamp_utc": datetime.now(timezone.utc).isoformat(),
    "row_count": len(df),
    "column_count": len(df.columns),
    "unique_affiliate_codes": df["Affiliate Code"].nunique(),
    "total_flagged_instances": len(issues_log),
    "review_level_instances": (issues_log["Severity"].str.startswith("Review")).sum()
}])

# 6. Export directly to your existing root folders (no os.makedirs needed)
df.to_csv(DATA_PROCESSED_DIR / "wikimedia_affiliates_clean.csv", index=False)
issues_log.to_csv(REPORTS_DIR / "data_quality_issues.csv", index=False)
refined_summary.to_csv(REPORTS_DIR / "data_quality_summary.csv", index=False)
provenance.to_csv(REPORTS_DIR / "pipeline_provenance.csv", index=False)

print("\n=== Refined Quality Summary ===")
print(refined_summary.to_string(index=False))
print("\n=== Provenance Metadata ===")
print(provenance.to_string(index=False))
# %%
# 24 - Build and verify SQLite database
import sqlite3

DB_PATH = DATA_PROCESSED_DIR / "affiliates.db"

# Load the finalized CSVs from disk to guarantee reproducibility
df_clean = pd.read_csv(DATA_PROCESSED_DIR / "wikimedia_affiliates_clean.csv")
df_issues = pd.read_csv(REPORTS_DIR / "data_quality_issues.csv")
df_summary = pd.read_csv(REPORTS_DIR / "data_quality_summary.csv")
df_provenance = pd.read_csv(REPORTS_DIR / "pipeline_provenance.csv")

with sqlite3.connect(DB_PATH) as conn:
    df_clean.to_sql("affiliates", conn, if_exists="replace", index=False)
    df_issues.to_sql("data_quality_issues", conn, if_exists="replace", index=False)
    df_summary.to_sql("data_quality_summary", conn, if_exists="replace", index=False)
    df_provenance.to_sql("pipeline_provenance", conn, if_exists="replace", index=False)

    # Verify table row counts and Affiliate Code uniqueness
    check_query = """
    SELECT 'affiliates' AS table_name, COUNT(*) AS row_count FROM affiliates
    UNION ALL
    SELECT 'data_quality_issues', COUNT(*) FROM data_quality_issues
    UNION ALL
    SELECT 'data_quality_summary', COUNT(*) FROM data_quality_summary
    UNION ALL
    SELECT 'pipeline_provenance', COUNT(*) FROM pipeline_provenance;
    """
    counts = pd.read_sql(check_query, conn)
    unique_codes = pd.read_sql(
        "SELECT COUNT(DISTINCT \"Affiliate Code\") AS unique_codes FROM affiliates;",
        conn
    )

print(f"Database created at: {DB_PATH}\n")
print("=== Table Row Counts ===")
print(counts.to_string(index=False))
print(f"\nUnique Affiliate Codes in SQLite: {unique_codes['unique_codes'].iloc[0]}")
# %%
# 25 - Create reusable SQL reporting queries and run them against SQLite
import sqlite3
import pandas as pd

SQL_DIR = PROJECT_ROOT / "sql"
SQL_DIR.mkdir(exist_ok=True)

sql_script = """-- Wikimedia Affiliate Data Management & Quality Pipeline
-- Reusable reporting queries for affiliates.db

-- 1. Affiliate counts by standardized type
SELECT
    "Affiliate Type",
    "Type",
    COUNT(*) AS affiliate_count,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM affiliates), 2) AS pct_of_total
FROM affiliates
GROUP BY "Affiliate Type", "Type"
ORDER BY affiliate_count DESC;

-- 2. Distribution of Notes on Reporting
SELECT
    "Notes on Reporting",
    COUNT(*) AS affiliate_count,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM affiliates), 2) AS pct_of_total
FROM affiliates
GROUP BY "Notes on Reporting"
ORDER BY affiliate_count DESC;

-- 3. Quality issues summarized by severity
SELECT
    "Severity",
    COUNT(*) AS issue_count
FROM data_quality_issues
GROUP BY "Severity"
ORDER BY issue_count DESC;

-- 4. Review candidates: Compliant affiliates with '-' in Financial Reports
SELECT
    "Affiliate Code",
    "Name",
    "Affiliate Type",
    "Notes on Reporting",
    "Activities Reports",
    "Financial Reports"
FROM affiliates
WHERE "Notes on Reporting" = 'Compliant'
  AND "Financial Reports" = '-'
ORDER BY "Affiliate Type", "Name";
"""

sql_file = SQL_DIR / "reporting_queries.sql"
sql_file.write_text(sql_script, encoding="utf-8")
print(f"Saved reusable SQL file to: {sql_file}\n")

# Run each query directly against SQLite to verify
queries = {
    "1. Affiliates by Type": """
        SELECT "Affiliate Type", "Type", COUNT(*) AS affiliate_count
        FROM affiliates
        GROUP BY "Affiliate Type", "Type"
        ORDER BY affiliate_count DESC;
    """,
    "2. Notes on Reporting": """
        SELECT "Notes on Reporting", COUNT(*) AS affiliate_count
        FROM affiliates
        GROUP BY "Notes on Reporting"
        ORDER BY affiliate_count DESC;
    """,
    "3. Quality Issues by Severity": """
        SELECT "Severity", COUNT(*) AS issue_count
        FROM data_quality_issues
        GROUP BY "Severity"
        ORDER BY issue_count DESC;
    """,
    "4. Review Candidates (Compliant + '-' Financial Reports)": """
        SELECT "Affiliate Code", "Name", "Affiliate Type", "Financial Reports"
        FROM affiliates
        WHERE "Notes on Reporting" = 'Compliant'
          AND "Financial Reports" = '-'
        ORDER BY "Affiliate Type", "Name";
    """
}

with sqlite3.connect(DB_PATH) as conn:
    for title, query in queries.items():
        print(f"=== {title} ===")
        print(pd.read_sql(query, conn).to_string(index=False))
        print()
# %%
