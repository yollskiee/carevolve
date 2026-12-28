"""The career report and "Copy my plan" (15 Dec 2026, master prompt improvement 3).

The PDF is read back with the standard library (its text is in compressed content streams, as hex strings), so these
tests also run on the system Python 3.9, which has no pypdf; where pypdf is installed it opens the file too.
The reports are taken from the app itself (AppTest), from the in-memory store Streamlit serves downloads from.
"""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "app"))

import resume_fixtures as fx  # noqa: E402
from carevolve.reporting import career_report, pdf as report_pdf  # noqa: E402
from carevolve.domain import skill_names as sn  # noqa: E402
from test_app import ah, career_cards_shown, home, pdf_text, report_bytes, start  # noqa: E402

try:
    from pypdf import PdfReader
except ImportError:          # the system Python 3.9 has no pypdf
    PdfReader = None

FICTIONAL = "\n".join(fx.FICTIONAL)
DATA = ah.EXAMPLES["Data science student"]
NETWORK = ah.EXAMPLES["Network (netcentric) student"]


def skills_section(text):
    """What the report's "Your skills (N)" section lists, as one line."""
    m = re.search(r"Your skills \((\d+)\) (.*?) (?:Also counted:.*?)?Your top careers", text, re.S)
    return int(m.group(1)), " ".join(m.group(2).split())


def paste(at, text):
    at.radio(key="skills_mode").set_value("Upload resume").run()
    box = next(t for t in at.text_area if t.key.startswith("resume_text_"))
    box.set_value(text)
    at.button(key="resume_find").click().run()
    at.button(key="resume_add").click().run()
    return at


def go(at, page):
    return at.switch_page(page).run()


def fictional_session():
    """The brief's journey: paste the fictional resume, see the careers, save Statistics and mark its task done."""
    at = paste(start(), FICTIONAL)
    at = go(at, "screens/my_careers.py")
    at = go(at, "screens/my_skill_gaps.py")
    career = at.session_state["gap_career"]
    at.button(key=f"save::{career}::statistics").click().run()
    at.checkbox(key=f"done::{career}::statistics").check().run()
    return at, career


class Writer(unittest.TestCase):
    def test_structure(self):
        doc = report_pdf.Document("Test")
        for i in range(3):
            p = doc.page()
            p.text(50, 800, f"Page {i} · ’ – ok", "F2", 12)
            p.link(50, 790, 100, 810, "https://example.org/a(b)")
        data = doc.bytes()
        self.assertTrue(data.startswith(b"%PDF-1.4"))
        self.assertTrue(data.rstrip().endswith(b"%%EOF"))
        self.assertEqual(data.count(b"/Type /Page "), 3)
        self.assertEqual(data.count(b"/Subtype /Link"), 3)
        xref = int(re.search(rb"startxref\n(\d+)", data).group(1))
        offsets = [int(o) for o in re.findall(rb"(\d{10}) 00000 n", data[xref:])]
        for n, off in enumerate(offsets, start=1):
            self.assertTrue(data[off:].startswith(f"{n} 0 obj".encode()), n)
        self.assertEqual(pdf_text(data)[1], "Page 1 · ’ – ok")
        if PdfReader:
            import io
            self.assertEqual(len(PdfReader(io.BytesIO(data)).pages), 3)

    def test_a_block_is_measured_without_drawing(self):
        doc = report_pdf.Document("Test")
        lay = career_report.Layout(doc)
        text = "A long line of words that wraps over more than one line in the report's width. " * 4
        before = lay.y
        h = career_report.height_of(lambda probe: probe.para(text))
        self.assertEqual(lay.y, before)                                  # nothing moved or drawn
        lay.para(text)
        self.assertAlmostEqual(before - lay.y, h)
        lay.y = career_report.BOTTOM + h - 1                             # does not fit: a new page
        lay.keep(h)
        self.assertEqual(len(doc.pages), 2)
        lay.keep(career_report.FULL_PAGE + 1)                            # taller than a page: no empty page
        self.assertEqual(len(doc.pages), 2)

    def test_wrap_keeps_to_the_width(self):
        text = "Business intelligence (Power BI, Tableau) and Spreadsheets (Excel) " * 3
        for line in report_pdf.wrap(text, "F1", 9, 120):
            self.assertLessEqual(report_pdf.text_width(line, "F1", 9), 120)
        self.assertEqual(report_pdf.wrap("A" * 80, "F1", 9, 60)[0], report_pdf.wrap("A" * 80, "F1", 9, 60)[0])


class FictionalReport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.at, cls.career = fictional_session()
        cls.pdf = report_bytes()
        cls.pages = pdf_text(cls.pdf)
        cls.text = " ".join(cls.pages)

    def test_two_pages_with_numbers(self):
        self.assertEqual(len(self.pages), 2)
        self.assertIn("Page 1 of 2", self.pages[0])
        self.assertIn("Page 2 of 2", self.pages[1])
        if PdfReader:
            import io
            self.assertEqual(len(PdfReader(io.BytesIO(self.pdf)).pages), 2)

    def test_results_as_on_the_screens(self):
        for words in ("Business Data Analyst", "Software Developer role · 90% fit",
                      "2027 projection · 1.5% of Luxembourg IT ads", "Spreadsheets (Excel)",
                      "Business intelligence (Power BI, Tableau)", "Version control (Git)", "Statistics",
                      "Practice task done", "Free resource: OpenIntro Statistics (free textbook)",
                      "Saved by you", "Suggested by Carevolve from job ads", "Target career: Business Data Analyst",
                      "It does not predict your chance of being hired",
                      "74% of actual values fell within such intervals"):
            self.assertIn(words, self.text)

    def test_clean_page_breaks(self):
        # Seen in the browser on 15 Dec 2026: the first list of skills to learn was split over two pages. A heading
        # now stays with what follows it, and a short list is never split.
        page = next(p for p in self.pages if "Skills to learn first for Business Data Analyst" in p)
        for words in ("Technical & business skills", "Microsoft Office", "Information security policies",
                      "Soft skills & languages", "Working with professionals", "Communication"):
            self.assertIn(words, page)
        page = next(p for p in self.pages if "My learning plan" in p)
        self.assertIn("Practice task: Compare the mean and median of monthly sales.", page)

    def test_the_link_is_clickable(self):
        self.assertIn(b"/URI (https://www.openintro.org/book/os/)", self.pdf)

    def test_no_resume_text_file_name_or_contact(self):
        for words in ("Final-year Information Systems student", "Kubernetes", "AWS", "sales dashboard", ".pdf", ".docx"):
            self.assertNotIn(words, self.text)
        self.assertNotIn(b"/Author", self.pdf)

    def test_copy_my_plan(self):
        frames = [f for f in self.at.get("iframe") if "Copy my plan" in f.proto.srcdoc]
        self.assertEqual(len(frames), 1)
        code = [c.value for c in self.at.code]
        self.assertEqual(len(code), 1)
        self.assertIn("- Statistics (practice task done): Compare the mean and median of monthly sales.", code[0])
        self.assertIn('"My Carevolve learning plan', frames[0].proto.srcdoc)
        self.assertNotIn("clipboard.writeText(text)", frames[0].proto.srcdoc.split("addEventListener")[0])


class Freshness(unittest.TestCase):
    """After a skill change, a new target career, a plan edit or a reset, the download holds the new report."""

    def test_follows_every_change(self):
        at, career = fictional_session()
        first = " ".join(pdf_text(report_bytes()))
        # a plan edit: take Statistics out again
        at.button(key=f"unplan::{career}::statistics").click().run()
        edited = " ".join(pdf_text(report_bytes()))
        self.assertIn("Practice task done", first)
        self.assertIn("You have not saved any skills yet", edited)
        # a new target career
        at.selectbox(key="gap_career").set_value("Web Developer").run()
        target = " ".join(pdf_text(report_bytes()))
        self.assertIn("Target career: Web Developer", target)
        self.assertIn("Not in your top 3 careers (Software Developer role)", target)
        # a skill change ("I have this skill" on the first skill to learn)
        have = next(b.key for b in at.button if b.key and b.key.startswith("have::"))
        added = have.split("::", 1)[1]
        at.button(key=have).click().run()
        changed = " ".join(pdf_text(report_bytes()))
        self.assertIn("Your skills (8)", changed)
        self.assertIn("Your skills (7)", target)
        # on My careers the report follows too
        at = go(at, "screens/my_careers.py")
        self.assertIn("Your skills (8)", " ".join(pdf_text(report_bytes())))
        # a reset: no skills, so no results and no report
        at.button(key="clear_all").click().run()
        at.button(key="confirm_ok").click().run()            # since 17 Dec 2026 the dialog asks first
        self.assertEqual([b for b in at.get("download_button")], [])
        self.assertTrue(added)

    def test_empty_plan_still_offers_the_report(self):
        at = home()
        at.session_state["skills"] = DATA
        at = go(at, "screens/my_skill_gaps.py")
        self.assertEqual(len(at.get("download_button")), 1)
        text = " ".join(pdf_text(report_bytes()))
        self.assertIn("You have not saved any skills yet", text)
        self.assertEqual([f for f in at.get("iframe") if "Copy my plan" in f.proto.srcdoc], [])

    def test_long_plan_adds_pages(self):
        at = home()
        at.session_state["skills"] = NETWORK
        at = go(at, "screens/my_skill_gaps.py")
        for key in [b.key for b in at.button if b.key and b.key.startswith("save::")]:
            at.button(key=key).click().run()
        at.selectbox(key="gap_career").set_value("Web Developer").run()
        for key in [b.key for b in at.button if b.key and b.key.startswith("save::")]:
            at.button(key=key).click().run()
        pages = pdf_text(report_bytes())
        self.assertGreaterEqual(len(pages), 3)
        for i, page in enumerate(pages, start=1):
            self.assertIn(f"Page {i} of {len(pages)}", page)
        self.assertIn("Career report (continued)", pages[1])


class Sessions(unittest.TestCase):
    def test_two_sessions_do_not_mix(self):
        a, b = home(), home()
        a.session_state["skills"] = DATA
        b.session_state["skills"] = NETWORK
        a = go(a, "screens/my_careers.py")
        text_a = " ".join(pdf_text(report_bytes()))
        b = go(b, "screens/my_careers.py")
        text_b = " ".join(pdf_text(report_bytes()))
        # each session keeps only its own results (no shared cache) ...
        self.assertEqual(list(a.session_state["_results"]), [("result", tuple(sorted(DATA)))])
        self.assertEqual(list(b.session_state["_results"]), [("result", tuple(sorted(NETWORK)))])
        # ... and each report lists its own student's skills and top careers, and not the other's
        careers_a = [name for _, name, *_ in career_cards_shown(a)]
        careers_b = [name for _, name, *_ in career_cards_shown(b)]
        self.assertTrue(set(careers_a).isdisjoint(careers_b))
        for text, own, careers, other in ((text_a, DATA, careers_a, careers_b), (text_b, NETWORK, careers_b, careers_a)):
            self.assertEqual(skills_section(text), (len(own), " · ".join(sn.name(s) for s in own)))
            for career in careers:
                self.assertIn(career, text)
            for career in other:
                self.assertNotIn(career, text)
        self.assertIn("Data Scientist / Machine Learning Engineer", careers_a)
        self.assertIn("Telecom Network Engineer", careers_b)

    def test_results_are_not_cached_across_sessions(self):
        code = "".join(p.read_text(encoding="utf-8") for p in [ROOT / "app" / "common.py", *(ROOT / "app" / "state").glob("*.py")])
        self.assertIsNone(re.search(r"^\s*@st\.cache_data|st\.cache_data\(", code, re.M))   # used nowhere (named in a note)
        for name in ("report.py",):
            text = (ROOT / "app" / name).read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"open\([^)]*['\"][wa]b?['\"]|\.write_(text|bytes)\(|st\.cache_data|"
                                        r"^\s*(import|from)\s+(requests|urllib|http|socket|tempfile)\b|\bprint\(", text, re.M))
        for name in ("pdf.py", "career_report.py"):
            text = (ROOT / "carevolve" / "reporting" / name).read_text(encoding="utf-8")
            # nothing written to a file (the logo is only read, into memory), sent out or printed to the log
            self.assertIsNone(re.search(r"open\([^)]*['\"][wax]b?\+?['\"]|\.write_(text|bytes)\(|\.save\(|"
                                        r"^\s*(import|from)\s+(requests|urllib|http|socket|tempfile)\b|\bprint\(",
                                        text, re.M))
            self.assertNotIn("open(", text.replace("Image.open(io.BytesIO(", ""))     # the only open: a picture in memory


class PlanText(unittest.TestCase):
    def test_plan_text(self):
        data = {"made": "15 December 2026", "plan": [{"career": "Web Developer", "items": [
            {"name": "JavaScript", "activity": "Add a button.", "link": None, "done": False}]}]}
        self.assertEqual(career_report.plan_text(data), "My Carevolve learning plan (15 December 2026)\n\nWeb Developer\n"
                         "- JavaScript: Add a button.\n\nPractice tasks and links are learning suggestions picked by "
                         "hand for Carevolve, not results of its model.")


if __name__ == "__main__":
    unittest.main()
