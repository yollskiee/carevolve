"""A small PDF writer for the career report (15 Dec 2026, master prompt improvement 3; RO3).

The project has no PDF library, and the report needs only text, filled boxes, lines, one picture (the logo) and links,
so this module writes the PDF itself (PDF 1.4, standard library plus Pillow, which Streamlit already needs). Text uses
the PDF viewer's built-in Helvetica fonts, so no font is embedded or fetched. Text is encoded as Windows-1252; the
width tables below are Adobe's published Helvetica metrics for those codes (copied from the AFM files that ship with
matplotlib), so lines can be wrapped to the page. Everything happens in memory: nothing is written to disk.

    doc = Document(title="...")
    page = doc.page()                       # an A4 page; coordinates in points from the bottom left
    page.text(48, 780, "Hello", "F2", 14, "#0c483b")
    page.link(48, 776, 120, 792, "https://example.org/")
    pdf = doc.bytes()
"""
import io
import zlib

PAGE_W, PAGE_H = 595.28, 841.89          # A4 in points

# widths of the codes 32-255 in 1/1000 of the font size (Windows-1252; the 5 undefined codes 0; the few codes the
# AFM files lack, such as the euro sign and the soft hyphen, take Helvetica's usual widths)
_REGULAR = [
    278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278, 556, 556, 556, 556, 556, 556,
    556, 556, 556, 556, 278, 278, 584, 584, 584, 556, 1015, 667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667,
    556, 833, 722, 778, 667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 278, 278, 278, 469, 556, 333, 556,
    556, 500, 556, 556, 278, 556, 556, 222, 222, 500, 222, 833, 556, 556, 556, 556, 333, 500, 278, 556, 500, 722,
    500, 500, 500, 334, 260, 334, 584, 0, 556, 0, 222, 556, 333, 1000, 556, 556, 333, 1000, 667, 333, 1000, 0, 611,
    0, 0, 222, 222, 333, 333, 350, 556, 1000, 333, 1000, 500, 333, 944, 0, 500, 667, 278, 333, 556, 556, 556, 556,
    260, 556, 333, 737, 370, 556, 584, 333, 737, 333, 400, 584, 333, 333, 333, 556, 537, 278, 333, 333, 365, 556,
    834, 834, 834, 611, 667, 667, 667, 667, 667, 667, 1000, 722, 667, 667, 667, 667, 278, 278, 278, 278, 722, 722,
    778, 778, 778, 778, 778, 584, 778, 722, 722, 722, 722, 667, 667, 611, 556, 556, 556, 556, 556, 556, 889, 500,
    556, 556, 556, 556, 278, 278, 278, 278, 556, 556, 556, 556, 556, 556, 556, 584, 611, 556, 556, 556, 556, 500,
    556, 500
]
_BOLD = [
    278, 333, 474, 556, 556, 889, 722, 238, 333, 333, 389, 584, 278, 333, 278, 278, 556, 556, 556, 556, 556, 556,
    556, 556, 556, 556, 333, 333, 584, 584, 584, 611, 975, 722, 722, 722, 722, 667, 611, 778, 722, 278, 556, 722,
    611, 833, 722, 778, 667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 333, 278, 333, 584, 556, 333, 556,
    611, 556, 611, 556, 333, 611, 611, 278, 278, 556, 278, 889, 611, 611, 611, 611, 389, 556, 333, 611, 556, 778,
    556, 556, 500, 389, 280, 389, 584, 0, 556, 0, 278, 556, 500, 1000, 556, 556, 333, 1000, 667, 333, 1000, 0, 611,
    0, 0, 278, 278, 500, 500, 350, 556, 1000, 333, 1000, 556, 333, 944, 0, 500, 667, 278, 333, 556, 556, 556, 556,
    280, 556, 333, 737, 370, 556, 584, 333, 737, 333, 400, 584, 333, 333, 333, 611, 556, 278, 333, 333, 365, 556,
    834, 834, 834, 611, 722, 722, 722, 722, 722, 722, 1000, 722, 667, 667, 667, 667, 278, 278, 278, 278, 722, 722,
    778, 778, 778, 778, 778, 584, 778, 722, 722, 722, 722, 667, 667, 611, 556, 556, 556, 556, 556, 556, 889, 556,
    556, 556, 556, 556, 278, 278, 278, 278, 611, 611, 611, 611, 611, 611, 611, 584, 611, 611, 611, 611, 611, 556,
    611, 556
]
# the three fonts the report uses: name in the PDF, widths (Helvetica-Oblique has Helvetica's widths)
FONTS = {"F1": ("Helvetica", _REGULAR), "F2": ("Helvetica-Bold", _BOLD), "F3": ("Helvetica-Oblique", _REGULAR)}

# characters the built-in fonts do not have, in plain text
_PLAIN = {"\u2192": "->", "\u2190": "<-", "\u2605": "*", "\u2713": "v", "\u2265": ">=", "\u2264": "<=",
          "\u2212": "-", "\u00a0": " ", "\u2009": " ", "\u202f": " ", "\u2011": "-"}


def encode(text):
    """Text as the fonts' bytes (Windows-1252); anything else becomes '?'."""
    text = str(text)
    for k, v in _PLAIN.items():
        text = text.replace(k, v)
    return text.encode("cp1252", errors="replace")


def text_width(text, font, size):
    widths = FONTS[font][1]
    return sum(widths[b - 32] if 32 <= b <= 255 else 556 for b in encode(text)) * size / 1000


def wrap(text, font, size, width):
    """Lines of at most `width` points (a word longer than a line is cut)."""
    lines, line = [], ""
    for word in str(text).split():
        trial = f"{line} {word}" if line else word
        if text_width(trial, font, size) <= width:
            line = trial
            continue
        if line:
            lines.append(line)
        while text_width(word, font, size) > width and len(word) > 1:
            cut = len(word) - 1
            while cut > 1 and text_width(word[:cut], font, size) > width:
                cut -= 1
            lines.append(word[:cut])
            word = word[cut:]
        line = word
    if line:
        lines.append(line)
    return lines or [""]


def rgb(colour):
    """'#087356' -> '0.031 0.451 0.337'."""
    c = colour.lstrip("#")
    return " ".join(f"{int(c[i:i + 2], 16) / 255:.3f}" for i in (0, 2, 4))


def _num(x):
    return f"{x:.2f}".rstrip("0").rstrip(".")


def _literal(text):
    """A PDF literal string (for the document's title and the links' addresses)."""
    b = encode(text)
    return "(" + b.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)").decode("latin-1") + ")"


class Page:
    def __init__(self):
        self.ops, self.links = [], []

    def text(self, x, y, text, font="F1", size=10, colour="#102f29"):
        """One line of text, its baseline at y."""
        self.ops.append(f"BT /{font} {_num(size)} Tf {rgb(colour)} rg {_num(x)} {_num(y)} Td <{encode(text).hex()}> Tj ET")

    def rect(self, x, y, w, h, fill=None, stroke=None, width=0.8, radius=0):
        path = self._round(x, y, w, h, radius) if radius else f"{_num(x)} {_num(y)} {_num(w)} {_num(h)} re"
        paint = "B" if fill and stroke else ("f" if fill else "S")
        style = (f"{rgb(fill)} rg " if fill else "") + (f"{rgb(stroke)} RG {_num(width)} w " if stroke else "")
        self.ops.append(f"q {style}{path} {paint} Q")

    def line(self, x0, y0, x1, y1, colour="#d3e2d7", width=0.8, dash=None):
        d = f"[{' '.join(_num(v) for v in dash)}] 0 d " if dash else ""
        self.ops.append(f"q {rgb(colour)} RG {_num(width)} w {d}{_num(x0)} {_num(y0)} m {_num(x1)} {_num(y1)} l S Q")

    def image(self, name, x, y, w, h):
        self.ops.append(f"q {_num(w)} 0 0 {_num(h)} {_num(x)} {_num(y)} cm /{name} Do Q")

    def link(self, x0, y0, x1, y1, url):
        self.links.append((x0, y0, x1, y1, url))

    @staticmethod
    def _round(x, y, w, h, r):
        r = min(r, w / 2, h / 2)
        k = r * 0.5523                       # control points of a quarter circle
        p = [f"{_num(x + r)} {_num(y)} m", f"{_num(x + w - r)} {_num(y)} l",
             f"{_num(x + w - r + k)} {_num(y)} {_num(x + w)} {_num(y + r - k)} {_num(x + w)} {_num(y + r)} c",
             f"{_num(x + w)} {_num(y + h - r)} l",
             f"{_num(x + w)} {_num(y + h - r + k)} {_num(x + w - r + k)} {_num(y + h)} {_num(x + w - r)} {_num(y + h)} c",
             f"{_num(x + r)} {_num(y + h)} l",
             f"{_num(x + r - k)} {_num(y + h)} {_num(x)} {_num(y + h - r + k)} {_num(x)} {_num(y + h - r)} c",
             f"{_num(x)} {_num(y + r)} l",
             f"{_num(x)} {_num(y + r - k)} {_num(x + r - k)} {_num(y)} {_num(x + r)} {_num(y)} c", "h"]
        return " ".join(p)


class Document:
    def __init__(self, title=""):
        self.title, self.pages, self.images = title, [], {}

    def page(self):
        p = Page()
        self.pages.append(p)
        return p

    def add_image(self, name, png_bytes):
        """A picture (PNG, with transparency) the pages can draw by name; returns its (width, height) in pixels."""
        from PIL import Image
        im = Image.open(io.BytesIO(png_bytes)).convert("RGBA")
        self.images[name] = (im.size, zlib.compress(im.convert("RGB").tobytes(), 9),
                             zlib.compress(im.getchannel("A").tobytes(), 9))
        return im.size

    def bytes(self):
        objs = []

        def add(body):
            objs.append(body)
            return len(objs)

        def stream(head, data):
            return (f"<< {head} /Length {len(data)} >>\nstream\n").encode("latin-1") + data + b"\nendstream"

        fonts = {k: add(f"<< /Type /Font /Subtype /Type1 /BaseFont /{name} /Encoding /WinAnsiEncoding >>".encode())
                 for k, (name, _) in FONTS.items()}
        images = {}
        for name, ((w, h), colour, alpha) in self.images.items():
            mask = add(stream(f"/Type /XObject /Subtype /Image /Width {w} /Height {h} /ColorSpace /DeviceGray "
                              "/BitsPerComponent 8 /Filter /FlateDecode", alpha))
            images[name] = add(stream(f"/Type /XObject /Subtype /Image /Width {w} /Height {h} /ColorSpace /DeviceRGB "
                                      f"/BitsPerComponent 8 /Filter /FlateDecode /SMask {mask} 0 R", colour))
        pages_id = add(b"")                  # filled in below, once the pages are known
        font_res = " ".join(f"/{k} {v} 0 R" for k, v in fonts.items())
        image_res = (" /XObject << " + " ".join(f"/{k} {v} 0 R" for k, v in images.items()) + " >>") if images else ""
        kids = []
        for p in self.pages:
            content = add(stream("/Filter /FlateDecode", zlib.compress("\n".join(p.ops).encode("latin-1"), 9)))
            annots = [add(f"<< /Type /Annot /Subtype /Link /Rect [{_num(x0)} {_num(y0)} {_num(x1)} {_num(y1)}] "
                          f"/Border [0 0 0] /A << /S /URI /URI {_literal(url)} >> >>".encode("latin-1"))
                      for x0, y0, x1, y1, url in p.links]
            extra = f" /Annots [{' '.join(f'{a} 0 R' for a in annots)}]" if annots else ""
            kids.append(add(f"<< /Type /Page /Parent {pages_id} 0 R /MediaBox [0 0 {_num(PAGE_W)} {_num(PAGE_H)}] "
                            f"/Resources << /Font << {font_res} >>{image_res} >> /Contents {content} 0 R{extra} >>"
                            .encode("latin-1")))
        objs[pages_id - 1] = f"<< /Type /Pages /Kids [{' '.join(f'{k} 0 R' for k in kids)}] /Count {len(kids)} >>".encode()
        catalog = add(f"<< /Type /Catalog /Pages {pages_id} 0 R >>".encode())
        info = add(f"<< /Title {_literal(self.title)} /Creator (Carevolve) /Producer (Carevolve) >>".encode("latin-1"))

        out = io.BytesIO()
        out.write(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets = []
        for i, body in enumerate(objs, start=1):
            offsets.append(out.tell())
            out.write(f"{i} 0 obj\n".encode() + body + b"\nendobj\n")
        xref = out.tell()
        out.write(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode())
        for off in offsets:
            out.write(f"{off:010d} 00000 n \n".encode())
        out.write(f"trailer\n<< /Size {len(objs) + 1} /Root {catalog} 0 R /Info {info} 0 R >>\nstartxref\n{xref}\n%%EOF\n"
                  .encode())
        return out.getvalue()
