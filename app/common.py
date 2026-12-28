"""What the screens use from the app, in one import: session state, actions and shared layout.

The code is in app/state/ (skills, plan, confirmations, results) and app/layout.py. The student's skills live in
st.session_state["skills"], the one source of truth; nothing is written to disk.
"""
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:     # `streamlit run` adds app/, not the project folder that holds carevolve/
    sys.path.insert(0, str(ROOT))

import ui  # noqa: E402,F401
from carevolve import services as ah  # noqa: E402,F401
from carevolve import engine as rec  # noqa: E402,F401
from carevolve.domain import skill_names as sn  # noqa: E402,F401
from state.keys import (  # noqa: E402,F401
    PICKER_KEY,
    STUDIO_KEY,
    SEQ_KEY,
    SKILLS_KEY,
    PLAN_KEY,
    FLASH_KEY,
    GAP_LAST_KEY,
    IMPORTED_KEY,
    DECLINED_KEY,
    FILES_KEY,
    MODE_KEY,
    TOOLS_KEY,
    DONE_KEY,
    RESULTS_KEY,
    CONFIRM_KEY,
    GO_KEY,
    PAGE_KEY,
    LINK_KEY,
    EXAMPLE_ON_HOME,
)
from state.results import (  # noqa: E402,F401
    drop_stale_results,
    load_assets,
    load_skill_table,
    load_catalogue,
    offered,
    figures,
    SESSION_RESULTS,
    _remember,
    result_for,
    current_result,
    gaps_for,
    career_gaps,
)
from state.profile import (  # noqa: E402,F401
    _store,
    set_skills,
    import_declined,
    add_imported,
    tools,
    my_name,
    clear_all,
    picker_changed,
    sync_picker,
    consume_studio,
    studio_seq,
    have_skill,
)
from state.plan import (  # noqa: E402,F401
    toggle_plan,
    clear_plan,
    done_id,
    activity_done,
    mark_done,
    _prune_done,
    plan_size,
)
from state.confirm import (  # noqa: E402,F401
    CONFIRM_TITLES,
    CONFIRM_ACTIONS,
    apply_example_link,
    at_stake,
    would_lose,
    _ask,
    _use_example,
    example_pressed,
    clear_all_pressed,
    clear_plan_pressed,
    on_screen,
    go_on,
    _dismissed,
    _names,
    _count,
    _confirm_body,
    _apply,
    confirm_pending,
)
from state.feedback import (  # noqa: E402,F401
    flash,
    show_flash,
)
from layout import (  # noqa: E402,F401
    database_errors,
    profile_menu,
    footer,
    locked,
)
from state.session import plan, skills  # noqa: E402,F401
