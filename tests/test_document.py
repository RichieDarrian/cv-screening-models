"""Black-box scenarios 1-5 and 10 at the level of the document reader."""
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
