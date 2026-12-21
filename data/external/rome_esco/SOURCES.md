# ROME → ESCO → ISCO-08 / MASCO 2020 (Phase 8 Step 5.2)

Downloaded 10 December 2026. Used by `src/esco.py` (`rome_masco`) to give each ADEM job sheet (ROME code) its MASCO 2020 unit group.

| File | What it is | Source |
| --- | --- | --- |
| `rome_arboprincipale-octobre-2026.xlsx` | ROME main tree: 1,923 job sheets (e.g. C1105) and their 14,330 job titles ("appellations", OGR codes). France Travail open data, licence ouverte, 19 October 2026. | https://www.francetravail.org/opendata/repertoire-operationnel-des-meti.html?type=article |
| `EURESmapping_occs_FR.csv` | Official mapping, ROME 4.0 job titles (25M06) ↔ ESCO 1.0.9 occupations, by France Travail, version V1.1, 19 Nov 2025. **Used.** | https://esco.ec.europa.eu/en/use-esco/eures-countries-mapping-tables |
| `EURESmapping_occs_FR_v1.1.csv` | Older official mapping, ROME 3.0 job titles ↔ ESCO 1.1, by Pôle emploi, V1.4, 13 Jul 2022. **Used only as a check.** | same page |

ESCO occupations → ISCO-08 unit groups come from the ESCO API (cached in `data/external/esco_rome_occupations.json`).
MASCO 2020 is built on ISCO-08 and shares its 4-digit unit groups; the English titles shown are ISCO-08 titles.
Check the MASCO wording and 6-digit job titles on e-MASCO (emasco.mohr.gov.my) before publishing.
