"""The recommender's public interface, used by the services, the app, notebooks and tests."""
from carevolve.config import ROLE_MASCO, ROLE_NAMES
from carevolve.data.assets import OTHER_FILE, RANKER_FILE, load_app_assets
from carevolve.domain.other_jobs import (
    OTHER_MIN_COMMON,
    OTHER_MIN_SHARE,
    OTHER_TYPES,
    masco_label,
    other_jobs,
    other_jobs_scores,
)
from carevolve.domain.recommender import recommend, skill_columns, skill_gap, specialisation_of
from carevolve.domain.scoring import (
    CATEGORY_ORDER,
    DEFAULT_RANKER,
    GAP_KINDS,
    HIDDEN_LABELS,
    IMPLY_MIN_ADS,
    IMPLY_MIN_SHARE,
    RECENT_START,
    ROLE_CODE,
    SHRINK_ADS,
    expand_skills,
    gap_scores,
    implied_skills,
    role_push,
    target_shares,
)
from carevolve.pipeline.market import market_categories
from carevolve.pipeline.other_jobs import (
    NAMES_FILE,
    OTHER_MIN_ADS,
    OTHER_MIN_SKILLS,
    build_other_jobs,
    load_other_job_ads,
)

__all__ = ['ROLE_CODE', 'RECENT_START', 'SHRINK_ADS', 'CATEGORY_ORDER', 'GAP_KINDS', 'IMPLY_MIN_ADS', 'IMPLY_MIN_SHARE', 'HIDDEN_LABELS', 'DEFAULT_RANKER', 'target_shares', 'role_push', 'implied_skills', 'expand_skills', 'gap_scores', 'skill_columns', 'specialisation_of', 'skill_gap', 'recommend', 'OTHER_TYPES', 'other_jobs_scores', 'masco_label', 'OTHER_MIN_COMMON', 'OTHER_MIN_SHARE', 'other_jobs', 'OTHER_MIN_ADS', 'OTHER_MIN_SKILLS', 'NAMES_FILE', 'load_other_job_ads', 'build_other_jobs', 'market_categories', 'RANKER_FILE', 'OTHER_FILE', 'load_app_assets', 'ROLE_MASCO', 'ROLE_NAMES']
