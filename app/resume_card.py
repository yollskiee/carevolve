"""The "Upload resume" pane on My skills (Phase 10 addition, RO3; simplified on 12 Dec 2026).

Optional, next to the manual picker (the "Select skills | Upload resume" switch on My skills): the student uploads a
resume (a text-based PDF or a Word .docx file) or pastes its text, reviews the skills carevolve/domain/resume/ finds, shown as
chips they can untick or tick, and adds the ones they confirm. They join the student's skills, the one list that the
skill studio, the "Your skills" box and every results screen use (common.py), so the careers and skill gaps are worked
out exactly as for skills chosen by hand. Nothing is added before the student presses "Add N new skills"; reruns,
moving between screens and uploading the same file again never add anything by themselves.

Privacy, as the About page says: the file is read in this computer's memory only. As soon as it arrives, its bytes are
taken out of the upload box and out of Streamlit's store of uploaded files, read once, and dropped. The text is never
written to disk, put in a shared cache, logged or sent anywhere. Until the student adds the skills or cancels, the
review keeps only the skills found, where they were found and a short quote for each (shown when the student points
at a chip); then those go too. Only the confirmed skills stay, in the student's profile, for this session, with the
names of the tools the resume named for them (for example Excel for spreadsheets), shown in the student's own lists.

15 Dec 2026 (master prompt improvements 4 and 5): a chip names the tool the resume named ("Spreadsheets (Excel)"),
never one it did not, and a note explains when several tools count as one skill; the job data's name is in the
chip's tooltip. After the skills are added the pane shows one short success message and folds the upload box away
behind "Change resume"; "See my careers" appears once per screen size (theme.css: in the pane on a phone, where the
profile panel is far below; in the profile panel beside it on a wider screen).
"""
import hashlib
import re

import streamlit as st

import common
import ui
from carevolve import services as ah
from carevolve.domain import resume
from carevolve.domain import skill_names as sn

NONCE = "_resume_nonce"       # part of the upload and paste boxes' keys: a new number gives empty boxes
INBOX = "_resume_inbox"       # a file just received by the upload box, read in the same run
REVIEW = "_resume_review"     # the suggestions waiting for the student's review
NOTICE = "_resume_notice"     # the outcome shown in the pane: skills added, or why a file could not be read
COUNT = "_resume_count"       # numbers each review, so its tick boxes get their own keys
CHANGE = "_resume_change"     # "Change resume" pressed after an import: show the upload box again

ERRORS = {
    "empty": "This file is empty. Choose your resume file again, or paste your skills below.",
    "too_large": f"This file is larger than {resume.MAX_BYTES // (1024 * 1024)} MB, too large for a resume. Save a "
                 "text-only copy (PDF or .docx), or paste your skills below.",
    "unsupported": "Carevolve reads PDF and Word (.docx) files. Save your resume in one of these formats, or paste your "
                   "skills below.",
    "doc": "This looks like an older Word file (.doc) or one with a password. Save it as .docx without a password, or "
           "paste your skills below.",
    "protected": "This PDF has a password, so it cannot be read. Upload a copy without one, or paste your skills below.",
    "no_text": "This PDF has no text to read: it may be a scanned picture. Upload a text-based PDF or a Word (.docx) "
               "file, paste your skills below, or select them by hand.",
    "unreadable": "This file could not be read: it may be damaged. Save it again as PDF or .docx, or paste your skills "
                  "below.",
    "no_pdf_reader": "Reading PDF files needs the pypdf package (pip install -r requirements.txt). Upload a Word (.docx) "
                     "file instead, or paste your skills below.",
    "no_text_pasted": "Paste your skills or the text of your resume first.",
}
# Why a skill found in the resume is left unticked (the review groups the chips under these words)
REASON_WORDS = {
    "removed": "You left these out before",
    "learn": "You want to learn these",
    "not_used": "You have not used these",
    "interest": "Listed as interests",
    "degree": "Only in a degree title",
    "company": "Part of a company name",
    "unclear": "Could mean something else",
}


@st.cache_resource(show_spinner=False)
def matcher():
    """Built once from the app's 436 skills. Holds no resume data, so it can be shared by everyone using the app."""
    return resume.SkillMatcher(common.load_skill_table())


def _nonce():
    return st.session_state.setdefault(NONCE, 0)


def _new_boxes():
    st.session_state[NONCE] = _nonce() + 1


# ---------------------------------------------------------------- receiving a resume
def _forget_upload(f):
    """Delete the uploaded file from Streamlit's memory store now, not when the session ends (Streamlit 1.50 API)."""
    try:
        from streamlit.runtime import get_instance
        from streamlit.runtime.scriptrunner import get_script_run_ctx
        get_instance().uploaded_file_mgr.remove_file(get_script_run_ctx().session_id, f.file_id)
    except Exception:          # no running server (tests), or another Streamlit version: freed when the session ends
        pass


def _received(key):
    """The upload box has a file: take its bytes for this run only, and give the page a new, empty upload box."""
    f = st.session_state.get(key)
    if f is None:
        return
    st.session_state[INBOX] = {"name": f.name, "data": f.getvalue()}
    _forget_upload(f)
    _new_boxes()


def _pasted(key):
    """The student pasted text and pressed Find skills: read it at once, then empty the box."""
    text = st.session_state.get(key) or ""
    _new_boxes()
    if not text.strip():
        st.session_state[NOTICE] = {"kind": "error", "error": "no_text_pasted"}
        return
    _start_review(resume.text_lines(text), source=None, digest=None)


def _take_inbox():
    """Read the file received in this run (the spinner shows here, in the pane) and drop its bytes."""
    item = st.session_state.pop(INBOX, None)
    if not item:
        return
    name, data = item["name"], item["data"]
    digest = hashlib.sha256(data).hexdigest()          # recognises the same file again; it is not the file's content
    pending = st.session_state.get(REVIEW)
    if pending and pending.get("digest") == digest:
        st.toast("This resume is already open for review below.", icon=":material/info:")
        return
    with st.spinner("Reading your resume..."):
        try:
            doc = resume.read_resume(name, data)
        except resume.ResumeError as e:
            st.session_state[NOTICE] = {"kind": "error", "error": e.kind, "name": name}
            return
        finally:
            del item, data
        _start_review(doc, source=name, digest=digest)


def _start_review(doc, source, digest):
    found = matcher().find_skills(doc)
    n = st.session_state.get(COUNT, 0) + 1
    st.session_state[COUNT] = n
    st.session_state[REVIEW] = {"id": f"rv{n}", "source": source, "digest": digest,
                                "again": bool(digest and digest in st.session_state.get(common.FILES_KEY, ())),
                                "skills": found["skills"], "other_languages": found["other_languages"],
                                "truncated": doc.get("truncated", False)}
    st.session_state.pop(NOTICE, None)


# ---------------------------------------------------------------- the review
def _split(rv):
    """The review's suggestions as the student sees them now: new ones ticked, new ones left unticked, already chosen."""
    have, declined = set(common.skills()), common.import_declined()
    ticked, unticked, present = [], [], []
    for s in rv["skills"]:
        if s["label"] in have:
            present.append(s)
        elif s["label"] in declined:
            unticked.append(dict(s, status="check", reason="removed"))
        elif s["status"] == "clear":
            ticked.append(s)
        else:
            unticked.append(s)
    return ticked, unticked, present


def _box(rv, label):
    return f"{rv['id']}::{label}"


def _ticked(rv, label, default):
    """Whether a suggestion is ticked: the tick box, or the student's last choice kept in the review (Streamlit forgets
    a tick box's state when the student moves to another screen), or the default."""
    return bool(st.session_state.get(_box(rv, label), rv.get("choices", {}).get(label, default)))


def _remember(rid, label, key):
    rv = st.session_state.get(REVIEW)
    if rv and rv["id"] == rid:
        rv.setdefault("choices", {})[label] = bool(st.session_state.get(key))


def _remember_extra(rid, key):
    rv = st.session_state.get(REVIEW)
    if rv and rv["id"] == rid:
        rv["extra"] = list(st.session_state.get(key) or [])


def _chosen(rv):
    """The new skills the student is about to add: ticked suggestions, then the skills added by hand."""
    have = set(common.skills())
    ticked, unticked, _ = _split(rv)
    picked = [s["label"] for s in ticked + unticked if _ticked(rv, s["label"], s in ticked)]
    extra = [lab for lab in st.session_state.get(f"{rv['id']}::extra", rv.get("extra", []))
             if lab not in have and lab not in picked]
    return [lab for lab in picked if lab not in have] + extra


def _tools(s):
    """The tools the resume named for a suggestion (['Excel']), from the words it was found under."""
    return sn.tools_found(s["label"], s.get("names") or [s.get("found", "")])


def _confirm(rid):
    rv = st.session_state.get(REVIEW)
    if not rv or rv["id"] != rid:
        return
    ticked, _, present = _split(rv)
    new = _chosen(rv)
    left_out = [s["label"] for s in ticked if s["label"] not in new]    # a clear match the student unticked
    named = {s["label"]: _tools(s) for s in rv["skills"] if s["label"] in new or s in present}
    common.add_imported(new, declined=left_out, digest=rv["digest"], tools={k: v for k, v in named.items() if v})
    st.session_state.pop(REVIEW, None)
    st.session_state.pop(CHANGE, None)
    # one short message, in the pane (no toast as well)
    st.session_state[NOTICE] = {"kind": "done", "added": len(new), "after": tuple(common.skills())}


def _cancel():
    st.session_state.pop(REVIEW, None)
    st.session_state.pop(NOTICE, None)
    common.flash("Import cancelled. Your skills have not changed.", ":material/close:")


def _md(text):
    """Text from the resume, safe to show in a tooltip (Streamlit reads tooltips as Markdown)."""
    return re.sub(r"([\\`*_{}\[\]<>#|~$:])", r"\\\1", str(text))


def _tip(s):
    """Where a skill was found, with the words in the resume (shown when the student points at its chip), and the
    skill's name in the job data when the app shows another one."""
    where = ", ".join(s["where"]) or "your resume"
    quote, found = _md(s["quote"]), _md(s["found"])
    if found and found in quote:
        quote = quote.replace(found, f"**{found}**", 1)
    text = f"Found in {where}: “{quote}”" if quote else f"Found in {where}."
    if sn.renamed(s["label"]):
        text += f"  \nIn the job data: {_md(sn.formal(s['label']))}."
    return text


def _chips(rv, n, title, note, items, ticked):
    """One group of suggestions as chips the student can tick or untick."""
    st.html(f'<p class="cv-import-group"><b>{ui.esc(title)}</b> <span>{len(items)}</span>'
            + (f'<em>{ui.esc(note)}</em>' if note else "") + "</p>")
    with st.container(key=f"cv-chipset-{rv['id']}-{n}", horizontal=True):
        for s in items:
            key = _box(rv, s["label"])
            if key not in st.session_state:          # first drawing, or back from another screen: the student's choice
                st.session_state[key] = _ticked(rv, s["label"], ticked)
            st.checkbox(sn.name(s["label"], _tools(s)), key=key, on_change=_remember, args=(rv["id"], s["label"], key),
                        help=_tip(s), width="content")
    notes = [n for n in (sn.grouping_note(s["label"], _tools(s)) for s in items) if n]
    if notes:
        st.caption(" ".join(notes))


def _review(rv):
    ticked, unticked, present = _split(rv)
    found_n = len(rv["skills"])
    where = f"<b>{ui.esc(rv['source'])}</b>" if rv["source"] else "the text you pasted"
    st.html(_head("Review the skills we found",
                  f"We found {found_n} {'skill' if found_n == 1 else 'skills'} in {where}. Untick any that are wrong."
                  if found_n else f"We found no skills in {where}."))
    if rv["again"]:
        st.info("You imported this resume before: skills already in your profile, or left out before, are not ticked.",
                icon=":material/history:")
    if rv["truncated"]:
        st.caption(f"Only the first {resume.MAX_PAGES} pages were read.")
    if not rv["skills"]:
        st.info(f"We did not find any of the {len(common.offered())} skills Carevolve knows. Try a text-based PDF or a "
                "Word (.docx) file, paste your skills, or select them by hand.", icon=":material/search_off:")
    if ticked:
        _chips(rv, 0, "Clear matches", "ticked", ticked, True)
    for n, (reason, title) in enumerate(REASON_WORDS.items(), start=1):
        group = [s for s in unticked if s.get("reason") == reason]
        if group:
            _chips(rv, n, title, "not ticked", group, False)
    if present:
        st.html('<p class="cv-import-group"><b>Already in your profile</b> '
                f'<span>{len(present)}</span></p><div class="cv-import-have">'
                + "".join(ui.chip("✓ " + sn.name(s["label"], common.tools(s["label"]) or _tools(s))) for s in present)
                + "</div>")
    if rv["skills"] and not ticked and not unticked:
        st.caption("Nothing new to add: every skill we found is already in your profile.")
    if rv["other_languages"]:
        st.caption(f"Also in your resume, but not in the data: {ah.join_words(rv['other_languages'])} (the job ads "
                   "come from Luxembourg).")

    found = {s["label"] for s in rv["skills"]}
    have = set(common.skills())
    options = [lab for lab in ah.picker_options(common.load_skill_table()) if lab not in have and lab not in found]
    extra_key = f"{rv['id']}::extra"
    keep = [lab for lab in st.session_state.get(extra_key, rv.get("extra", [])) if lab in options]
    if st.session_state.get(extra_key) != keep:        # also drops a skill the student has added meanwhile
        st.session_state[extra_key] = keep
    st.multiselect("Add a skill we missed", options, key=extra_key, format_func=ah.search_name, select_all=False,
                   on_change=_remember_extra, args=(rv["id"], extra_key),
                   placeholder="Type a skill, for example Python or teamwork")
    n = len(_chosen(rv))
    with st.container(key="cv-import-actions", horizontal=True):
        st.button(f"Add {n} new {'skill' if n == 1 else 'skills'}" if n else "No skills selected", type="primary",
                  icon=":material/add_task:", key="resume_add", disabled=not n, on_click=_confirm, args=(rv["id"],))
        st.button("Cancel", key="resume_cancel", type="tertiary", on_click=_cancel,
                  help="Close the review without adding anything. Your skills stay as they are.")
    st.caption("A skill is suggested only because your resume mentions it: Carevolve does not judge how well you know it.")


# ---------------------------------------------------------------- the pane
def _head(title, text):
    return (f'<div class="cv-import-head"><span class="cv-import-ico"></span><div>'
            f'<h3>{ui.esc(title)}</h3><p>{text}</p></div></div>')


def _done():
    """The last import's outcome while the student's skills are still as it left them (else it is forgotten)."""
    nt = st.session_state.get(NOTICE)
    if not nt or nt["kind"] != "done":
        return None
    if tuple(common.skills()) != nt["after"]:
        st.session_state.pop(NOTICE, None)
        return None
    return nt


def _notice():
    """What happened last: why a file could not be read, or the one short message after skills were added."""
    nt = st.session_state.get(NOTICE)
    if nt and nt["kind"] == "error":
        st.warning(f"{ERRORS[nt['error']]} Your skills have not changed.", icon=":material/error:")
        return
    nt = _done()
    if not nt:
        return
    total, added = len(common.skills()), nt["added"]
    what = f"Added {added} {'skill' if added == 1 else 'skills'} from your resume."
    if total >= ah.MIN_SKILLS:
        st.success(f"{what} You now have **{total} skills**, enough to see your careers.", icon=":material/check_circle:")
        # shown on a phone only (theme.css); on a wider screen the profile panel's button is beside this message
        if st.button("See my careers", type="primary", icon=":material/arrow_forward:", key="resume_to_careers",
                     width="stretch"):
            st.switch_page("screens/my_careers.py")
    else:
        need = ah.MIN_SKILLS - total
        st.success(f"{what} You have **{total} {'skill' if total == 1 else 'skills'}**: choose **{need} more** to see "
                   "your careers.", icon=":material/check_circle:")


def _change():
    st.session_state[CHANGE] = True
    st.session_state.pop(NOTICE, None)


def pending():
    """Whether a review is waiting for the student (My skills then opens on "Upload resume")."""
    return bool(st.session_state.get(REVIEW))


def render():
    """The pane, in one keyed box, so that what changes inside it never moves anything else on the page."""
    with st.container(key="cv-import"):
        _take_inbox()
        rv = st.session_state.get(REVIEW)
        if rv:
            _review(rv)
            return
        st.html(_head("Upload your resume", "We find your skills, and you check them before anything is added."))
        _notice()
        if _done() and not st.session_state.get(CHANGE):
            # after a successful import the upload box folds away; "Change resume" brings it back (skills stay)
            st.button("Change resume", key="resume_change", icon=":material/swap_horiz:", type="secondary",
                      on_click=_change,
                      help="Upload or paste another resume. Your skills stay as they are until you add or remove some.")
            return
        key = f"resume_file_{_nonce()}"
        st.file_uploader("Your resume (PDF or Word .docx)", type=["pdf", "docx", "doc"], key=key, on_change=_received,
                         args=(key,), label_visibility="collapsed",
                         help="A text-based PDF or a Word (.docx) file. You review the skills before any are added.")
        st.caption(":material/lock: Read on this computer only: not saved or sent anywhere.")
        failed = (st.session_state.get(NOTICE) or {}).get("kind") == "error"     # the message points to this box
        with st.expander("Paste text instead", icon=":material/content_paste:", expanded=failed):
            text_key = f"resume_text_{_nonce()}"
            st.text_area("Your skills or resume text", key=text_key, height=110,
                         placeholder="For example: Python, SQL, data analysis, teamwork")
            st.button("Find skills", key="resume_find", icon=":material/search:", on_click=_pasted, args=(text_key,))
