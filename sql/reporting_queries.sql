-- Wikimedia Affiliate Data Management & Quality Pipeline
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
