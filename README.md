# Wikimedia Affiliate Data Management & Quality Pipeline

A reproducible, end-to-end data engineering and quality-stewardship pipeline built on real public data from the [Wikimedia Affiliates Data Portal — Reports](https://meta.wikimedia.org/wiki/Wikimedia_Affiliates_Data_Portal/Reports).

Designed to demonstrate practical organizational data management, schema-aware quality classification, provenance tracking, SQLite storage, and reusable SQL reporting.

## Key Findings (Snapshot: 186 Affiliates)
- **Affiliate composition:** 142 Wikimedia User Groups (`WUG`), 40 Wikimedia Chapters (`Chap`), 2 Other Organizations (`AOrg`), and 2 Thematic Organizations (`ThOrg`).
- **Operational reporting status (`Notes on Reporting`):** 167 Compliant, 11 New affiliate, 5 Report past due, 2 Not Required, and 1 Deferred (0 missing values).
- **Source completeness vs. compliance:** While 183 of 186 records leave `Reporting Status` blank (populated only for `Not Required` and `Deferred`), **all 186 records** carry an operational status in `Notes on Reporting`. Rather than imputing or overwriting source fields, missing `Reporting Status` is flagged as an informational schema-completeness observation.
- **Refined quality audit (235 flagged instances):**
  - **183** `Info - Schema Completeness` (`Reporting Status` blank)
  - **38** `Info - Expected Placeholder` (`'-'` values belonging exclusively to `New affiliate` or `Not Required` records)
  - **14** `Review - Unspecified Reference` (`Compliant` affiliates with `'-'` in `Financial Reports`, surfaced as genuine follow-up candidates rather than errors)

## Project Structure
```text
Wikimedia_Affiliate_data_pipeline/
├── data/
│   ├── raw/
│   │   └── wikimedia_affiliates_raw.csv
│   └── Processed/
│       ├── wikimedia_affiliates_clean.csv
│       └── affiliates.db
├── notebooks/
│   └── affiliate_data_pipeline.py
├── reports/
│   ├── data_quality_issues.csv
│   ├── data_quality_summary.csv
│   └── pipeline_provenance.csv
├── sql/
│   └── reporting_queries.sql
├── src/
├── .gitignore
├── README.md
└── requirements.txt