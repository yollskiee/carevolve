"""Project paths and fixed settings. Edit RAW_DIR if your CSVs live elsewhere."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# The six ADEM CSVs (luxembourg_skills_YYYY-YYYY.csv). Kept outside the project so they are never edited.
RAW_DIR = ROOT.parent / "Article"
PROCESSED_DIR = ROOT / "data" / "processed"
FIG_DIR = ROOT / "reports" / "figures"
TABLE_DIR = ROOT / "reports" / "tables"
MODEL_DIR = ROOT / "models"

SEED = 42
IT_PREFIX = "M18"  # ROME family: Systemes d'information et de telecommunication

# Study window (Phase 4, step 1). Aug-Oct 2026 are dropped: ads still being registered,
# so counts are too low (Sep 2026 = 71% of the same month in 2023-2025, all sectors).
DATA_START = "2015-01-01"
DATA_END = "2026-07-01"          # last month kept (inclusive)

# Time split by whole years, so every model is tested on years it never saw.
# Anything learned from the data (skill filters, thresholds, scalers) is fitted on TRAIN only.
TRAIN_END_YEAR = 2022            # train: 2015-2022 (96 months)
VALID_YEAR = 2023                # validation: tuning and model choice (12 months)
TEST_START_YEAR = 2024           # test: Jan 2024 - Jul 2026 (31 months), used once at the end

# English role names for the IT ROME codes (Phase 4 may merge the tiny ones).
ROLE_NAMES = {
    "M1801": "Systems Administrator",
    "M1802": "IT Support and Expertise",
    "M1803": "IT Manager",
    "M1804": "Telecom Network Engineer",
    "M1805": "Software Developer",
    "M1806": "IT Consultant / Business Analyst",
    "M1807": "Communication Systems Operator",
    "M1808": "GIS Specialist",
    "M1810": "IT Operations",
}

# Malaysian equivalent of each role (Phase 4, step 2). MASCO 2020 is built on ISCO-08 and shares
# its 4-digit unit groups; the full 6-digit MASCO job title should be confirmed on e-MASCO
# (emasco.mohr.gov.my). Main unit group first; M1802 also covers 3512 ICT user support technicians.
ROLE_MASCO = {
    "M1801": ("2522", "Systems administrators"),
    "M1802": ("2529", "Database and network professionals not elsewhere classified"),
    "M1803": ("1330", "Information and communications technology service managers"),
    "M1804": ("2153", "Telecommunications engineers"),
    "M1805": ("2512", "Software developers"),
    "M1806": ("2511", "Systems analysts"),
    "M1807": ("3522", "Telecommunications engineering technicians"),
    "M1808": ("2165", "Cartographers and surveyors"),
    "M1810": ("3511", "Information and communications technology operations technicians"),
}

# Which roles are modelled (Phase 4, step 2), decided on TRAIN years only:
MIN_MEDIAN_MONTHLY = 10    # >= 10 vacancies in a typical month -> monthly forecasts (one ad moves a share by <= 10%)
MIN_TRAIN_VACANCIES = 100  # >= 100 training vacancies (about 1 a month) -> quarterly forecasts + recommender
POSITIONS_CAP = 10         # positions per vacancy capped here; demand is counted in vacancies, not positions

# Skill filtering (Phase 4, step 4), measured on TRAIN years only:
MIN_SKILL_TRAIN_VACANCIES = 30   # rarer skills are dropped (keeps ~480 skills, ~96% of skill mentions)
NEAR_DUP_JACCARD = 0.8           # two skills that share >= 80% of their ads are one skill: merged

# Monthly shares and spikes (Phase 4, step 5):
COPY_MIN_SKILLS = 5              # identical ads (same month, role, canton, sector and the same >= 5 skills) count once
MIN_MEDIAN_QUARTERLY = 10        # skills with >= 10 ads in a typical training quarter are forecast quarterly
SPIKE_Z = 3.5                    # robust z-score above which a month is flagged as a spike (checked, then kept)
