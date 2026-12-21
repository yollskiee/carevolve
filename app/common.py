"""Shared pieces of the Carevolve app: the engine (loaded once), the student's skills and learning plan, the profile
menu of the result screens and the note at the foot of each screen.

The student's skills live in st.session_state["skills"] (a list of skill labels), the one source of truth. The skill
studio and the "Your skills" box on My skills are views of it: both are drawn from the list on every run, and each
changes the list when the student uses it. (Phase 10 redesign. The old screen deleted widget keys to redraw its search
box and browse buttons; in the browser this could empty the list when the type of skill or the area changed, or after
an example student was loaded. Widget keys are no longer deleted: the box gets its value from the list before it is
drawn, and the studio sends the whole list with a sequence number.)

The learning plan, the skills the student has saved to learn for each career, lives in st.session_state["plan"] for the
session (nothing is written to disk). Skills the student has, or implies, are taken out of it.

Skills imported from a resume (resume_card.py) join the same list. The session remembers which skills came from a
resume and which of them the student turned down (unticked in the review, or removed later), so that importing a
resume again never ticks them by itself; it keeps no resume text.

17 Dec 2026 (final improvement 1, protect the student's work): an action that would throw work away (an example
student over a profile with skills or a plan, a link with ?example=..., Clear all skills, Clear my plan) is not done
when the button is pressed. It is kept as a request and a dialog asks first (confirm_pending): Cancel, Escape, the
close button or a click outside drop the request and change nothing; the action button does it once, then goes where
the action went before. In an empty session an example opens at once. Ordinary edits (one skill added or removed, a
resume's skills added, a skill saved or taken out of the plan) never ask.
"""
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src import app_helpers as ah  # noqa: E402
from src import recommend as rec  # noqa: E402
from src import skill_names as sn  # noqa: E402

import ui  # noqa: E402

PICKER_KEY = "picker"        # the "Your skills" box: type to add a skill, x to remove one
STUDIO_KEY = "studio"        # the skill studio sends {"skills": [...], "seq": n}
SEQ_KEY = "_studio_seq"      # the newest studio change already applied
SKILLS_KEY = "skills"
PLAN_KEY = "plan"            # {career: [skill labels]} saved to learn
FLASH_KEY = "_flash"         # a short confirmation shown once, after the action
GAP_LAST_KEY = "_gap_last"   # the career last viewed on My skill gaps (kept when moving between screens)
IMPORTED_KEY = "_resume_imported"   # skills added from a resume in this session
DECLINED_KEY = "_resume_declined"   # of those found in a resume: unticked by the student, or removed after importing
FILES_KEY = "_resume_files"         # SHA-256 fingerprints of the resume files imported (recognises a file uploaded again)
MODE_KEY = "_skills_mode"           # My skills: "Select skills" or "Upload resume", kept when moving between screens
TOOLS_KEY = "_skill_tools"          # {skill label: [tools the student's resume named for it]}, e.g. Excel (display only)
DONE_KEY = "_plan_done"             # {"career::label"}: saved skills whose practice task the student marked done
RESULTS_KEY = "_results"            # this session's engine answers, by skill set (see result_for)
CONFIRM_KEY = "_confirm"            # an action that would throw work away, waiting for the student's answer
GO_KEY = "_go"                      # a screen to open after an action (a button's callback cannot switch screens)
PAGE_KEY = "_page"                  # the screen of the last run: where a button pressed now was pressed
LINK_KEY = "_example_link"          # the ?example=... link already handled in this session (applied, asked or cancelled)
EXAMPLE_ON_HOME = "Data science student"   # "Try an example" on the homepage


@st.cache_resource(show_spinner="Loading the models (first time only)...")
def load_assets():
    """The trained models and tables (Phases 5-8), loaded once for all students and pages."""
    return rec.load_app_assets()


@st.cache_resource(show_spinner=False)
def load_skill_table():
    return ah.skill_table(load_assets()["features"])


@st.cache_resource(show_spinner=False)
def load_catalogue():
    """The skills the studio offers (the same 436 as the search box), with what it needs to search and sort them."""
    return ah.studio_catalogue(load_skill_table(), load_assets())


@st.cache_resource(show_spinner=False)
def offered():
    return frozenset(load_skill_table().label)


@st.cache_resource(show_spinner=False)
def figures():
    """The tested results saved with the models (read, never typed again)."""
    return ah.research_figures(ROOT / "models")


# The engine's answers are kept in the student's own session only (15 Dec 2026). They used to be in st.cache_data,
# which keeps them in the server's memory for every session, keyed by a student's skills, after the page is closed;
# About says the skills are forgotten when the page is closed, and the brief asks for nothing to be cached across
# sessions. A few recent skill sets are kept, so moving between screens does not run the models again.
SESSION_RESULTS = 6


def _remember(key, work, spinner=None):
    memo = st.session_state.setdefault(RESULTS_KEY, {})
    if key not in memo:
        if spinner:
            with st.spinner(spinner):
                memo[key] = work()
        else:
            memo[key] = work()
        while len(memo) > SESSION_RESULTS:
            memo.pop(next(iter(memo)))
    return memo[key]


def result_for(skill_tuple):
    """The engine's answer for one set of skills (careers, skill gaps, jobs beyond IT) and the career cards."""
    def work():
        a = load_assets()
        result = rec.recommend(list(skill_tuple), a)
        return {"result": result, "cards": ah.career_cards(result, list(skill_tuple), a)}
    return _remember(("result", skill_tuple), work, "Finding your careers...")


def current_result():
    # A new skill list shows "Finding your careers..." here. The fixed slot keeps the elements after it in
    # place, so the screen is updated in place (open panels and the scroll position stay).
    with st.container():
        return result_for(tuple(sorted(skills())))


def gaps_for(skill_tuple, role, group):
    """Both gap lists for any IT career (the engine's skill_gap, same lengths as for the top 3: 10 and 5)."""
    def work():
        a = load_assets()
        cols, _ = rec.skill_columns(list(skill_tuple), a["features"])
        full = rec.expand_skills(cols, a["implies"])
        return {kind: rec.skill_gap(role, group, full, a, n=10 if i == 0 else 5, kinds=types)
                for i, (kind, types) in enumerate(rec.GAP_KINDS.items())}
    return _remember(("gaps", skill_tuple, role, group), work)


def career_gaps(opt):
    """The two gap lists for a career option: from the cached result for the top 3, computed for any other career."""
    res = current_result()["result"]
    if opt["rank"] is not None and opt["career"] in res["gaps"]:
        return res["gaps"][opt["career"]]
    return gaps_for(tuple(sorted(skills())), opt["role"], opt["group"])


# ---------------------------------------------------------------- the student's skills
def skills():
    return st.session_state.setdefault(SKILLS_KEY, [])


def plan():
    return st.session_state.setdefault(PLAN_KEY, {})


def _store(new):
    """A change to the student's own list (studio, search box, 'I have this skill', resume import): the plan keeps what
    is still missing, and an imported skill the student removes is remembered as turned down."""
    old = st.session_state.get(SKILLS_KEY, [])
    st.session_state[SKILLS_KEY] = [s for s in dict.fromkeys(new) if s in offered()]
    st.session_state[PLAN_KEY] = ah.plan_pruned(plan(), ah.owned_labels(st.session_state[SKILLS_KEY], load_assets()))
    _prune_done()
    gone = set(old) - set(st.session_state[SKILLS_KEY])
    if gone and st.session_state.get(TOOLS_KEY):
        st.session_state[TOOLS_KEY] = {k: v for k, v in st.session_state[TOOLS_KEY].items() if k not in gone}
    if gone & st.session_state.get(IMPORTED_KEY, set()):
        st.session_state[DECLINED_KEY] = import_declined() | (gone & st.session_state[IMPORTED_KEY])


def set_skills(new):
    """Replace the whole list (example student, clear all, link with ?example=...): a new student, so the plan restarts,
    and so does the memory of imported resumes."""
    st.session_state[SKILLS_KEY] = list(dict.fromkeys(new))
    st.session_state[PLAN_KEY] = {}
    st.session_state.pop(GAP_LAST_KEY, None)
    for key in (IMPORTED_KEY, DECLINED_KEY, FILES_KEY, TOOLS_KEY, DONE_KEY):
        st.session_state.pop(key, None)


def import_declined():
    return set(st.session_state.get(DECLINED_KEY, set()))


def add_imported(labels, declined=(), digest=None, tools=None):
    """Add the skills the student confirmed in a resume review to their own list, after the skills they already have.

    tools: {label: [tool names]} the resume named for skills now in the profile (e.g. Excel for spreadsheets), shown
    in brackets in the student's own skill lists only."""
    _store(skills() + list(labels))
    if tools:
        have = set(skills())
        kept = dict(st.session_state.get(TOOLS_KEY, {}))
        for lab, names in tools.items():
            if lab in have and names:
                kept[lab] = list(dict.fromkeys(list(kept.get(lab, [])) + list(names)))
        st.session_state[TOOLS_KEY] = kept
    st.session_state[IMPORTED_KEY] = set(st.session_state.get(IMPORTED_KEY, set())) | set(labels)
    st.session_state[DECLINED_KEY] = (import_declined() | set(declined)) - set(labels)
    if digest:
        st.session_state[FILES_KEY] = set(st.session_state.get(FILES_KEY, set())) | {digest}


def tools(label):
    """The tools the student's resume named for one of their skills ([] if none)."""
    return list(st.session_state.get(TOOLS_KEY, {}).get(label, []))


def my_name(label):
    """A skill of the student's, as their own skill lists show it: the recognisable name, plus the tools their resume
    named ('Spreadsheets (Excel)'). Elsewhere (what job ads ask for, skills to learn) the plain name, sn.name()."""
    return sn.name(label, tools(label))


def flash(text, icon=":material/check_circle:"):
    st.session_state[FLASH_KEY] = (text, icon)


def show_flash():
    f = st.session_state.pop(FLASH_KEY, None)
    if f:
        st.toast(f[0], icon=f[1])


def clear_all():
    set_skills([])
    flash("All skills cleared.", ":material/delete:")


def picker_changed():
    _store(st.session_state[PICKER_KEY])


def sync_picker():
    """Give the "Your skills" box its value from the list, before it is drawn (its key is never deleted)."""
    want = [s for s in skills() if s in offered()]
    if st.session_state.get(PICKER_KEY) != want:
        st.session_state[PICKER_KEY] = want


def consume_studio():
    """Apply the studio's newest change. Called at the start of every run, before anything is drawn, so the profile,
    the search box and the results all see the new list in the same run."""
    v = st.session_state.get(STUDIO_KEY)
    if isinstance(v, dict) and int(v.get("seq") or 0) > st.session_state.get(SEQ_KEY, 0):
        st.session_state[SEQ_KEY] = int(v["seq"])
        _store(list(v.get("skills") or []))


def studio_seq():
    return st.session_state.get(SEQ_KEY, 0)


def apply_example_link():
    """Open the app with a ready example, e.g. http://localhost:8501/?example=data (for demos and screenshots).

    A link is handled once per session: in an empty session the example opens at once; over the student's own work
    the dialog asks first, and a link the student cancelled stays cancelled on every later run."""
    key = st.query_params.get("example")
    if key in ah.EXAMPLE_KEYS and st.session_state.get(LINK_KEY) != key:
        st.session_state[LINK_KEY] = key
        name = ah.EXAMPLE_KEYS[key]
        if would_lose():
            _ask("example", name=name, then=None)
        else:
            set_skills(ah.EXAMPLES[name])


# ---------------------------------------------------------------- asking before work is thrown away
CONFIRM_TITLES = {"example": "Replace your current profile?", "clear_all": "Clear all skills?",
                  "clear_plan": "Clear your learning plan?"}
CONFIRM_ACTIONS = {"example": "Use example", "clear_all": "Clear all skills", "clear_plan": "Clear my plan"}


def at_stake():
    """What replacing or clearing the profile resets (set_skills): (the student's skills, the skills saved in the
    learning plan as (career, label), the number of practice tasks marked done, the resume skills the student left
    out, the number of resume files remembered). All the skills count, also those an example happens to share: the
    student's own profile is replaced, and the resume choices made with it are forgotten (17 Dec 2026 review)."""
    saved = [(c, lab) for c, labels in plan().items() for lab in labels]
    return (list(skills()), saved, len(st.session_state.get(DONE_KEY, set())), sorted(import_declined()),
            len(st.session_state.get(FILES_KEY, set()) or ()))


def would_lose():
    """True unless the session is empty: no skills, plan, practice progress or resume choices to reset."""
    return any(at_stake())


def _ask(kind, **info):
    """Keep an action as a request until the student answers the dialog (confirm_pending). Only one at a time."""
    st.session_state[CONFIRM_KEY] = dict(info, kind=kind, page=st.session_state.get(PAGE_KEY))


def _use_example(name, then):
    set_skills(ah.EXAMPLES[name])
    if then:                                       # the homepage's "Try an example" opens My careers, as before
        flash(f"Showing the example **{name.lower()}**.", ":material/person:")
        st.session_state[GO_KEY] = then
    else:
        flash(f"Loaded the example **{name.lower()}**.", ":material/person:")


def example_pressed(name, then=None):
    """"Try an example" (homepage, then= the screen to open) or "Use these skills" (My skills): at once when nothing
    would be lost, else ask first. Opening the example list on My skills changes nothing."""
    if would_lose():
        _ask("example", name=name, then=then)
    else:
        _use_example(name, then)


def clear_all_pressed():
    _ask("clear_all")


def clear_plan_pressed():
    _ask("clear_plan")


def on_screen(title):
    """Called once per run with the screen being drawn, before any request is answered: a request made on another
    screen (for example before the browser's back button) is stale and dropped; then this screen is remembered, for
    the buttons pressed on it."""
    req = st.session_state.get(CONFIRM_KEY)
    if req and req.get("page") not in (None, title):
        st.session_state.pop(CONFIRM_KEY, None)
    st.session_state[PAGE_KEY] = title


def go_on():
    """Open the screen an action asked for (after Try an example on the homepage)."""
    target = st.session_state.pop(GO_KEY, None)
    if target:
        st.switch_page(target)


def _dismissed():
    """Escape, the dialog's close button or a click outside it: the request goes, nothing else changes."""
    st.session_state.pop(CONFIRM_KEY, None)


def _names(labels, mine=True, most=12):
    shown = [my_name(x) if mine else sn.name(x) for x in labels[:most]]
    return ", ".join(shown) + (f" and {len(labels) - most} more" if len(labels) > most else "")


def _count(n, one, many=None):
    return f"{n} {one if n == 1 else (many or one + 's')}"


def _confirm_body(kind):
    """The dialog's text and its two buttons (drawn again on every run while the request waits)."""
    req = st.session_state.get(CONFIRM_KEY)
    if not req or req["kind"] != kind:
        return
    name = req.get("name")
    lost, saved, done, declined, files = at_stake()
    plan_line = (f"**Your learning plan:** {_count(len(saved), 'saved skill')} "
                 f"({_names([lab for _, lab in saved], mine=False)})" if saved else None)
    done_line = f"**Your progress:** {_count(done, 'practice task')} marked done" if done else None
    resume_parts = ([f"{_names(declined, mine=False)} left out"] if declined else []) + \
                   ([f"{_count(files, 'imported file')} remembered"] if files else [])
    resume_line = "**Your resume choices:** " + "; ".join(resume_parts) if resume_parts else None
    skills_line = f"**Your {_count(len(lost), 'skill')}:** {_names(lost)}" if lost else None
    if kind == "example":
        st.markdown(f"The example **{name.lower()}** will replace your profile. This removes:")
        lines = [skills_line, plan_line, done_line, resume_line]
    elif kind == "clear_all":
        st.markdown("This removes all your skills. It also resets your learning plan and any completed practice tasks.")
        lines = [skills_line, plan_line or "**Your learning plan:** empty", done_line, resume_line]
    else:
        st.markdown(f"Your {_count(len(skills()), 'skill')} stay as they are. Only your saved plan and its progress "
                    "will be removed:")
        lines = [plan_line, done_line]
    st.markdown("\n".join(f"- {x}" for x in lines if x))
    if saved and len(skills()) >= ah.MIN_SKILLS:
        st.caption("To keep a copy of your plan, cancel and download your career report first.")
    with st.container(key="cv-confirm-actions", horizontal=True, horizontal_alignment="right"):
        cancel = st.button("Cancel", key="confirm_cancel", type="secondary")
        ok = st.button(CONFIRM_ACTIONS[kind], key="confirm_ok", type="primary")
    if cancel:
        st.session_state.pop(CONFIRM_KEY, None)
        st.rerun()
    if ok:
        _apply(req)
        st.rerun()


def _apply(req):
    """Do the confirmed action once: the request is taken out first, so a second press finds nothing to do."""
    if st.session_state.pop(CONFIRM_KEY, None) is not req:
        return
    if req["kind"] == "example":
        _use_example(req["name"], req.get("then"))
    elif req["kind"] == "clear_all":
        clear_all()
    elif req["kind"] == "clear_plan":
        clear_plan()


def confirm_pending():
    """Open the dialog for a waiting request (one at a time). In the browser the dialog's buttons rerun only the
    dialog; the request stays in the session until it is answered, so the dialog is drawn again on every full run
    meanwhile (and AppTest, which reruns the whole app, can press its buttons)."""
    req = st.session_state.get(CONFIRM_KEY)
    if req and req.get("kind") in CONFIRM_TITLES:
        st.dialog(CONFIRM_TITLES[req["kind"]], width="small", on_dismiss=_dismissed)(_confirm_body)(req["kind"])
    elif req:
        st.session_state.pop(CONFIRM_KEY, None)


# ---------------------------------------------------------------- the learning plan
def toggle_plan(career, label):
    """Save a skill to learn for a career, or take it out of the plan again (an intention, not a skill the student has)."""
    p = {k: list(v) for k, v in plan().items()}
    items = p.setdefault(career, [])
    name = sn.name(label)
    if label in items:
        items.remove(label)
        flash(f"Removed **{name}** from your learning plan.", ":material/bookmark_remove:")
    else:
        items.append(label)
        flash(f"Saved **{name}** to your learning plan.", ":material/bookmark_added:")
    st.session_state[PLAN_KEY] = {k: v for k, v in p.items() if v}
    _prune_done()


def clear_plan():
    st.session_state[PLAN_KEY] = {}
    st.session_state.pop(DONE_KEY, None)
    flash("Your learning plan is empty again.", ":material/delete:")


# A saved skill's practice task can be marked done (15 Dec 2026). This is progress for the student only: it never adds
# the skill to their skills, so it changes no career, gap list or ranking ("I have this skill" does that).
def done_id(career, label):
    return f"{career}::{label}"


def activity_done(career, label):
    return done_id(career, label) in st.session_state.get(DONE_KEY, set())


def mark_done(career, label, widget_key):
    """The "Practice task done" box of a saved skill changed."""
    done = set(st.session_state.get(DONE_KEY, set()))
    if st.session_state.get(widget_key):
        done.add(done_id(career, label))
    else:
        done.discard(done_id(career, label))
    st.session_state[DONE_KEY] = done


def _prune_done():
    """Forget the done marks of skills no longer in the plan."""
    if st.session_state.get(DONE_KEY):
        keep = {done_id(c, lab) for c, labels in plan().items() for lab in labels}
        st.session_state[DONE_KEY] = st.session_state[DONE_KEY] & keep


def have_skill(label):
    """The student already has this skill: it joins their skills, so the careers and skill gaps are worked out again."""
    _store(skills() + [label])
    flash(f"Added **{sn.name(label)}** to your skills. Your results are updated.")


def plan_size():
    return sum(len(v) for v in plan().values())


# ---------------------------------------------------------------- layout
# Nothing is drawn in Streamlit's sidebar (since 14 Dec 2026). The profile used to sit there on every screen but Home;
# Streamlit 1.50 keeps a sidebar open once it has been shown with the top menu, so after visiting another screen the
# homepage got an empty sidebar that pushed it to the right. On a phone Streamlit still puts the menu in a side panel.
def profile_menu():
    """The student's skills and learning plan, in a small menu on the right of a result screen's header: what the
    results are worked out from, a way back to edit them, and Clear all skills (also on My skills)."""
    s, n = skills(), plan_size()
    with st.popover("Your profile", icon=":material/person:"):
        st.markdown(f"**Your skills ({len(s)})**")
        if s:
            st.caption(" · ".join(my_name(x) for x in s))
        else:
            st.caption("None yet: start on *My skills*.")
        with st.container(key="cv-profile-actions", horizontal=True, vertical_alignment="center"):
            st.page_link("screens/my_skills.py", label="Edit my skills", icon=":material/checklist:")
            if s:
                st.button("Clear all skills", on_click=clear_all_pressed, key="clear_all", icon=":material/delete:",
                          type="tertiary", help="Asks first: this also resets your learning plan.")
        st.divider()
        st.markdown(f"**Learning plan ({n})**")
        if n:
            st.caption(" · ".join(sn.name(x) for labels in plan().values() for x in labels))
        else:
            st.caption("Empty. Save skills to learn on *My skill gaps*.")


def footer():
    """Where the data come from, and that this is a prototype: the foot of every screen but Home."""
    a = load_assets()
    with st.container(key="cv-footer"):
        st.caption(f"Data: {a['ads']:,} IT job ads from Luxembourg (ADEM), {a['period'][0][:4]} to "
                   f"{ah.month_text(a['period'][1])}. A student prototype, not professional career advice.")


def locked(what):
    """The message and button on a results screen when the student has fewer than 6 skills."""
    n = len(skills())
    need = ah.MIN_SKILLS - n
    st.info(f"Add at least {ah.MIN_SKILLS} skills to see {what} ({'no skills yet' if not n else f'{need} more needed'}).",
            icon=":material/lock:")
    if st.button("Go to My skills", type="primary", icon=":material/arrow_back:", key="to_skills"):
        st.switch_page("screens/my_skills.py")
    footer()               # the screen stops here, before Home.py draws the footer
    st.stop()
