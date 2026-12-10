"""Black-box scenarios 1-5 and 10 at the level of the document reader."""
import os
import pytest

from cvmodel.document import DocumentError, read_upload
from cvmodel.rules import run_checks
from conftest import read


def test_valid_pdf(fixtures):                       # scenario 1
    doc = read_upload("cv_valid.pdf", read(fixtures, "cv_valid.pdf"))
    assert "Work Experience" in doc.text and doc.kind == "pdf"


def test_valid_docx(fixtures):                      # scenario 2
    doc = read_upload("cv_valid.docx", read(fixtures, "cv_valid.docx"))
    assert "Work Experience" in doc.text and doc.kind == "docx"


def test_other_format(fixtures):                    # scenario 3
    with pytest.raises(DocumentError) as e:
        read_upload("cv_notes.txt", read(fixtures, "cv_notes.txt"))
    assert e.value.code == "format"


def test_scanned_pdf(fixtures):                     # scenario 4
    with pytest.raises(DocumentError) as e:
        read_upload("cv_scanned.pdf", read(fixtures, "cv_scanned.pdf"))
    assert e.value.code == "no_text"


def test_too_large(fixtures):                       # scenario 5
    with pytest.raises(DocumentError) as e:
        read_upload("cv_large.pdf", read(fixtures, "cv_large.pdf"))
    assert e.value.code == "size"


@pytest.mark.parametrize("name,code", [("cv_two_column.pdf", "dua_kolom"), ("cv_table.docx", "tabel")])
def test_layout_warnings(fixtures, name, code):     # scenario 10
    doc = read_upload(name, read(fixtures, name))
    assert code in {i["kode"] for i in run_checks(doc.text, doc.layout).ats_issues}


def test_single_column_has_no_layout_warning(fixtures):
    doc = read_upload("cv_valid.pdf", read(fixtures, "cv_valid.pdf"))
    assert not doc.layout["two_column"] and doc.layout["tables"] == 0


def test_pdf_whose_page_does_not_start_at_origin(fixtures, tmp_path):
    """Slides exported to PDF can have a page box that does not start at (0, 0); reading must not crash."""
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import RectangleObject
    src = PdfReader(os.path.join(fixtures, "cv_two_column.pdf"))
    out = PdfWriter()
    for page in src.pages:
        x0, y0, x1, y1 = (float(v) for v in page.mediabox)
        page.mediabox = RectangleObject([x0 - 50, y0 - 30, x1 - 50, y1 - 30])
        page.cropbox = page.mediabox
        out.add_page(page)
    path = tmp_path / "shifted.pdf"
    out.write(str(path))
    doc = read_upload("slides.pdf", path.read_bytes())
    plain = read_upload("cv.pdf", read(fixtures, "cv_two_column.pdf"))
    assert doc.layout["two_column"]
    assert doc.text == plain.text


def test_size_and_format_are_checked_before_reading():
    from cvmodel.document import check_upload
    assert check_upload("cv.PDF", 1000) == "pdf"
    with pytest.raises(DocumentError) as e:
        check_upload("cv.docx", 6 * 1024 * 1024)
    assert e.value.code == "size"
    with pytest.raises(DocumentError) as e:
        check_upload("slides.pptx", 1000)
    assert e.value.code == "format"
