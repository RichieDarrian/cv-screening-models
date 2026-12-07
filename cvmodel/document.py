"""Read an uploaded CV (F1): PDF with pdfplumber, DOCX with python-docx (subbab 3.3.2).

Besides the text, the reader returns layout signals for the ATS readability check (rules d):
tables, images, two-column layout, text boxes, pages without text and unreadable characters.

Errors carry a code the dashboard turns into a message (black-box scenarios 3-5):
    format      not a .pdf or .docx file
    size        larger than 5 MB
    no_text     no readable text (for example a scanned PDF)
    corrupt     the file cannot be opened
"""
from __future__ import annotations

import io
import re
import zipfile
from dataclasses import dataclass, field

MAX_BYTES = 5 * 1024 * 1024
MIN_CHARS = 200          # same lower bound as the training data (subbab 3.3.2)
ALLOWED = (".pdf", ".docx")


class DocumentError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass
class ExtractedDocument:
    text: str
    kind: str                                   # "pdf" or "docx"
    layout: dict = field(default_factory=dict)  # signals for rules.check_ats


def _check(name: str, data: bytes) -> str:
    ext = ("." + name.rsplit(".", 1)[-1].lower()) if "." in name else ""
    if ext not in ALLOWED:
        raise DocumentError("format", "Unsupported file format. Please upload your CV as a PDF or DOCX file.")
    if len(data) > MAX_BYTES:
        mb = len(data) / 1024 / 1024
        raise DocumentError("size", f"The file is {mb:.1f} MB, which exceeds the 5 MB limit.")
    return ext[1:]


# ------------------------------------------------------------------ PDF
def _gutter(words: list[dict], width: float) -> float | None:
    """x position of an empty vertical gutter with text lines on both sides, or None (single column)."""
    if len(words) < 40:
        return None
    lines: dict[int, list[dict]] = {}
    for w in words:
        lines.setdefault(round(w["top"] / 3), []).append(w)
    if len(lines) < 10:
        return None
    best, best_cov = None, 1.0
    x = 0.25 * width
    while x <= 0.75 * width:
        cov = sum(any(w["x0"] <= x <= w["x1"] for w in ws) for ws in lines.values()) / len(lines)
        if cov < best_cov:
            best, best_cov = x, cov
        x += 4
    if best is None or best_cov > 0.05:
        return None
    both = sum(any(w["x1"] < best for w in ws) and any(w["x0"] > best for w in ws) for ws in lines.values())
    return best if both / len(lines) > 0.4 else None


def read_pdf(data: bytes) -> ExtractedDocument:
    import pdfplumber
    try:
        pdf = pdfplumber.open(io.BytesIO(data))
    except Exception as e:
        raise DocumentError("corrupt", "The PDF file could not be opened.") from e
    texts, tables, images, empty, two_col = [], 0, 0, 0, 0
    with pdf:
        for page in pdf.pages:
            words = page.extract_words()
            gutter = _gutter(words, page.width)
            if gutter is not None:
                two_col += 1
                # read each column separately so lines from both columns are not mixed
                parts = [page.crop((0, 0, gutter, page.height)).extract_text() or "",
                         page.crop((gutter, 0, page.width, page.height)).extract_text() or ""]
                t = "\n".join(parts)
            else:
                t = page.extract_text() or ""
            if len(t.strip()) < 20:
                empty += 1
            texts.append(t)
            tables += len(page.find_tables())
            images += len(page.images)
        n_pages = len(pdf.pages)
    text = "\n".join(texts)
    garbled = len(re.findall(r"\(cid:\d+\)", text))
    text = re.sub(r"\(cid:\d+\)", "", text)
    layout = {"pages": n_pages, "pages_without_text": empty, "tables": tables, "images": images,
              "two_column": two_col > 0, "text_boxes": 0,
              "garbled_ratio": garbled / max(1, len(text.split()))}
    return ExtractedDocument(text, "pdf", layout)


# ------------------------------------------------------------------ DOCX
def _docx_layout(data: bytes) -> dict:
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        xml = z.read("word/document.xml").decode("utf8", "ignore")
    cols = [int(n) for n in re.findall(r'<w:cols\b[^>]*w:num="(\d+)"', xml)]
    return {"two_column": any(n >= 2 for n in cols),
            "text_boxes": xml.count("<w:txbxContent"),
            "images": xml.count("<pic:pic") + xml.count("<v:imagedata")}


def read_docx(data: bytes) -> ExtractedDocument:
    import docx
    try:
        d = docx.Document(io.BytesIO(data))
        extra = _docx_layout(data)
    except Exception as e:
        raise DocumentError("corrupt", "The DOCX file could not be opened.") from e
    lines = [p.text for p in d.paragraphs]
    for t in d.tables:               # keep table text, the table itself is flagged for the ATS check
        for row in t.rows:
            cells = []
            for c in row.cells:
                if c.text.strip() and c.text not in cells:
                    cells.append(c.text.strip())
            if cells:
                lines.append(" | ".join(cells))
    text = "\n".join(lines)
    layout = {"pages": 1, "pages_without_text": 0, "tables": len(d.tables), "garbled_ratio": 0.0, **extra}
    return ExtractedDocument(text, "docx", layout)


def read_upload(name: str, data: bytes) -> ExtractedDocument:
    kind = _check(name, data)
    doc = read_pdf(data) if kind == "pdf" else read_docx(data)
    if len(doc.text.strip()) < MIN_CHARS:
        raise DocumentError("no_text", "The text of your CV could not be read. If the CV is a scan or an image, "
                                       "export it again from a word processor and upload it again.")
    return doc
