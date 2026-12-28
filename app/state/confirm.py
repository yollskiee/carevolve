"""Ask before an action that would throw the student's work away, and the example students."""
import streamlit as st

from carevolve import services as ah
from carevolve.domain import skill_names as sn
from state.feedback import flash
from state.keys import CONFIRM_KEY, DONE_KEY, FILES_KEY, GO_KEY, LINK_KEY, PAGE_KEY
from state.plan import clear_plan
from state.profile import clear_all, import_declined, my_name, set_skills
from state.session import plan, skills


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
