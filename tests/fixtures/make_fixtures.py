"""Create the sample files for the black-box scenarios (Tabel 3.9) and the unit tests.

    py tests/fixtures/make_fixtures.py

Writes into tests/fixtures/: cv_valid.pdf, cv_valid.docx, cv_table.docx, cv_two_column.pdf, cv_scanned.pdf,
cv_large.pdf (> 5 MB), cv_notes.txt, and job_posting.txt. The CV is fictional.
"""
import io
import os

import numpy as np
from PIL import Image, ImageDraw
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

HERE = os.path.dirname(os.path.abspath(__file__))

CV = """Alex Morgan
Contact Information:
Email: alex.morgan@email.com | Phone: 0812-0000-0000

Professional Summary:
Data analyst with 2 years of experience in SQL, Python and dashboarding for retail and logistics teams.

Work Experience:
Data Analyst, PT Contoh Retail (2023-Present)
* Built weekly sales dashboards in Tableau used by 40 store managers
* Automated data cleaning in Python, cutting report preparation time by 30%
* Responsible for ad-hoc analysis requests from the marketing team
* Worked on customer segmentation with k-means clustering

Data Intern, PT Contoh Logistik (2022-2023)
* Cleaned shipment data and maintained SQL queries for the operations team
* Assisted senior analysts with monthly reporting

Education:
Bachelor of Computer Science, Universitas Contoh (2019-2023)

Skills:
SQL, Python, Pandas, Tableau, Excel, Statistics, Data Visualization

Certifications:
Google Data Analytics Certificate (2023)
"""

POSTING = """We are hiring a Data Analyst to join our analytics team. You will build dashboards in Power BI,
write complex SQL queries, run A/B testing, and communicate insights to stakeholders. Experience with
Python, data modeling, ETL pipelines and stakeholder management is required. Knowledge of Looker is a plus."""


def _pdf_text(c, lines, x=50, y0=800, size=10, lead=14):
    c.setFont("Helvetica", size)
    y = y0
    for line in lines:
        c.drawString(x, y, line)
        y -= lead
        if y < 50:
            c.showPage(); c.setFont("Helvetica", size); y = y0


def valid_pdf(path):
    c = canvas.Canvas(path, pagesize=A4)
    _pdf_text(c, CV.splitlines())
    c.save()


def two_column_pdf(path):
    c = canvas.Canvas(path, pagesize=A4)
    left = CV.split("Work Experience:")[0].splitlines() + ["", "Skills:", "SQL, Python, Pandas", "Tableau, Excel",
                                                           "Statistics", "", "Certifications:", "Google Data Analytics"]
    right = ("Work Experience:" + CV.split("Work Experience:")[1].split("Skills:")[0]).splitlines()
    wrap = lambda ls, n: [l[i:i + n] for l in ls for i in range(0, max(len(l), 1), n)]
    _pdf_text(c, wrap(left, 38), x=40, size=9, lead=13)
    _pdf_text(c, wrap(right, 48), x=310, size=9, lead=13)
    c.save()


def scanned_pdf(path):
    img = Image.new("L", (1240, 1754), 255)
    d = ImageDraw.Draw(img)
    for i, line in enumerate(CV.splitlines()):
        d.text((80, 80 + i * 30), line, fill=0)
    buf = io.BytesIO(); img.save(buf, format="PNG"); buf.seek(0)
    c = canvas.Canvas(path, pagesize=A4)
    c.drawImage(ImageReader(buf), 0, 0, width=A4[0], height=A4[1])
    c.save()


def large_pdf(path):
    rng = np.random.default_rng(0)
    noise = Image.fromarray(rng.integers(0, 255, (1800, 1800, 3), dtype=np.uint8))
    buf = io.BytesIO(); noise.save(buf, format="PNG"); buf.seek(0)
    c = canvas.Canvas(path, pagesize=A4)
    _pdf_text(c, CV.splitlines())
    c.showPage()
    c.drawImage(ImageReader(buf), 0, 0, width=A4[0], height=A4[1])
    c.save()


def valid_docx(path, with_table=False):
    import docx
    d = docx.Document()
    lines = CV.splitlines()
    if with_table:
        cut = lines.index("Skills:")
        for l in lines[:cut]:
            d.add_paragraph(l)
        t = d.add_table(rows=2, cols=2)
        t.cell(0, 0).text, t.cell(0, 1).text = "Skills", "SQL, Python, Pandas, Tableau"
        t.cell(1, 0).text, t.cell(1, 1).text = "Certifications", "Google Data Analytics Certificate (2023)"
    else:
        for l in lines:
            d.add_paragraph(l)
    d.save(path)


if __name__ == "__main__":
    valid_pdf(os.path.join(HERE, "cv_valid.pdf"))
    two_column_pdf(os.path.join(HERE, "cv_two_column.pdf"))
    scanned_pdf(os.path.join(HERE, "cv_scanned.pdf"))
    large_pdf(os.path.join(HERE, "cv_large.pdf"))
    valid_docx(os.path.join(HERE, "cv_valid.docx"))
    valid_docx(os.path.join(HERE, "cv_table.docx"), with_table=True)
    open(os.path.join(HERE, "cv_notes.txt"), "w", encoding="utf-8").write(CV)
    open(os.path.join(HERE, "job_posting.txt"), "w", encoding="utf-8").write(POSTING)
    for f in sorted(os.listdir(HERE)):
        if not f.endswith(".py"):
            print(f"{f:<20} {os.path.getsize(os.path.join(HERE, f)) / 1024:>8.1f} KB")
