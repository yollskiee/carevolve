"""Fictional resumes for testing the resume import (Phase 10, RO3). No real person: names, e-mails (example.com),
phone numbers and institutions are made up, as the ERC4 exemption requires (no human participants).

The files are built here with the standard library (and pypdf, only to lock a PDF with a password), so the tests do
not need Word or a PDF printer, and the files carry no author or computer details:
    make_pdf(lines)           a text-based PDF (Helvetica text, like a resume saved as PDF)
    make_scanned_pdf()        a PDF that is only a picture, with no text (like a scanned page)
    make_locked_pdf(lines)    a PDF that needs a password to open
    make_docx(blocks)         a Word .docx file: paragraphs, tables (one cell per line) and text boxes
Run this file to write the sample resumes to tests/fixtures/resumes/, for trying the feature in the browser:
    .venv/bin/python tests/resume_fixtures.py
"""
import io
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "tests" / "fixtures" / "resumes"

# A data science student. In the resume: clear skills, a wish to learn, interests, a degree title, a company name,
# "I excel at", Malay (not among the app's skills), contact details and a referee (never read).
DATA_STUDENT = [
    "Aina Sofea  (fictional sample resume for testing Carevolve)",
    "aina.sample@example.com | +60 12-000 0000 | github.com/aina-sample",
    "PROFILE",
    "Final-year data science student. Interested in learning Docker and cloud computing.",
    "EDUCATION",
    "Bachelor of Science (Hons) Data Science, Universiti Contoh (fictional), 2023-2027. CGPA 3.62",
    "Relevant coursework: Statistics, Machine Learning, Database Systems, Data Mining",
    "SKILLS",
    "Programming: Python, R, SQL",
    "Tools: Power BI, Excel, Git",
    "Soft skills: Teamwork, Communication, Time management",
    "PROJECTS",
    "Student dropout dashboard - Built a dashboard using SQL and Power BI to track attendance.",
    "Course recommender - Cleaned survey data in Python (pandas) and trained a machine learning model.",
    "EXPERIENCE",
    "Data Intern, Contoh Analytics Sdn Bhd (fictional), 2025",
    "• Analysed sales data in Excel and presented the findings to the team.",
    "• I excel at explaining numbers to colleagues outside IT.",
    "LANGUAGES",
    "English (fluent), Malay (native)",
    "INTERESTS",
    "Photography, deep learning",
    "REFERENCES",
    "Dr. Contoh Referee, Universiti Contoh, +60 3-0000 0000",
]
DATA_CLEAR = {"Python (computer programming)", "R", "SQL", "statistics", "machine learning", "use databases",
              "data mining", "business intelligence", "use spreadsheets software",
              "tools for software configuration management", "work in teams", "communication", "manage time", "English"}
DATA_CHECK = {"manage ICT virtualisation environments": "learn", "cloud technologies": "learn",
              "deep learning": "interest"}

# A network student, with the skills in a table, the same skills written twice in different ways, and ambiguous words.
NETWORK_STUDENT = [
    "Hakim Rahman  (fictional sample resume for testing Carevolve)",
    "hakim.sample@example.com",
    "CAREER OBJECTIVE",
    "Network technology student. Keen to learn Python for network automation.",
    [["Skills", "Details"],
     ["Networking", "CCNA, routing and switching, TCP/IP, LAN"],
     ["Operating systems", "Linux, Windows Server, linux"],
     ["Security", "Cyber security, firewalls, penetration testing"],
     ["Office", "Microsoft Office, MS Excel, PowerPoint"],
     ["Soft skills", "Problem-solving, teamwork, team work"]],
    "EDUCATION",
    "Diploma in Computer Networking, Politeknik Contoh (fictional)",
    "EXPERIENCE",
    "IT Support Intern, Contoh Telecom Sdn Bhd (fictional)",
    "• Troubleshot network issues and installed software on 40 PCs.",
    "• Swift response to helpdesk tickets.",
    "• Organised a networking event for students.",
    "LANGUAGES",
    "English, Bahasa Melayu",
]
NETWORK_CLEAR = {"ICT networking hardware", "Cisco", "ICT communications protocols", "operating systems",
                 "cyber security", "penetration testing tool", "use microsoft office", "use spreadsheets software",
                 "use presentation software", "solve problems", "work in teams", "troubleshoot", "install software",
                 "build networks", "demonstrate willingness to learn", "English"}   # "Keen to learn": a soft skill
NETWORK_CHECK = {"Python (computer programming)": "learn", "Swift (computer programming)": "unclear"}

# A school leaver whose resume names none of the app's 436 skills (the card then says so, and adds nothing).
NO_SKILLS_STUDENT = [
    "Sara Contoh  (fictional sample resume for testing Carevolve)",
    "sara.sample@example.com",
    "EDUCATION",
    "Sijil Pelajaran Malaysia (SPM), Sekolah Menengah Contoh (fictional), 2025",
    "ACTIVITIES",
    "Hiking club member. Volunteer at an animal shelter (fictional) on weekends.",
    "INTERESTS",
    "Cooking, photography, reading novels",
]


# ---------------------------------------------------------------- PDF
def _pdf(objects):
    """A PDF file from its objects (bytes, numbered from 1; object 1 is the catalogue)."""
    out = io.BytesIO()
    out.write(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = []
    for n, body in enumerate(objects, start=1):
        offsets.append(out.tell())
        out.write(b"%d 0 obj\n" % n + body + b"\nendobj\n")
    xref = out.tell()
    out.write(b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1))
    for off in offsets:
        out.write(b"%010d 00000 n \n" % off)
    out.write(b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, xref))
    return out.getvalue()


def _stream(data, extra=b""):
    return b"<< /Length %d %s>>\nstream\n" % (len(data), extra) + data + b"\nendstream"


def make_pdf(lines, per_page=46):
    """A text-based PDF: each line of text on a line of an A4 page, in Helvetica (Windows-1252 letters, so é and •)."""
    def esc(s):
        return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    flat = []
    for item in lines:
        flat.extend(" | ".join(row) for row in item) if isinstance(item, list) else flat.append(item)
    pages = [flat[i:i + per_page] for i in range(0, len(flat), per_page)] or [[]]
    objects = [b"<< /Type /Catalog /Pages 2 0 R >>", b"",
               b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"]
    kids = []
    for page in pages:
        text = "BT /F1 11 Tf 15 TL 56 790 Td " + " ".join(f"({esc(line)}) Tj T*" for line in page) + " ET"
        objects.append(_stream(text.encode("cp1252")))
        objects.append(b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R >> >> "
                       b"/Contents %d 0 R >>" % (len(objects)))
        kids.append(len(objects))
    objects[1] = b"<< /Type /Pages /Kids [%s] /Count %d >>" % (b" ".join(b"%d 0 R" % k for k in kids), len(kids))
    return _pdf(objects)


def make_scanned_pdf():
    """A PDF page that is only a picture (grey stripes, standing in for a scanned resume): no text to read."""
    w, h = 60, 80
    pixels = bytes((200 if (y // 4) % 2 else 90) for y in range(h) for _ in range(w))
    image = _stream(pixels, b"/Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace /DeviceGray "
                            b"/BitsPerComponent 8 " % (w, h))
    content = _stream(b"q 480 0 0 680 56 80 cm /Im1 Do Q")
    return _pdf([b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [5 0 R] /Count 1 >>", image, content,
                 b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /XObject << /Im1 3 0 R >> >> "
                 b"/Contents 4 0 R >>"])


def make_locked_pdf(lines, password="secret"):
    """A text PDF that needs a password to open (RC4, which pypdf handles without other packages)."""
    from pypdf import PdfReader, PdfWriter
    writer = PdfWriter(clone_from=PdfReader(io.BytesIO(make_pdf(lines))))
    writer.encrypt(user_password=password, owner_password=password + "-owner", algorithm="RC4-128")
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


# ---------------------------------------------------------------- Word
_NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
       'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
       'xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape" '
       'xmlns:v="urn:schemas-microsoft-com:vml" mc:Ignorable="wps"')


def _p(text):
    runs = text.split("\t")
    body = '<w:r><w:tab/></w:r>'.join(f'<w:r><w:t xml:space="preserve">{escape(r)}</w:t></w:r>' for r in runs)
    return f"<w:p>{body}</w:p>"


def _table(rows):
    cells = "".join("<w:tr>" + "".join(f"<w:tc>{_p(c)}</w:tc>" for c in row) + "</w:tr>" for row in rows)
    return f"<w:tbl>{cells}</w:tbl>"


def _text_box(lines):
    """A text box as Word writes it: once for new versions of Word (mc:Choice) and again for old ones (mc:Fallback)."""
    inner = "".join(_p(line) for line in lines)
    return ('<w:p><w:r><mc:AlternateContent><mc:Choice Requires="wps"><w:drawing><wps:txbx><w:txbxContent>'
            f'{inner}</w:txbxContent></wps:txbx></w:drawing></mc:Choice><mc:Fallback><w:pict><v:textbox>'
            f'<w:txbxContent>{inner}</w:txbxContent></v:textbox></w:pict></mc:Fallback></mc:AlternateContent></w:r></w:p>')


def make_docx(blocks):
    """A .docx file. Each block: a paragraph (text), a table (a list of rows), or {"box": [lines]} for a text box."""
    body = []
    for b in blocks:
        if isinstance(b, dict):
            body.append(_text_box(b["box"]))
        elif isinstance(b, list):
            body.append(_table(b))
        else:
            body.append(_p(b))
    document = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {_NS}><w:body>{"".join(body)}'
                '<w:sectPr/></w:body></w:document>')
    types = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/'
             'package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-'
             'package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override '
             'PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.'
             'wordprocessingml.document.main+xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats'
            '.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/'
            'officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, text in (("[Content_Types].xml", types), ("_rels/.rels", rels), ("word/document.xml", document)):
            info = zipfile.ZipInfo(name, date_time=(2026, 12, 12, 0, 0, 0))      # fixed date: the same bytes every run
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, text)
    return out.getvalue()


# The fictional resume of the master prompt (15 Dec 2026), as the brief gives it: checked as pasted text, as a
# text-based PDF and as a Word .docx (tests/test_improvements.py, and in the browser).
FICTIONAL = [
    "Final-year Information Systems student",
    "Skills: Python, SQL, Microsoft Excel, Power BI, Tableau, MySQL, Git, JavaScript.",
    "Project: Built a sales dashboard in Power BI using SQL and Excel.",
    "I have no experience with AWS or Kubernetes.",
]


def fictional_samples():
    """The brief's fictional resume as files (written to tests/fixtures/resumes/ with the other samples)."""
    return {"fictional_resume.pdf": make_pdf(FICTIONAL), "fictional_resume.docx": make_docx(FICTIONAL)}


def samples():
    """The sample resumes written to tests/fixtures/resumes/ (file name -> bytes), used by the manual checklist."""
    return {
        "data_student.pdf": make_pdf(DATA_STUDENT),
        "data_student.docx": make_docx(DATA_STUDENT),
        "network_student_table.docx": make_docx(NETWORK_STUDENT),
        "no_skills_resume.docx": make_docx(NO_SKILLS_STUDENT),
        "scanned_resume.pdf": make_scanned_pdf(),
        "password_resume.pdf": make_locked_pdf(DATA_STUDENT),
        "damaged_resume.pdf": make_pdf(DATA_STUDENT)[:300],
        "old_format_resume.doc": b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + bytes(504),
        "plain_text_resume.txt": "\n".join(DATA_STUDENT).encode("utf-8"),     # a format the upload box refuses
    }


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    files = {**samples(), **fictional_samples()}
    for name, data in files.items():
        (OUT / name).write_bytes(data)
    print(f"Wrote {len(files)} fictional resumes to {OUT.relative_to(ROOT)}")
