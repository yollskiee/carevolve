"""The career report: an A4 PDF of the student's results, and the text of "Copy my plan" (15 Dec 2026, master prompt
improvement 3; RO3).

build(data) lays the report out with carevolve/reporting/pdf.py and returns the PDF's bytes; plan_text(data) gives the saved
learning plan as plain text. `data` is plain values made by app/report.py from the results the screens show (the
same career cards, target career, gap lists and plan), so the report always matches the screens. It holds no resume
text, file name or contact details, and nothing here writes a file.

Layout: page 1 starts with the logo and an "at a glance" box that answers the student's three questions (which
career to explore, what the score means, what to learn first); then the student's skills, the top 3 careers (broad
role and fit, apart from the 2027 projection), the target career and its demand, the skills to learn first
(suggested, ties marked), the saved learning plan (saved by the student, with the practice tasks) and how to read it.
Blocks are never split across pages, and a heading stays with what follows it (a block is measured by drawing it
once on a page that keeps nothing, height_of); every page has the emerald band, a footer and its number.
"""
from pathlib import Path

from carevolve.reporting import pdf

LOGO = Path(__file__).resolve().parents[2] / "app" / "static" / "logo.png"

# the app's colours (app/assets/theme.css)
GREEN, DEEP, INK, SUB, LINE, MINT, MINT2, VIOLET = ("#087356", "#0c483b", "#102f29", "#4a6259", "#d3e2d7", "#e3f1e7",
                                                    "#f0f7f1", "#6554a4")
M = 48                                   # side margins (points)
W = pdf.PAGE_W - 2 * M                   # width of the text
BOTTOM = 62                              # lowest baseline of the content (the footer is below)
TITLE = "Carevolve career report"
FULL_PAGE = pdf.PAGE_H - 62 - BOTTOM     # the room for content on a continued page


class Layout:
    """Writes blocks down the pages; a block that does not fit on the page starts a new one (never split)."""

    def __init__(self, doc):
        self.doc, self.page, self.y = doc, None, 0.0
        self.new_page()

    def new_page(self):
        self.page = self.doc.page()
        self.page.rect(0, pdf.PAGE_H - 6, pdf.PAGE_W, 6, fill=GREEN)
        if len(self.doc.pages) == 1:
            self.y = pdf.PAGE_H - 34
        else:
            self.page.image("Logo", M, pdf.PAGE_H - 38, 78, 18)
            self._right(pdf.PAGE_H - 31, "Career report (continued)", "F1", 8.5, SUB)
            self.y = pdf.PAGE_H - 62

    def need(self, h):
        if self.y - h < BOTTOM:
            self.new_page()

    def keep(self, h):
        """Start a new page for a block of height h that does not fit here (unless it is taller than a whole page)."""
        if h <= FULL_PAGE:
            self.need(h)

    def _right(self, y, text, font, size, colour):
        self.page.text(pdf.PAGE_W - M - pdf.text_width(text, font, size), y, text, font, size, colour)

    # ------------------------------------------------------------ measured pieces
    @staticmethod
    def lines(text, font, size, width, leading=None):
        """[(line, font, size)] and their height."""
        lead = leading or size * 1.32
        rows = pdf.wrap(text, font, size, width)
        return rows, lead * len(rows), lead

    def para(self, text, font="F1", size=9.5, colour=INK, x=M, width=W, after=5, keep=0):
        rows, h, lead = self.lines(text, font, size, width)
        self.need(h + keep)
        for row in rows:
            self.y -= lead
            self.page.text(x, self.y + lead * 0.24, row, font, size, colour)
        self.y -= after
        return h

    def heading(self, text, note=None):
        """A section heading, kept with at least the start of what follows it. A long heading wraps; a side note that
        would touch it goes under it."""
        rows = pdf.wrap(text, "F2", 12.5, W - 9)
        beside = note and len(rows) == 1 and pdf.text_width(text, "F2", 12.5) + pdf.text_width(note, "F3", 8.5) + 24 < W - 9
        self.need(64 + 16 * (len(rows) - 1))
        for i, row in enumerate(rows):
            self.y -= 14 if i == 0 else 16
            self.page.rect(M, self.y - 1, 3, 13, fill=GREEN)
            self.page.text(M + 9, self.y + 1, row, "F2", 12.5, DEEP)
        if note and beside:
            self._right(self.y + 2, note, "F3", 8.5, SUB)
        elif note:
            self.y -= 12
            self.page.text(M + 9, self.y + 1, note, "F3", 8.5, SUB)
        self.y -= 9


class _Nothing:
    """A page that keeps nothing: what is drawn on it is only measured."""

    def __getattr__(self, name):
        return lambda *args, **kwargs: None


def height_of(draw):
    """How tall a block is: draw(layout) is run once on a page that keeps nothing and has all the room it needs."""
    probe = Layout.__new__(Layout)
    probe.doc, probe.page, probe.y = None, _Nothing(), 1e6
    draw(probe)
    return 1e6 - probe.y


def _footers(doc):
    n = len(doc.pages)
    for i, page in enumerate(doc.pages, start=1):
        page.line(M, 44, pdf.PAGE_W - M, 44, LINE, 0.7)
        page.text(M, 31, "Carevolve: a UiTM final-year project prototype. Not professional career advice.", "F1", 7.5, SUB)
        num = f"Page {i} of {n}"
        page.text(pdf.PAGE_W - M - pdf.text_width(num, "F1", 7.5), 31, num, "F1", 7.5, SUB)


# ---------------------------------------------------------------- the parts of the report
def _title(lay, data):
    p = lay.page
    p.image("Logo", M, pdf.PAGE_H - 62, 26 * 520 / 120, 26)
    lay._right(pdf.PAGE_H - 44, "CAREER REPORT", "F2", 8.5, GREEN)
    lay._right(pdf.PAGE_H - 57, data["made"], "F1", 8.5, SUB)
    lay.y = pdf.PAGE_H - 86
    lay.y -= 20
    p.text(M, lay.y, "Your Carevolve career report", "F2", 20, DEEP)
    lay.y -= 8
    lay.para(f"Made on {data['made']} from the skills you gave and {data['ads']:,} IT job ads in Luxembourg (ADEM), "
             f"{data['period']}. A student prototype: use it to explore, not as professional career advice.",
             "F1", 9, SUB, after=8)


def _glance(lay, data):
    """The three questions, answered in one box."""
    c = data["careers"][0] if data["careers"] else None
    first = [it["name"] for group in data["priorities"][:1] for it in group["items"][:3]]
    rows = []
    if c:
        rows.append(("Career to explore first", f"{c['career']} ({c['fit_line']})"))
        rows.append(("What the score means", c["fit_meaning"]))
    if first:
        rows.append((f"What to learn first for {data['target']['career']}", ", ".join(first)))
    if not rows:
        return
    pad, label_w = 12, 150
    measured = []
    for lab, text in rows:
        text_rows, height, lead = lay.lines(text, "F1", 9.2, W - 2 * pad - label_w)
        label_rows = pdf.wrap(lab, "F2", 9.2, label_w - 12)
        measured.append((label_rows, text_rows, max(height, lead * len(label_rows)), lead))
    h = sum(m[2] for m in measured) + 2 * pad + 6 * (len(measured) - 1)
    lay.need(h + 8)
    top = lay.y - 4
    lay.page.rect(M, top - h, W, h, fill=MINT2, stroke="#c9dccc", radius=8)
    lay.page.rect(M, top - h, 4, h, fill=GREEN)
    y = top - pad
    for label_rows, text_rows, height, lead in measured:
        for i, r in enumerate(label_rows):
            lay.page.text(M + pad, y - lead * (i + 1) + lead * 0.24, r, "F2", 9.2, DEEP)
        for i, r in enumerate(text_rows):
            lay.page.text(M + pad + label_w, y - lead * (i + 1) + lead * 0.24, r, "F1", 9.2, INK)
        y -= height + 6
    lay.y = top - h - 10


def _skills(lay, data):
    lay.heading(f"Your skills ({len(data['skills'])})")
    lay.para(" · ".join(data["skills"]) or "None yet.", "F1", 9.5, INK, after=3)
    if data["implied"]:
        lay.para("Also counted: " + "; ".join(data["implied"]) + ".", "F3", 8.5, SUB, after=3)


def _careers(lay, data):
    if not data["careers"]:
        return
    lay.keep(height_of(lambda probe: _careers_block(probe, data)))
    _careers_block(lay, data)


def _careers_block(lay, data):
    lay.heading("Your top careers", "Fit is for the broad IT role")
    gap, pad = 10, 9
    cw = (W - 2 * gap) / 3
    inner = cw - 2 * pad
    cards = []
    for c in data["careers"]:
        parts = [(("Best fit" if c["rank"] == 1 else f"Career {c['rank']}"), "F2", 8, GREEN, 2),
                 (c["career"], "F2", 10.5, INK, 3), (c["fit_line"], "F2", 8.8, DEEP, 9)]
        if c["projection"]:
            parts.append((c["projection"], "F1", 8.2, VIOLET, 1))
        if c["trend"]:
            parts.append((c["trend"], "F1", 8.2, SUB, 5))
        if c["reasons"]:
            parts.append(("Skills that raised this fit most:" if c["reasons_kind"] == "raised" else "Its ads ask for your:",
                          "F2", 7.8, SUB, 1))
            parts.append((", ".join(c["reasons"]), "F1", 8.2, INK, 3))
        for note in c["notes"]:
            parts.append((note, "F3", 7.6, SUB, 2))
        measured = [(lay.lines(text, font, size, inner), font, size, colour, after)
                    for text, font, size, colour, after in parts]
        cards.append((c, measured, sum(m[0][1] + m[4] for m in measured) + 2 * pad))
    h = max(m[2] for m in cards)
    lay.need(h + 6)
    top = lay.y - 2
    for i, (c, measured, _) in enumerate(cards):
        x = M + i * (cw + gap)
        lay.page.rect(x, top - h, cw, h, fill="#ffffff" if c["rank"] > 1 else MINT2,
                      stroke=GREEN if c["rank"] == 1 else LINE, width=1 if c["rank"] == 1 else 0.8, radius=7)
        y = top - pad
        for k, ((rows, height, lead), font, size, colour, after) in enumerate(measured):
            for r in rows:
                y -= lead
                lay.page.text(x + pad, y + lead * 0.24, r, font, size, colour)
            if k == 2:                                           # the fit's meter, under the fit line
                lay.page.rect(x + pad, y - 5, inner, 3.2, fill=LINE)
                lay.page.rect(x + pad, y - 5, max(1.5, inner * min(c["probability"], 100) / 100), 3.2, fill=GREEN)
            y -= after
    lay.y = top - h - 8
    lay.para("Role fit is a model estimate: out of 100 job ads with skills like yours, about this many were for that "
             "broad role. It does not predict your chance of being hired. The 2027 projection is the career's projected share of IT job ads "
             "in Luxembourg.", "F3", 8.3, SUB, after=2)


def _target(lay, data):
    lay.keep(height_of(lambda probe: _target_block(probe, data)))
    _target_block(lay, data)


def _target_block(lay, data):
    t = data["target"]
    lay.heading(f"Target career: {t['career']}")
    lay.para(t["fit_line"] or f"Not in your top 3 careers ({t['role']} role).", "F2", 9.5, DEEP, after=3)
    for line in t["demand"]:
        lay.para(line, "F1", 9.2, INK, after=2)
    if t["masco"]:
        lay.para(f"Malaysian job group to look up: {t['masco']}. A name reference only: the demand above is from job "
                 "ads in Luxembourg.", "F1", 8.6, SUB, after=2)


def _priorities(lay, data):
    groups = data["priorities"]

    def first(probe):
        _priorities_head(probe, data)
        for group in groups[:1]:
            _priority_group(probe, group)
    lay.keep(height_of(first))
    _priorities_head(lay, data)
    for i, group in enumerate(groups):
        if i:
            lay.keep(height_of(lambda probe: _priority_group(probe, group)))
        _priority_group(lay, group)


def _priorities_head(lay, data):
    t = data["target"]
    lay.heading(f"Skills to learn first for {t['career']}", "Suggested by Carevolve from job ads")
    lay.para(f"The first three of each list (and any skill tied with the third), from {t['ads']:,} recent job ads for "
             f"this career ({data['recent']}). The full lists are on My skill gaps.", "F1", 8.6, SUB, after=4)


def _priority_group(lay, group):
    """One list of skills to learn (technical, or soft skills and languages)."""
    lay.para(group["title"], "F2", 9.6, GREEN, after=2, keep=26)
    if not group["items"]:
        lay.para("Nothing to add: you already have every skill of this kind its ads ask for.", "F3", 8.6, SUB)
    else:
        for it in group["items"]:
            _priority_item(lay, it)
    lay.y -= 2


def _priority_item(lay, it):
    head = it["name"] + f"  ·  {it['label']}" + ("  ·  tied: same score" if it["tied"] else "") + \
        ("  ·  saved in your plan" if it["saved"] else "")
    rows, h1, lead1 = lay.lines(head, "F2", 9.2, W - 22)
    rows2, h2, lead2 = lay.lines(it["reason"], "F1", 8.5, W - 22)
    lay.need(h1 + h2 + 6)
    lay.page.text(M + 2, lay.y - lead1 + lead1 * 0.24, f"{it['rank']}.", "F2", 9.2, GREEN)
    for r in rows:
        lay.y -= lead1
        lay.page.text(M + 22, lay.y + lead1 * 0.24, r, "F2", 9.2, INK)
    for r in rows2:
        lay.y -= lead2
        lay.page.text(M + 22, lay.y + lead2 * 0.24, r, "F1", 8.5, SUB)
    lay.y -= 6


def _plan(lay, data):
    plan = data["plan"]

    def head(probe):
        _plan_head(probe, data)
        if plan:
            _plan_career(probe, plan[0], first_only=True)
    lay.keep(height_of(head))
    _plan_head(lay, data)
    for i, career in enumerate(plan):
        if i:
            lay.keep(height_of(lambda probe: _plan_career(probe, career, first_only=True)))
        _plan_career(lay, career)


def _plan_head(lay, data):
    lay.heading("My learning plan", "Saved by you")
    if not data["plan"]:
        lay.para("You have not saved any skills yet. On My skill gaps, press 'Save to my plan' for the skills you want "
                 "to learn; they then appear here with a practice task.", "F1", 9.2, INK)
    else:
        lay.para("Practice tasks and links are learning suggestions picked by hand for Carevolve, not results of its "
                 "model.", "F3", 8.4, SUB, after=4)


def _plan_career(lay, career, first_only=False):
    """One career's saved skills (or, to measure, its name and first skill)."""
    lay.para(career["career"], "F2", 9.6, GREEN, after=2, keep=30)
    for it in career["items"][:1] if first_only else career["items"]:
        _plan_item(lay, it)


def _plan_item(lay, it):
    """One saved skill: tick box, name and status, its practice task, and its checked link if any."""
    status = "Practice task done" if it["done"] else "To do"
    rows, h1, lead1 = lay.lines(it["name"], "F2", 9.4, W - 120)
    rows2, h2, lead2 = lay.lines("Practice task: " + it["activity"], "F1", 8.6, W - 18)
    link = it["link"]
    h3 = 2 * 11.5 if link else 0
    lay.need(h1 + h2 + h3 + 8)
    box_y = lay.y - lead1 + 1
    lay.page.rect(M, box_y, 8, 8, stroke=GREEN, width=0.9, fill="#ffffff")
    if it["done"]:
        lay.page.line(M + 1.6, box_y + 4.2, M + 3.4, box_y + 2, GREEN, 1.3)
        lay.page.line(M + 3.4, box_y + 2, M + 6.8, box_y + 6.6, GREEN, 1.3)
    for i, r in enumerate(rows):
        lay.y -= lead1
        lay.page.text(M + 18, lay.y + lead1 * 0.24, r, "F2", 9.4, INK)
        if i == 0:
            lay._right(lay.y + lead1 * 0.24, status, "F2" if it["done"] else "F1", 8.4, GREEN if it["done"] else SUB)
    for r in rows2:
        lay.y -= lead2
        lay.page.text(M + 18, lay.y + lead2 * 0.24, r, "F1", 8.6, INK)
    if link:
        label = f"Free resource: {link['title']}"
        lay.y -= 11.5
        lay.page.text(M + 18, lay.y + 2.6, label, "F2", 8.6, GREEN)
        w = pdf.text_width(label, "F2", 8.6)
        lay.page.line(M + 18, lay.y + 1.4, M + 18 + w, lay.y + 1.4, GREEN, 0.5)
        lay.page.link(M + 16, lay.y, M + 20 + w, lay.y + 11, link["url"])
        lay.y -= 11.5
        lay.page.text(M + 18, lay.y + 2.6, link["url"], "F1", 7.8, SUB)
        lay.page.link(M + 16, lay.y, M + 20 + pdf.text_width(link["url"], "F1", 7.8), lay.y + 10, link["url"])
    lay.y -= 7


def _notes(lay, data):
    notes = _note_texts(data)

    def head(probe):
        probe.heading("How to read this report")
        _note(probe, notes[0])
    lay.keep(height_of(head))
    lay.heading("How to read this report")
    for note in notes:
        _note(lay, note)


def _note_texts(data):
    return [
        f"Role fit comes from a model trained on {data['ads']:,} IT job ads ({data['period']}). It compares the 7 broad "
        "IT roles for your skills; the three need not add up to 100. It is not your chance of being hired.",
        f"Demand and the 2027 projections are shares of IT job ads in Luxembourg. Projections use the {data['method']} "
        f"method with an {data['range']} prediction interval (the likely range). In historical tests "
        f"({data['coverage_years']}), {data['coverage']:.0f}% of actual values fell within such intervals. 2027 has not "
        "been observed yet.",
        "The job ads are from Luxembourg: demand in Malaysia can differ. The Malaysian job group (MASCO 2020) is a name "
        "to look up, not demand data.",
        "Skills to learn are ranked by how often the career's recent ads ask for them, weighted a little by market "
        "demand; skills with exactly the same score are marked tied. Saved skills and practice tasks are your own "
        "choices; marking a task done changes no result.",
        "Privacy: this report was made in memory from your session's results. It holds no resume text, file name or "
        "contact details, and the file stays on your device.",
    ]


def _note(lay, note):
    rows, h, lead = lay.lines(note, "F1", 8.6, W - 14)
    lay.need(h + 4)
    lay.page.rect(M + 1, lay.y - lead + lead * 0.24 + 2, 3.2, 3.2, fill=GREEN)
    for r in rows:
        lay.y -= lead
        lay.page.text(M + 12, lay.y + lead * 0.24, r, "F1", 8.6, INK)
    lay.y -= 4


def build(data):
    """The report's PDF bytes (A4)."""
    doc = pdf.Document(title=TITLE)
    doc.add_image("Logo", LOGO.read_bytes())
    lay = Layout(doc)
    _title(lay, data)
    _glance(lay, data)
    _skills(lay, data)
    _careers(lay, data)
    _target(lay, data)
    _priorities(lay, data)
    _plan(lay, data)
    _notes(lay, data)
    _footers(doc)
    return doc.bytes()


def plan_text(data):
    """The saved learning plan as plain text ("Copy my plan")."""
    out = [f"My Carevolve learning plan ({data['made']})"]
    for career in data["plan"]:
        out.append("")
        out.append(career["career"])
        for it in career["items"]:
            line = f"- {it['name']}{' (practice task done)' if it['done'] else ''}: {it['activity']}"
            if it["link"]:
                line += f" Free resource: {it['link']['title']}, {it['link']['url']}"
            out.append(line)
    if not data["plan"]:
        out.append("")
        out.append("No skills saved yet.")
    out.append("")
    out.append("Practice tasks and links are learning suggestions picked by hand for Carevolve, not results of its model.")
    return "\n".join(out)
