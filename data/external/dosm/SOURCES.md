# DOSM files used in Phase 5 Step 6

Source: Department of Statistics Malaysia (DOSM), *Big Data Analytics: Job Market Insights* (online job ads from private recruitment websites, coded to MASCO 2020 and MSIC 2008). Downloaded 9 December 2026.

| File | What it is | Where it came from |
| --- | --- | --- |
| `dosm_jmi_summary_table_q3_2026.xlsx` | Official summary table from the Q3 2026 release: job offerings per quarter, Q1 2020 to Q3 2026, by major occupation group, economic activity, job level, job type and education level. Kept exactly as downloaded. | Release page https://www.dosm.gov.my/portal-main/release-content/big-data-analytics-job-market-insights-q32026, data file https://www.dosm.gov.my/portal-main/release-document-log?release_document_id=21823 |
| `dosm_top_jobs_software_developers.csv` | Typed by hand from the press text of each quarterly release: whether Software Developers (MASCO 2512) are in the five most in-demand jobs, with the number of job offerings when the release gives it. One source URL per row. | The release pages listed in the file |

Notes:
- DOSM revises past quarters: for example, Q1 2020 is 49,372 in the Q4 2024 release and 54,469 in the Q3 2026 release. Only the latest file is used.
- A large and changing share of offerings is "Unclassified" by economic activity, so sector shares are computed over classified offerings.
- Quarters Q3 2022, Q2 2024 and Q1 2025 are missing from the Software Developers file because their press text could not be read.
- DOSM states that online job ads do not cover all vacancies in Malaysia.
