"""Tests of the resume import on My skills (Phase 10 addition, RO3). Run with the other tests:

    .venv/bin/python -m unittest discover -s tests

Every resume here is fictional (tests/resume_fixtures.py): no real student's data is used, as the ERC4 exemption
requires. Four parts:
1. ReadFiles: reading a text PDF and Word files (paragraphs, a table, a text box), and the files that cannot be read
   (a scanned PDF, a PDF with a password, a damaged PDF, an old .doc, other formats, empty and too large files).
2. Matching: the cases of the brief ("Built a dashboard using SQL and Power BI", "I excel at teamwork", "Interested in
   learning Python", degree titles, duplicates, spellings, ambiguous words ...). Only the app's 436 skills are found.
3. ImportCard and Privacy: the card with AppTest: nothing is added before the student confirms; confirming merges with
   the skills chosen by hand and updates the studio, the "Your skills" box, the profile's count and the careers button; the
   exact number still needed below 6 skills; cancel and unreadable files leave the profile as it was; the same file
   twice, a removed skill and moving between screens add nothing by themselves; nothing of the file is kept.
4. SameResultsEitherWay, the key acceptance test: the same final skills, chosen by hand or imported, give identical
   career rankings, skill gaps (for every career) and jobs beyond IT, element by element on the screens.

AppTest cannot use the upload box itself (it shows it as an unknown element): the tests put the file where the upload
box's callback puts it (resume_card.INBOX). The upload box itself was checked in a real browser. The card's flows use the
Word copy of the data student's resume, which gives the same suggestions as the PDF copy (test_word_file_reads_like_the_pdf);
tests that read PDFs need pypdf (requirements.txt) and are skipped, with the reason, where it is not installed.
"""
import importlib.util
import json
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_app import (ASSETS, ROOT, ah, assert_clean, career_cards_shown, pdf_text, rec, report_bytes,  # noqa: E402
                      start, studio_send)

import resume_fixtures as fx  # noqa: E402
from carevolve.domain import resume  # noqa: E402

TABLE = ah.skill_table(ASSETS["features"])
OFFERED = set(TABLE.label)
MATCHER = resume.SkillMatcher(TABLE)
PDF = fx.make_pdf(fx.DATA_STUDENT)
DOCX = fx.make_docx(fx.DATA_STUDENT)
TABLE_DOCX = fx.make_docx(fx.NETWORK_STUDENT)
HAVE_PDF_READER = importlib.util.find_spec("pypdf") is not None
needs_pdf = unittest.skipUnless(HAVE_PDF_READER, "pypdf is not installed here (pip install -r requirements.txt): "
                                                  "the app then asks for a Word file instead of a PDF")
INBOX, REVIEW, NOTICE = "_resume_inbox", "_resume_review", "_resume_notice"
CAREERS, GAPS, JOBS, ABOUT, SKILLS = ("screens/my_careers.py", "screens/my_skill_gaps.py", "screens/other_jobs.py",
                                      "screens/about.py", "screens/my_skills.py")


# ---------------------------------------------------------------- helpers
def found(text):
    """{skill label: reason} for pasted text; reason None is a clear match (ticked in the review)."""
    return {s["label"]: s["reason"] for s in MATCHER.find_skills(resume.text_lines(text))["skills"]}


def clear(text):
    return {lab for lab, why in found(text).items() if why is None}


def suggestions(doc):
    out = MATCHER.find_skills(doc)["skills"]
    return ({s["label"] for s in out if s["status"] == "clear"},
            {s["label"]: s["reason"] for s in out if s["status"] == "check"})


def kind_of(name, data):
    try:
        resume.read_resume(name, data)
    except resume.ResumeError as e:
        return e.kind
    return None


def upload(at, name, data):
    """What the upload box does when a student drops a file on it (AppTest cannot use the box itself)."""
    at.session_state[INBOX] = {"name": name, "data": data}
    return at.run()


def paste(at, text):
    key = next(t.key for t in at.text_area if t.key and t.key.startswith("resume_text_"))
    at.text_area(key=key).input(text)
    return at.button(key="resume_find").click().run()


def paste_box(at):
    """The "Paste text instead" box (AppTest lists expanders with an icon with the status boxes)."""
    return next(e for e in at.expander if e.label.startswith("Paste text instead"))


def review_id(at):
    return at.session_state[REVIEW]["id"]


def boxes(at):
    """The review's tick boxes: {skill label: ticked}."""
    rid = review_id(at) + "::"
    return {c.key[len(rid):]: c.value for c in at.checkbox if c.key and c.key.startswith(rid)}


def box(at, label):
    return at.checkbox(key=f"{review_id(at)}::{label}")


def missed(at):
    return at.multiselect(key=f"{review_id(at)}::extra")


def add_button(at):
    return at.button(key="resume_add")


def has_review(at):
    return REVIEW in at.session_state


def bodies(at):
    return [e.proto.body for e in at.get("html")]


def texts(at):
    """What the screen says in text: markdown, captions, boxes, the HTML parts and button labels."""
    return ([m.value for m in at.markdown] + [c.value for c in at.caption] + [i.value for i in at.info]
            + [s.value for s in at.success] + [w.value for w in at.warning] + bodies(at)
            + [b.label for b in at.button])


def studio_args(at):
    return json.loads(at.get("component_instance")[0].proto.json_args)


REPORT_FURNITURE = re.compile(r"Carevolve: a UiTM final-year project prototype\. Not professional career advice\.|"
                              r"Page \d+ of \d+|Career report \(continued\)")


def report_results(url):
    """The career report behind a download button (15 Dec 2026), as its words, without the student's own skills
    section and the page furniture. Like the "Your profile" menu, that section lists the student's own skills in the
    order they were added and with the tools their resume named (for example "Spreadsheets (Excel)"): not a result.
    Where the pages break can follow from its length, so page numbers and the "continued" header are left out too.
    Everything else in the report (careers, fits, projections, skills to learn, the plan, the notes) is compared."""
    data = report_bytes(url)
    if data is None:
        raise AssertionError(f"no career report behind {url}")
    text = " ".join(pdf_text(data))
    text = re.sub(r"Your skills \(\d+\).*?(?=Your top careers|Target career:)", "", text, count=1, flags=re.S)
    return REPORT_FURNITURE.sub(" ", text).split()


def screen(at):
    """Every part of the main area (containers, columns, tabs and the elements in them) as Streamlit sends it to the
    browser. What fills a loading-message slot is left out: it depends on whether the answer was already worked out
    (cached), not on the answer. So is the "Your profile" menu (in the sidebar until 14 Dec 2026, which was never
    compared): it lists the student's own skills in the order they were added, not a result. A "Download career
    report" button is compared by its settings and by the report's results (report_results); its file address is a
    fingerprint of the whole file. Call it right after the session's own run: the report is read from that run."""
    out = []

    def walk(node):
        for c in getattr(node, "children", {}).values():
            kind = getattr(c, "type", type(c).__name__)
            if kind == "empty" or (kind == "popover" and c.proto.popover.label == "Your profile"):
                continue
            proto = getattr(c, "proto", None)
            if kind == "download_button":
                settings = type(proto)()
                settings.CopyFrom(proto)
                settings.url = ""
                out.append((kind, settings.SerializeToString(), report_results(proto.url)))
            else:
                out.append((kind, proto.SerializeToString() if proto is not None else b""))
            walk(c)
    walk(at.main)
    return out


def order(at):
    """(kind, id) of every part of the main area, in the order drawn; a keyed part's id ends with its key."""
    out = []

    def walk(node):
        for c in getattr(node, "children", {}).values():
            out.append((getattr(c, "type", type(c).__name__), str(getattr(getattr(c, "proto", None), "id", "") or "")))
            walk(c)
    walk(at.main)
    return out


def state_text(at):
    """Everything the student's session holds, as text (to look for what must not be kept)."""
    return repr(dict(at.session_state.to_dict()))


def holds_bytes(value):
    """Whether a session value is, or contains, raw bytes (a file's content)."""
    if isinstance(value, (bytes, bytearray, memoryview)):
        return True
    if isinstance(value, dict):
        return any(holds_bytes(k) or holds_bytes(v) for k, v in value.items())
    if isinstance(value, (list, tuple, set, frozenset)):
        return any(holds_bytes(v) for v in value)
    return False


# ---------------------------------------------------------------- 1. reading files
class ReadFiles(unittest.TestCase):
    @needs_pdf
    def test_text_pdf(self):
        doc = resume.read_resume("cv.pdf", PDF)
        self.assertEqual(doc["source"], "pdf")
        self.assertFalse(doc["truncated"])
        self.assertIn("Programming: Python, R, SQL", doc["lines"])
        self.assertIn("Student dropout dashboard - Built a dashboard using SQL and Power BI to track attendance.",
                      doc["lines"])

    @needs_pdf
    def test_word_file_reads_like_the_pdf(self):
        """The same resume saved as PDF and as Word gives the same lines and the same suggestions."""
        pdf, docx = resume.read_resume("cv.pdf", PDF), resume.read_resume("cv.docx", DOCX)
        self.assertEqual(docx["source"], "docx")
        self.assertEqual(pdf["lines"], docx["lines"])
        self.assertEqual(MATCHER.find_skills(pdf), MATCHER.find_skills(docx))

    def test_word_table_and_text_box(self):
        """Each table cell is a line of its own; a text box is read once (Word stores it twice)."""
        lines = resume.read_resume("cv.docx", TABLE_DOCX)["lines"]
        self.assertIn("CCNA, routing and switching, TCP/IP, LAN", lines)
        self.assertIn("Networking", lines)
        boxed = resume.read_resume("cv.docx", fx.make_docx(["SKILLS", {"box": ["Python, SQL"]}, "Teamwork"]))
        self.assertEqual(boxed["lines"], ["SKILLS", "Python, SQL", "Teamwork"])

    @needs_pdf
    def test_contact_details_are_removed_first(self):
        for data in (PDF, DOCX):
            text = "\n".join(resume.read_resume("cv", data)["lines"])
            for private in ("@", "example.com", "+60", "github", "0000"):
                self.assertNotIn(private, text)
            self.assertIn("2023-2027", text)                              # a year range is not a phone number

    @needs_pdf
    def test_words_broken_across_pdf_lines(self):
        doc = resume.read_resume("cv.pdf", fx.make_pdf(["SKILLS", "Python pro-", "gramming, data", "visualisation"]))
        self.assertIn("Python programming, data", doc["lines"])

    @needs_pdf
    def test_files_that_cannot_be_read(self):
        rtf = b"{\\rtf1\\ansi Python, SQL}"
        sheet = _zip({"xl/workbook.xml": "<workbook/>"})
        cases = {
            ("scan.pdf", fx.make_scanned_pdf()): "no_text",
            ("locked.pdf", fx.make_locked_pdf(fx.DATA_STUDENT)): "protected",
            ("damaged.pdf", PDF[:300]): "unreadable",
            ("old.doc", b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + bytes(504)): "doc",
            ("cv.doc", rtf): "unsupported",                                # Word can save RTF with a .doc name
            ("photo.png", b"\x89PNG\r\n\x1a\n" + bytes(100)): "unsupported",
            ("cv.pdf", b"just some text, not a PDF"): "unreadable",       # named like a resume, but it is not one
            ("table.docx", sheet): "unsupported",                         # a zip file without a Word document
            ("empty.pdf", b""): "empty",
            ("huge.pdf", b"%PDF-" + bytes(resume.MAX_BYTES)): "too_large",
            ("evil.docx", _zip({"word/document.xml": '<?xml version="1.0"?><!DOCTYPE w [<!ENTITY a "aaaa">]><w>&a;</w>'})):
                "unreadable",                                              # entities are refused, never expanded
        }
        for (name, data), kind in cases.items():
            with self.subTest(name=name):
                self.assertEqual(kind_of(name, data), kind)

    @needs_pdf
    def test_pdf_locked_only_for_permissions_opens(self):
        """Some PDFs are encrypted with an empty password only to set permissions: these open as usual."""
        doc = resume.read_resume("cv.pdf", fx.make_locked_pdf(fx.DATA_STUDENT, password=""))
        self.assertIn("Programming: Python, R, SQL", doc["lines"])

    @needs_pdf
    def test_long_pdf_is_read_in_part(self):
        pages = [f"Page {k} Python" for k in range(1, 13)]
        doc = resume.read_resume("cv.pdf", fx.make_pdf(pages, per_page=1))
        self.assertTrue(doc["truncated"])
        self.assertEqual(len(doc["lines"]), resume.MAX_PAGES)

    def test_upload_limit_matches_the_reader(self):
        cfg = (ROOT / ".streamlit" / "config.toml").read_text()
        self.assertRegex(cfg, rf"(?m)^\s*maxUploadSize\s*=\s*{resume.MAX_BYTES // (1024 * 1024)}\b")


def _zip(parts):
    import io
    import zipfile
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        for name, text in parts.items():
            z.writestr(name, text)
    return out.getvalue()


# ---------------------------------------------------------------- 2. matching
class Matching(unittest.TestCase):
    @needs_pdf
    def test_skills_in_projects_without_a_skills_section(self):
        self.assertEqual(found("Built a dashboard using SQL and Power BI"), {"SQL": None, "business intelligence": None})
        doc = resume.read_resume("cv.pdf", fx.make_pdf(["PROJECTS", "Built a dashboard using SQL and Power BI"]))
        self.assertEqual(suggestions(doc), ({"SQL", "business intelligence"}, {}))

    def test_excel_the_verb(self):
        self.assertEqual(found("I excel at teamwork"), {"work in teams": None})
        self.assertNotIn("use spreadsheets software", found("We excel in customer service"))
        self.assertIn("use spreadsheets software", clear("Analysed sales data in Excel"))

    def test_wanting_to_learn_is_not_experience(self):
        for text, skill in [("Interested in learning Python", "Python (computer programming)"),
                            ("I want to learn Docker", "manage ICT virtualisation environments"),
                            ("Currently learning SQL", "SQL"), ("Hoping to explore cloud computing", "cloud technologies")]:
            with self.subTest(text=text):
                self.assertEqual(found(text)[skill], "learn")
        mixed = found("Interested in learning Python, but used SQL every day")
        self.assertEqual((mixed["Python (computer programming)"], mixed["SQL"]), ("learn", None))
        for text, skill in [("No experience with Docker", "manage ICT virtualisation environments"),
                            ("I have not used Docker yet", "manage ICT virtualisation environments"),
                            ("Haven't worked with Java", "Java (computer programming)"),
                            ("No prior experience in SQL", "SQL")]:
            with self.subTest(text=text):
                self.assertEqual(found(text)[skill], "not_used")
        self.assertEqual(found("Looking to apply my Python skills")["Python (computer programming)"], None)
        self.assertEqual(found("Python scripts that are still used daily")["Python (computer programming)"], None)

    def test_a_degree_title_adds_no_skills(self):
        for title in ["Bachelor of Science (Hons) Data Science", "Diploma in Computer Networking",
                      "Bachelor of Computer Science (Hons) Software Engineering", "Degree in Information Systems",
                      "Master of Science in Statistics", "Foundation in Science", "BSc Cyber Security, CGPA 3.5"]:
            with self.subTest(title=title):
                self.assertEqual({lab for lab, why in found(title).items() if why != "degree"}, set())
        self.assertIn("statistics", clear("EDUCATION\nRelevant coursework: Statistics, Database Systems"))

    def test_capitals_punctuation_and_duplicates(self):
        self.assertEqual(found("Python, python, PYTHON, Python3, pandas"), {"Python (computer programming)": None})
        self.assertEqual(found("T-SQL, PL/SQL, sql"), {"SQL": None})
        self.assertEqual(set(found("C#, C++, ASP.NET, Node.js")), {"C#", "C++", "ASP.NET", "JavaScript"})
        self.assertEqual(found("Head of R&D"), {})
        dup = [s["label"] for s in MATCHER.find_skills(resume.read_resume("cv.docx", TABLE_DOCX))["skills"]]
        self.assertEqual(len(dup), len(set(dup)))                         # Linux and linux, teamwork and team work

    def test_spellings_and_verb_forms(self):
        self.assertEqual(found("data visualization"), found("data visualisation"))
        self.assertEqual(found("predictive modeling"), {"develop predictive models": None})
        self.assertEqual(found("highly organized"), {"work in an organised manner": None})
        self.assertEqual(found("problem-solving"), {"solve problems": None})
        self.assertEqual(clear("Worked in a team of five. Led the team. Solved problems for customers."),
                         {"work in teams", "lead a team", "solve problems"})

    def test_ambiguous_words_are_left_for_review(self):
        self.assertEqual(found("EXPERIENCE\nSwift response to helpdesk tickets"), {"Swift (computer programming)": "unclear"})
        self.assertEqual(found("a swift response"), {})
        self.assertIn("Swift (computer programming)", clear("PROJECTS\nBuilt an iOS app in Swift"))
        self.assertEqual(clear("SKILLS\nPython, R"), {"Python (computer programming)", "R"})
        self.assertIn("R", clear("PROJECTS\nAnalysed survey data in R"))
        self.assertEqual(found("EXPERIENCE\nIntern at Oracle"), {"Oracle (general)": "company"})
        self.assertEqual(MATCHER.find_skills({"lines": ["Ruby Tan", "SKILLS", "Excel"], "source": "pdf"})["skills"][0]
                         ["label"], "use spreadsheets software")                # a name at the top is not a skill

    def test_sections_interests_and_references(self):
        self.assertEqual(found("INTERESTS\nPhotography, machine learning"), {"machine learning": "interest"})
        self.assertEqual(found("REFERENCES\nDr. Ali, Oracle database team, Python"), {})

    def test_networking_means_two_things(self):
        self.assertEqual(found("Organised a networking event for students"), {"build networks": None})
        self.assertEqual(clear("Networking: CCNA, routing and switching"), {"ICT networking hardware", "Cisco"})
        self.assertNotIn("build networks", found("Building networks of routers and switches"))

    def test_other_languages_are_noted(self):
        r = MATCHER.find_skills(resume.text_lines("Languages: English (fluent), Malay (native), Mandarin"))
        self.assertEqual([s["label"] for s in r["skills"]], ["English"])
        self.assertEqual(r["other_languages"], ["Malay", "Mandarin"])

    def test_the_apps_everyday_names_are_used(self):
        """The names the search box shows in brackets (app_helpers.EVERYDAY_NAMES) find the same skills."""
        for label, names in ah.EVERYDAY_NAMES.items():
            for name in names.split(", "):
                with self.subTest(name=name):
                    self.assertEqual(clear(f"SKILLS\n{name}"), {label})

    def test_only_the_apps_skills_and_no_levels(self):
        self.assertEqual(set(resume.other_names()) - OFFERED, set())        # every other name points to a real skill
        for data in ((PDF,) if HAVE_PDF_READER else ()) + (DOCX, TABLE_DOCX):
            for s in MATCHER.find_skills(resume.read_resume("cv", data))["skills"]:
                self.assertIn(s["label"], OFFERED)
                # no proficiency; "names" (15 Dec 2026) lists the words the resume used for the skill (tool names)
                self.assertEqual(set(s), {"label", "status", "reason", "found", "where", "quote", "names"})
                self.assertIn(s["found"], s["quote"])
                self.assertEqual(s["names"][0], s["found"])
                text = " ".join(resume.read_resume("cv", data)["lines"])
                for n in s["names"]:
                    self.assertIn(n, text)                  # only words that are in the resume itself
                self.assertLessEqual(len(s["quote"]), 112)

    @needs_pdf
    def test_fictional_resumes(self):
        for name, data in [("data_student.pdf", PDF), ("data_student.docx", DOCX)]:
            with self.subTest(name=name):
                self.assertEqual(suggestions(resume.read_resume(name, data)), (fx.DATA_CLEAR, fx.DATA_CHECK))
        self.assertEqual(suggestions(resume.read_resume("network.docx", TABLE_DOCX)), (fx.NETWORK_CLEAR, fx.NETWORK_CHECK))


# ---------------------------------------------------------------- 3. the card on My skills
class ImportCard(unittest.TestCase):
    def test_two_ways_to_add_skills(self):
        """My skills (12 Dec 2026): a switch between "Select skills" (the studio) and "Upload resume" (this card). Both
        panes are drawn and the page's style hides the one not chosen; both change the same list, shown in "Your
        profile" with the "Your skills" box. The choice is kept when the student moves between screens."""
        at = start()
        assert_clean(self, at)
        self.assertEqual(at.radio(key="skills_mode").value, "Select skills")
        parts = order(at)
        where = {name: next(i for i, (_, pid) in enumerate(parts) if pid.endswith(name))
                 for name in ("cv-pane-select", "cv-pane-upload", "cv-import", "-picker")}
        studio = next(i for i, (kind, _) in enumerate(parts) if kind == "component_instance")
        self.assertLess(where["cv-pane-select"], studio)
        self.assertLess(studio, where["cv-pane-upload"])
        self.assertLess(where["cv-pane-upload"], where["cv-import"])
        self.assertLess(where["cv-import"], where["-picker"])           # then the profile, with the "Your skills" box
        self.assertTrue(any(".st-key-cv-pane-upload," in b and "display: none" in b for b in bodies(at)))
        self.assertTrue(any("We find your skills, and you check them before anything is added." in b for b in bodies(at)))
        self.assertTrue(any("not saved or sent anywhere" in c.value for c in at.caption))
        at.radio(key="skills_mode").set_value("Upload resume").run()
        assert_clean(self, at)
        self.assertTrue(any(".st-key-cv-pane-select," in b and "display: none" in b for b in bodies(at)))
        at.switch_page(CAREERS).run()
        at.switch_page(SKILLS).run()
        self.assertEqual(at.radio(key="skills_mode").value, "Upload resume")

    def test_a_waiting_review_opens_on_upload(self):
        at = upload(start(), "data_student.docx", DOCX)
        at.switch_page(ABOUT).run()
        at.switch_page(SKILLS).run()
        self.assertEqual(at.radio(key="skills_mode").value, "Upload resume")
        self.assertTrue(has_review(at))

    def test_review_comes_before_anything_is_added(self):
        at = upload(start(), "data_student.docx", DOCX)
        assert_clean(self, at)
        self.assertEqual(at.session_state["skills"], [])
        self.assertEqual(boxes(at), {**{s: True for s in fx.DATA_CLEAR}, **{s: False for s in fx.DATA_CHECK}})
        self.assertEqual(add_button(at).label, f"Add {len(fx.DATA_CLEAR)} new skills")
        shown = " ".join(texts(at))
        for words in ("You want to learn these", "Listed as interests", "data_student.docx", "Malay"):
            self.assertIn(words, shown)
        for _ in range(3):                                                 # reruns add nothing
            at.run()
        self.assertEqual(at.session_state["skills"], [])
        self.assertTrue(has_review(at))

    def test_confirm_merges_with_skills_chosen_by_hand(self):
        at = studio_send(start(), ["English", "project management"])
        upload(at, "network_student_table.docx", TABLE_DOCX)
        new = fx.NETWORK_CLEAR - {"English"}
        self.assertNotIn("English", boxes(at))                             # already in the profile: shown, not offered
        self.assertTrue(any("Already in your profile" in b and "English" in b for b in bodies(at)))
        self.assertEqual(add_button(at).label, f"Add {len(new)} new skills")
        add_button(at).click().run()
        assert_clean(self, at)
        skills = at.session_state["skills"]
        self.assertEqual(skills[:2], ["English", "project management"])  # the earlier skills stay, first
        self.assertEqual(set(skills[2:]), new)
        self.assertFalse(has_review(at))
        self.assertEqual(at.multiselect(key="picker").value, skills)       # the "Your skills" box
        self.assertEqual(studio_args(at)["selected"], skills)              # the studio's ticks and skill-mix ring
        self.assertEqual(at.get("progress")[0].proto.text, f"{len(skills)} skills selected. Ready to see your careers.")
        self.assertFalse(at.button(key="to_careers").disabled)
        self.assertIn(f"You now have **{len(skills)} skills**", at.success[0].value)
        at.button(key="resume_to_careers").click().run()                   # "See my careers"
        assert_clean(self, at)
        self.assertEqual(at.title[0].value, "My careers")

    def test_untick_and_add_a_missed_skill(self):
        at = upload(start(), "data_student.docx", DOCX)
        box(at, "R").uncheck().run()
        missed(at).select("data models").run()
        self.assertEqual(add_button(at).label, f"Add {len(fx.DATA_CLEAR)} new skills")   # one less, one more
        box(at, "deep learning").check().run()
        self.assertEqual(add_button(at).label, f"Add {len(fx.DATA_CLEAR) + 1} new skills")
        add_button(at).click().run()
        skills = set(at.session_state["skills"])
        self.assertEqual(skills, fx.DATA_CLEAR - {"R"} | {"data models", "deep learning"})
        self.assertIn("R", at.session_state["_resume_declined"])           # remembered as left out

    def test_below_six_skills_says_how_many_more(self):
        at = paste(start(), "Built a dashboard using SQL and Power BI")
        self.assertEqual(at.session_state[REVIEW]["source"], None)
        self.assertTrue(any("the text you pasted" in b for b in bodies(at)))
        self.assertEqual(boxes(at), {"SQL": True, "business intelligence": True})
        add_button(at).click().run()
        msg = at.success[0].value
        self.assertIn("You have **2 skills**: choose **4 more** to see your careers.", msg)
        self.assertNotIn("resume_to_careers", [b.key for b in at.button])
        self.assertTrue(at.button(key="to_careers").disabled)
        studio_send(at, at.session_state["skills"] + ["English"])        # the message goes once the skills change
        self.assertEqual([s.value for s in at.success], [])

    def test_cancel_keeps_the_profile(self):
        at = studio_send(start(), ["English", "statistics"])
        upload(at, "data_student.docx", DOCX)
        box(at, "SQL").uncheck().run()
        at.button(key="resume_cancel").click().run()
        assert_clean(self, at)
        self.assertEqual(at.session_state["skills"], ["English", "statistics"])
        self.assertFalse(has_review(at))
        self.assertIn("Import cancelled. Your skills have not changed.", [t.value for t in at.toast])

    @needs_pdf
    def test_files_that_cannot_be_read_keep_the_profile(self):
        hints = {("scan.pdf", fx.make_scanned_pdf()): ["scanned", "text-based PDF", "Word (.docx)", "paste your skills",
                                                       "select them by hand"],
                 ("locked.pdf", fx.make_locked_pdf(fx.DATA_STUDENT)): ["password"],
                 ("damaged.pdf", PDF[:300]): ["damaged"],
                 ("old.doc", b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + bytes(504)): [".docx"],
                 ("cv.doc", b"{\\rtf1 Python}"): ["PDF and Word (.docx)"],
                 ("empty.pdf", b""): ["empty"]}
        at = studio_send(start(), ["English", "statistics"])
        for (name, data), words in hints.items():
            with self.subTest(name=name):
                upload(at, name, data)
                self.assertFalse(at.exception)
                self.assertEqual(len(at.warning), 1)
                for w in words + ["Your skills have not changed."]:
                    self.assertIn(w, at.warning[0].value)
                self.assertEqual(at.session_state["skills"], ["English", "statistics"])
                self.assertFalse(has_review(at))
                self.assertTrue(paste_box(at).proto.expanded)               # the paste box opens: the message points to it
        paste(at, "   ")                                                   # an empty paste box
        self.assertIn("Paste your skills or the text of your resume first.", at.warning[0].value)

    def test_no_skills_found(self):
        at = upload(start(), "no_skills_resume.docx", fx.make_docx(fx.NO_SKILLS_STUDENT))   # a sample file of the checklist
        assert_clean(self, at)
        self.assertTrue(any(f"We did not find any of the {len(OFFERED)} skills" in i.value for i in at.info))
        self.assertTrue(any("We found no skills in <b>no_skills_resume.docx</b>." in b for b in bodies(at)))
        self.assertFalse(any("untick any that are wrong" in b for b in bodies(at)))      # nothing to untick
        self.assertEqual((add_button(at).label, add_button(at).disabled), ("No skills selected", True))
        at.button(key="resume_cancel").click().run()
        self.assertEqual(at.session_state["skills"], [])

    def test_same_file_twice(self):
        at = upload(start(), "data_student.docx", DOCX)
        first = review_id(at)
        box(at, "SQL").uncheck().run()
        upload(at, "data_student.docx", DOCX)                               # again, while its review is open
        self.assertEqual(review_id(at), first)
        self.assertFalse(boxes(at)["SQL"])                                 # the student's choice is kept
        self.assertIn("This resume is already open for review below.", [t.value for t in at.toast])
        box(at, "SQL").check().run()
        add_button(at).click().run()
        before = list(at.session_state["skills"])
        upload(at, "renamed.docx", DOCX)                                    # the same file (renamed) after importing it
        self.assertTrue(any("You imported this resume before" in i.value for i in at.info))
        self.assertEqual(boxes(at), {s: False for s in fx.DATA_CHECK})     # nothing ticked: all else is in the profile
        self.assertEqual((add_button(at).label, add_button(at).disabled), ("No skills selected", True))
        at.run()
        self.assertEqual(at.session_state["skills"], before)

    def test_a_removed_skill_is_not_added_again(self):
        at = upload(start(), "data_student.docx", DOCX)
        add_button(at).click().run()
        at.multiselect(key="picker").unselect("R").run()                  # removed in the "Your skills" box
        upload(at, "data_student.docx", DOCX)
        self.assertEqual(boxes(at)["R"], False)
        self.assertIn("You left these out before", " ".join(bodies(at)))
        self.assertTrue(add_button(at).disabled)
        at.run()
        self.assertNotIn("R", at.session_state["skills"])
        box(at, "R").check().run()                                         # the student's own choice brings it back
        self.assertEqual(add_button(at).label, "Add 1 new skill")
        add_button(at).click().run()
        self.assertIn("R", at.session_state["skills"])
        self.assertNotIn("R", at.session_state["_resume_declined"])

    def test_moving_between_screens_keeps_the_review(self):
        at = upload(studio_send(start(), ["English"]), "data_student.docx", DOCX)
        box(at, "SQL").uncheck().run()
        missed(at).select("data models").run()
        for page in (ABOUT, CAREERS, SKILLS):
            at.switch_page(page).run()
            assert_clean(self, at)
        self.assertTrue(has_review(at))
        self.assertEqual(at.session_state["skills"], ["English"])          # nothing added on the way
        self.assertFalse(boxes(at)["SQL"])
        self.assertEqual(missed(at).value, ["data models"])
        add_button(at).click().run()
        self.assertEqual(set(at.session_state["skills"]), fx.DATA_CLEAR - {"SQL"} | {"data models"})

    def test_an_example_student_then_an_import(self):
        at = start(example="data")
        upload(at, "network_student_table.docx", TABLE_DOCX)
        add_button(at).click().run()
        skills = at.session_state["skills"]
        self.assertEqual(skills[:len(ah.EXAMPLES["Data science student"])], ah.EXAMPLES["Data science student"])
        self.assertEqual(set(skills), set(ah.EXAMPLES["Data science student"]) | fx.NETWORK_CLEAR)


class Privacy(unittest.TestCase):
    def test_only_confirmed_skills_are_kept(self):
        at = upload(start(), "data_student.docx", DOCX)
        during = state_text(at)
        self.assertNotIn(INBOX, at.session_state)                         # the file's bytes are gone after the run
        self.assertFalse(holds_bytes(dict(at.session_state.to_dict())))
        for private in ("Aina Sofea", "example.com", "Contoh Referee", "Universiti Contoh", "explaining numbers"):
            self.assertNotIn(private, during)                               # only the skills and short quotes are kept
        add_button(at).click().run()
        after = state_text(at)
        for quoted in ("Photography", "dashboard", "attendance", "Interested in learning"):
            self.assertNotIn(quoted, after)                                 # the quotes went with the review
        self.assertFalse(has_review(at))

    def test_about_page_says_what_is_kept(self):
        """The privacy note on About matches what the session keeps after an import: the skills, which came from a
        resume or were left out, and the file's SHA-256 fingerprint."""
        import hashlib
        at = upload(start(), "data_student.docx", DOCX)
        box(at, "R").uncheck().run()
        add_button(at).click().run()
        self.assertEqual(at.session_state["_resume_files"], {hashlib.sha256(DOCX).hexdigest()})
        self.assertEqual(at.session_state["_resume_imported"], fx.DATA_CLEAR - {"R"})
        self.assertEqual(at.session_state["_resume_declined"], {"R"})
        at.switch_page(ABOUT).run()
        note = next(m.value for m in at.markdown if m.value.startswith("**If you upload a resume**"))
        for words in ("no AI service", "taken out of the upload box", "saved to disk", "file's name", "short quote",
                      "which you left out", "SHA-256"):
            self.assertIn(words, note)

    def test_the_upload_is_deleted_from_streamlits_store(self):
        """resume_card._forget_upload removes the file from Streamlit 1.50's store of uploaded files at once."""
        from streamlit.runtime.memory_uploaded_file_manager import MemoryUploadedFileManager
        from streamlit.runtime.uploaded_file_manager import UploadedFileRec
        sys.path.insert(0, str(ROOT / "app"))
        import resume_card
        store = MemoryUploadedFileManager("/_stcore/upload_file")
        store.add_file("s1", UploadedFileRec("f1", "cv.docx", "application/octet-stream", DOCX))
        self.assertEqual(len(store.get_files("s1", ["f1"])), 1)
        with mock.patch("streamlit.runtime.get_instance", return_value=mock.Mock(uploaded_file_mgr=store)), \
                mock.patch("streamlit.runtime.scriptrunner.get_script_run_ctx", return_value=mock.Mock(session_id="s1")):
            resume_card._forget_upload(mock.Mock(file_id="f1"))
        self.assertEqual(store.get_files("s1", ["f1"]), [])

    def test_code_writes_nothing_and_calls_no_service(self):
        """Like FT-32 for the rest of the app: no file writing, web calls, printing or logging of the text."""
        bad = re.compile(r"open\([^)]*['\"][wa]b?['\"]|\.to_(csv|parquet|excel|pickle)\(|\.write_(text|bytes)\(|"
                         r"(json|pickle|joblib)\.dump\(|^\s*(import|from)\s+(requests|urllib|http|socket|tempfile)\b|"
                         r"\bprint\(|\blogging\.(info|debug|warning|error)\(|st\.cache_data", re.M)
        for p in (*sorted((ROOT / "carevolve" / "domain" / "resume").glob("*.py")), ROOT / "app" / "resume_card.py"):
            self.assertEqual(bad.findall(p.read_text()), [], p.name)

    def test_no_file_changes_while_importing(self):
        def snapshot():
            out = {}
            for top in ("app", "carevolve", "data", "models", "reports", "docs", "tests", ".streamlit"):
                for p in (ROOT / top).rglob("*"):
                    if p.is_file() and "__pycache__" not in p.parts:
                        out[p] = (p.stat().st_mtime_ns, p.stat().st_size)
            return out
        before = snapshot()
        at = upload(start(), "data_student.docx", DOCX)
        add_button(at).click().run()
        upload(at, "network_student_table.docx", TABLE_DOCX)
        at.button(key="resume_cancel").click().run()
        upload(at, "scan.pdf", fx.make_scanned_pdf())
        self.assertEqual([str(p) for p, s in snapshot().items() if before.get(p) != s], [])


# ---------------------------------------------------------------- 4. the key acceptance test
class SameResultsEitherWay(unittest.TestCase):
    """The same final skills, chosen by hand or through the resume import, give identical career rankings, skill gaps
    and jobs beyond IT: every element of the three results screens is the same, for each of the 17 careers on
    My skill gaps, and so is the engine's answer."""

    def compare(self, imported, by_hand):
        a, b = imported.session_state["skills"], by_hand.session_state["skills"]
        self.assertEqual(set(a), set(b))
        self.assertNotEqual(a, b)                      # chosen in another order: the order does not matter either
        reports = 0
        for page in (CAREERS, JOBS, GAPS):
            imported.switch_page(page).run()
            seen = screen(imported)                   # right after its own run (the report is read from that run)
            by_hand.switch_page(page).run()
            assert_clean(self, imported)
            assert_clean(self, by_hand)
            self.assertEqual(seen, screen(by_hand), page)
            reports += sum(1 for kind, *_ in seen if kind == "download_button")
            if page == CAREERS:                       # the screens compared are full ones: 3 careers, in order
                self.assertEqual([r for r, *_ in career_cards_shown(imported)], [1, 2, 3])
        self.assertEqual(reports, 2)                  # the report on My careers and on My skill gaps was compared
        options = list(ah.career_options(ah.career_cards(rec.recommend(a, ASSETS), a, ASSETS), ASSETS))
        self.assertGreaterEqual(len(options), 17)
        for career in options:                        # the skill gaps for every career a student can pick
            imported.selectbox(key="gap_career").set_value(career).run()
            seen = screen(imported)
            by_hand.selectbox(key="gap_career").set_value(career).run()
            self.assertEqual(seen, screen(by_hand), career)
        x, y = rec.recommend(a, ASSETS), rec.recommend(b, ASSETS)
        self.assertTrue(x["careers"].equals(y["careers"]))
        self.assertEqual(list(x["gaps"]), list(y["gaps"]))
        for career in x["gaps"]:
            for kind in x["gaps"][career]:
                self.assertTrue(x["gaps"][career][kind].equals(y["gaps"][career][kind]), (career, kind))
        self.assertEqual(repr(x["other_jobs"]), repr(y["other_jobs"]))
        return a

    @needs_pdf
    def test_resume_accepted_as_found_vs_search_box(self):
        imported = upload(start(), "data_student.pdf", PDF)
        add_button(imported).click().run()
        by_hand = start()
        by_hand.multiselect(key="picker").set_value(sorted(imported.session_state["skills"], key=str.lower)).run()
        self.compare(imported, by_hand)

    def test_resume_edited_on_top_of_manual_skills_vs_studio(self):
        imported = studio_send(start(), ["project management", "English"])
        upload(imported, "network_student_table.docx", TABLE_DOCX)
        box(imported, "build networks").uncheck().run()
        box(imported, "Python (computer programming)").check().run()
        missed(imported).select("data models").run()
        add_button(imported).click().run()
        final = imported.session_state["skills"]
        self.assertEqual(set(final), fx.NETWORK_CLEAR - {"build networks"} | {"Python (computer programming)",
                                                                               "data models", "project management"})
        by_hand = studio_send(start(), list(reversed(final)))
        self.compare(imported, by_hand)


if __name__ == "__main__":
    unittest.main()
