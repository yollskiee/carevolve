"""Read a resume (PDF, .docx or pasted text) in memory and remove contact details."""
import io
import logging
import re
import unicodedata
import zipfile
from xml.etree import ElementTree as ET

# pypdf reports problems in a file through logging; its messages could quote parts of the file, so keep them out of
# the app's logs.
logging.getLogger("pypdf").setLevel(logging.CRITICAL)

MAX_BYTES = 10 * 1024 * 1024        # the largest file read (also server.maxUploadSize in .streamlit/config.toml)

MAX_PAGES = 10                      # a resume has 1-3 pages; only the first 10 pages of a longer PDF are read

MAX_PART_BYTES = 20 * 1024 * 1024   # a .docx part larger than this when unpacked is refused (protects against zip bombs)

MIN_TEXT_CHARS = 30                 # a PDF with fewer letters than this has no text layer: a scanned picture


class ResumeError(Exception):
    """A resume that cannot be read. kind: empty, too_large, unsupported, doc, protected, no_text, unreadable,
    no_pdf_reader (the app turns it into a message)."""

    def __init__(self, kind):
        super().__init__(kind)
        self.kind = kind

# ---------------------------------------------------------------- reading the file
PDF_MAGIC = b"%PDF-"

ZIP_MAGIC = b"PK\x03\x04"

OLE_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"     # old Word .doc files, and password-protected .docx files

_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"   # XML namespace names, not web addresses

_MC_FALLBACK = "{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback"


def read_resume(name, data):
    """{"lines": [...], "source": "pdf" or "docx", "truncated": bool} from a file's bytes, read in memory.

    The file type is told by its content, not its name; the name only words the message for a file that is neither.
    Raises ResumeError when the file cannot be read.
    """
    if not data:
        raise ResumeError("empty")
    if len(data) > MAX_BYTES:
        raise ResumeError("too_large")
    if PDF_MAGIC in data[:1024]:
        return _read_pdf(data)
    if data.startswith(ZIP_MAGIC):
        return _read_docx(data)
    if data.startswith(OLE_MAGIC):
        raise ResumeError("doc")
    if str(name or "").lower().endswith((".pdf", ".docx")):
        raise ResumeError("unreadable")              # named like a resume file, but its content is something else
    raise ResumeError("unsupported")


def text_lines(text):
    """The same result for text the student pasted."""
    return {"lines": _clean_lines(str(text or "").splitlines()), "source": "text", "truncated": False}


def _read_pdf(data):
    try:
        from pypdf import PdfReader
    except ImportError:
        raise ResumeError("no_pdf_reader") from None
    try:
        reader = PdfReader(io.BytesIO(data), strict=False)
        if reader.is_encrypted:
            try:
                opened = reader.decrypt("")       # some PDFs are encrypted only to set permissions, with no password
            except Exception:
                opened = 0
            if not opened:
                raise ResumeError("protected")
        n = len(reader.pages)
        texts = [reader.pages[i].extract_text() or "" for i in range(min(n, MAX_PAGES))]
    except ResumeError:
        raise
    except Exception:
        raise ResumeError("unreadable") from None
    text = "\n".join(texts)
    if sum(ch.isalnum() for ch in text) < MIN_TEXT_CHARS:
        raise ResumeError("no_text")
    return {"lines": _clean_lines(_join_broken_words(text.splitlines())), "source": "pdf", "truncated": n > MAX_PAGES}


def _join_broken_words(lines):
    """A PDF line that ends in a hyphen and a next line that starts in lower case are one word: 'pro-' + 'gramming'."""
    out = []
    for line in lines:
        line = line.rstrip()
        if out and out[-1].endswith("-") and line[:1].islower() and not out[-1].endswith(" -"):
            out[-1] = out[-1][:-1] + line
        else:
            out.append(line)
    return out


def _read_docx(data):
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
        names = set(z.namelist())
    except Exception:
        raise ResumeError("unreadable") from None
    if "word/document.xml" not in names:
        raise ResumeError("unsupported")          # another kind of zip file: .xlsx, .pptx, .odt, .pages ...
    parts = sorted(n for n in names if re.fullmatch(r"word/header\d*\.xml", n)) + ["word/document.xml"] + \
        sorted(n for n in names if re.fullmatch(r"word/footer\d*\.xml", n))
    lines = []
    for part in parts:
        if z.getinfo(part).file_size > MAX_PART_BYTES:
            raise ResumeError("too_large")
        try:
            xml = z.read(part)
        except RuntimeError:                      # a zip-level password
            raise ResumeError("protected") from None
        except Exception:
            raise ResumeError("unreadable") from None
        if b"<!DOCTYPE" in xml or b"<!ENTITY" in xml:   # Word never writes these; refuse rather than expand entities
            raise ResumeError("unreadable")
        try:
            root = ET.fromstring(xml)
        except ET.ParseError:
            raise ResumeError("unreadable") from None
        out = []
        _walk_docx(root, out, [])
        lines.extend(out)
    return {"lines": _clean_lines(lines), "source": "docx", "truncated": False}


def _walk_docx(el, out, buf):
    """Paragraphs in document order, one line each: table cells and text boxes give lines of their own."""
    for child in el:
        tag = child.tag
        if tag == _MC_FALLBACK:                   # the same text box again, for old versions of Word
            continue
        if tag == _W + "p":
            inner = []
            _walk_docx(child, out, inner)
            out.append("".join(inner))
        elif tag == _W + "t":
            buf.append(child.text or "")
        elif tag in (_W + "tab", _W + "ptab"):
            buf.append("   ")                     # a tab separates like a column gap
        elif tag in (_W + "br", _W + "cr"):
            buf.append("\n")
        elif tag == _W + "noBreakHyphen":
            buf.append("-")
        else:
            _walk_docx(child, out, buf)

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")

_URL = re.compile(r"(?:https?://|www\.)\S+|\b[\w-]+(?:\.[\w-]+)*\.(?:com|my|org|io|dev|edu|gov|co|me|app|info|biz)\b(?:/\S*)?",
                  re.I)

_PHONE = re.compile(r"(?<!\w)\+?\d[\d\s().-]{7,}\d(?!\w)")

_YEARS = re.compile(r"(?:19|20)\d\d\s*[-–/]\s*(?:19|20)\d\d")      # "2023-2027" is a date, not a phone number


def _clean_lines(raw):
    out = []
    for text in raw:
        for line in unicodedata.normalize("NFKC", str(text)).replace("\t", "   ").split("\n"):
            line = _PHONE.sub(lambda m: m.group() if _YEARS.fullmatch(m.group()) else " ",
                              _URL.sub(" ", _EMAIL.sub(" ", line)))
            if line.strip():
                out.append(line.rstrip())
    return out
