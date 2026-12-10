"""Manual review of words that reached the industry-standard lists (Kelompok 9, Nov 2026).

The model keeps every word as a feature. These words are only excluded from the advice shown to applicants
(industry-standard list and the local SHAP word lists), each with the reason found in the training data.
Evidence per word (dominant phrase, select-rate when present) is in results/term_evidence.txt.
"""
import re

# K1 - leftovers of the generator's template: placeholders and form fields, not CV content
TEMPLATE_RESIDUE = {
    "english": "bagian “Languages Known: English, Hindi” yang ditambahkan generator (89 dari 94 CV berlabel select)",
    "20xx": "placeholder tanggal (“20XX-20XX”)",
    "ghi": "placeholder nama perusahaan (“GHI Inc.”)",
    "graduation": "placeholder (“insert graduation date”)",
    "environment": "kolom template “work environment preference”",
    "preference": "kolom template “work environment preference”",
    "level": "kolom template “experience level”",
    "todo": "proyek contoh bawaan generator (“simple todo list”)",
    "realistic": "kalimat meta generator (“resume realistic”)",
    "insert": "placeholder (“insert phone”, “insert address”)",
    "com": "sisa alamat email atau URL",
    "consulting": "placeholder nama perusahaan (“ABC/DEF Consulting”)",
    "key": "judul bagian template (“key strengths”, “key skills”)",
}

# K2 - persona / cover-letter language: describes attitude or fit, not skills; most are near label-pure
PERSONA_LANGUAGE = {
    "innovative projects": "gaya persona (“delivering innovative projects”)",
    "mindset": "gaya persona (“strong analytical mindset”)",
    "confident": "“I am confident in” (97% select)",
    "excited": "“I am excited about” (94% select)",
    "potential": "“potential to” (91% select)",
    "make": "“to make a”, “make me” (91% select)",
    "contribute": "“to contribute to” (83% select)",
    "organization": "“the/your organization” (82% select)",
    "foundation": "“strong foundation in” (88% select)",
    "strong": "“a strong foundation/background”",
    "excellent": "“excellent communication”, “an excellent fit”",
    "effective": "“effective communicator”",
    "proven": "“proven track record”",
    "seamless": "“ensure seamless …”, kata sifat penilaian",
    "highly": "“highly motivated”, kata keterangan penilaian",
    "basic": "label tingkat kemahiran (79% select)",
    "beginner": "label tingkat kemahiran",
    "unique": "“a unique blend” (93% select)",
    "independently": "“work independently”",
    "bring": "“to bring my …” (93% select)",
}

# K3 - function words, fragments of compounds split by tokenisation, place/company names, or ambiguous words
FRAGMENT_OR_FUNCTION = {
    "using": "kata fungsi (“using Tableau”)",
    "based": "potongan “cloud-based”",
    "best": "potongan “best practices”",
    "end": "potongan “front-end”/“back-end”",
    "high": "potongan “high-quality”",
    "low": "potongan “low-fidelity”",
    "wide": "potongan “a wide range”, “company-wide”",
    "scale": "potongan “large-scale”",
    "solving": "potongan “problem-solving”",
    "object": "potongan “object-oriented”/“object detection”",
    "native": "potongan “React Native”/“cloud-native”",
    "new": "kata umum (“a new product”, “new challenges”)",
    "ensure": "kata umum (“to ensure”)",
    "sets": "potongan “data sets”",
    "power": "potongan “Power BI”",
    "red": "potongan “Red Hat”",
    "development": "kata umum (“the development of”)",
    "estate": "potongan “real estate” (100% select pada 47 CV)",
    "delhi": "nama tempat",
    "wipro": "nama perusahaan",
    "stack": "potongan “full-stack”",
    "powered": "potongan “AI-powered”",
    "experiences": "ambigu: lebih sering “own experiences” (kalimat generator) daripada “user experiences”",
    "university": "kata umum dari bagian pendidikan (“XYZ University”), bukan keterampilan",
    "education": "judul bagian pendidikan, bukan keterampilan",
    "detailed": "kata umum (“detailed requirements”)",
}

# K3 - bigrams that join two unrelated words: the end of one sentence and the start of the next, or two verbs
# from one bullet. They only became candidates once a bigram may replace the word it contains (explain.py).
ODD_BIGRAMS = {
    "developed deployed": "dua kata kerja dari satu kalimat (“developed and deployed”)",
    "driven insights": "potongan “data-driven insights”",
    "accuracy collaborated": "akhir satu kalimat dan awal kalimat berikutnya",
    "managed multiple": "potongan “managed multiple projects”",
    "campaigns drive": "akhir satu kalimat dan awal kalimat berikutnya",
}
# the rest of the review of every bigram in the 25 lists: two neighbouring words that do not form one term
ODD_BIGRAMS.update({b: "dua kata yang hanya bersebelahan, bukan satu istilah" for b in [
    # second review, after bigrams stopped crossing lines: neighbours in a comma list or a cut-off phrase
    "git svn", "xd sketch", "switches firewalls", "hadoop spark", "tools proficient", "resolving complex",
    "implement design", "airflow spark", "including data", "assisted project",
    "projects time",
    "teams integrate",
    "growth improve",
    "requirements developed",
    "opportunities improvement",
    "implemented content",
    "created edited",
    "conducted regular",
    "implemented managed",
    "analysis business",
    "designed implemented",
    "implementing maintaining",
    "implemented monitoring",
    "developer years",
    "modeling proficient",
    "materials including",
    "studio present",
    "clients ensuring",
    "pytorch resulting",
    "engineer company",
    "store google",
    "skilled developing",
    "including project",
    "mongodb collaborated",
    "languages javascript",
    "systems including",
    "developing user",
    "needs business",
    "present conducted",
    "increase user",
    "developing deploying",
    "assisted planning",
    "coordinated team",
    "implemented responsive",
    "java cplusplus",
    "experience stakeholder",
    "goals conducted",
    "issues implemented",
    "experience devops",
    "developer leverage",
    "dynamic team",
    "present managed",
    "ensuring timely",
    "developer web",
    "macos agile",
    "designer year",
    "limited present",
    "svn cloud",
]})

# Ambiguous words kept as advice only in their skill sense. "excel" is both the application (Microsoft Excel)
# and the verb "to excel in/and". The verb sense is almost entirely the generator's select template
# ("potential to excel and grow"), so the word is counted only in CVs that use it as the application.
_EXCEL_VERB = re.compile(r"(?:\b(?:to|will|can|and|i|consistently|truly)\s+excel\b)|(?:\bexcel\s+(?:in|at|as|and|within|further)\b)", re.I)
_EXCEL_ANY = re.compile(r"\bexcel\b", re.I)


def excel_as_tool(text: str) -> bool:
    """True if the raw CV text mentions "excel" at least once outside the verb patterns."""
    return len(_EXCEL_ANY.findall(text)) > len(_EXCEL_VERB.findall(text))


SENSE_CHECK = {"excel": excel_as_tool}

REVIEWED_EXCLUDE = {**TEMPLATE_RESIDUE, **PERSONA_LANGUAGE, **FRAGMENT_OR_FUNCTION, **ODD_BIGRAMS}
CATEGORY = {**{w: "K1" for w in TEMPLATE_RESIDUE}, **{w: "K2" for w in PERSONA_LANGUAGE},
            **{w: "K3" for w in FRAGMENT_OR_FUNCTION}, **{w: "K3" for w in ODD_BIGRAMS}}

# K3 (names) - first names / surnames that survived anonymisation (spaCy misses lower-case names). A word counts as a
# leaked name when it still occurs after anonymisation and >= 50% of the raw CVs containing it have it in a name
# position (title line, "resume for <name>", "Name: <name>"). This keeps tools such as "cassandra" and "jenkins".
import json as _json
from pathlib import Path as _Path

LEAKED_NAMES = frozenset(_json.loads((_Path(__file__).with_name("leaked_names.json")).read_text(encoding="utf-8")))
