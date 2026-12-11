"""Rule-based CV checks (subbab 3.3.7, langkah 1-2).

1. Segmentation: the CV text is split into six sections (profil, pendidikan, pengalaman, keterampilan,
   proyek, sertifikasi) by recognising section headings.
2. Checks:
   (a) sections that are missing or empty,
   (b) experience/project bullet points without a number, percentage or money value,
   (c) experience bullet points that do not start with an action verb,
   (d) readability for an ATS: unrecognised headings, tables, images, two-column layout, text boxes,
       and text that could only be partly extracted (layout signals come from cvmodel.document).

Every check returns plain data; cvmodel.findings turns it into structured findings with IDs.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

SECTIONS = ("profil", "pendidikan", "pengalaman", "keterampilan", "proyek", "sertifikasi")

SECTION_LABELS = {
    "profil": "Summary",
    "pendidikan": "Education",
    "pengalaman": "Experience",
    "keterampilan": "Skills",
    "proyek": "Projects",
    "sertifikasi": "Certifications",
}

# keywords that identify a heading line; the first match wins, so the more specific ones come first
_HEADING_KEYWORDS = [
    ("sertifikasi", r"certifications?|certificates?|licen[cs]es?|courses?|training"),
    ("proyek", r"projects?|portfolio"),
    ("pengalaman", r"experience|employment|work history|career history|internships?|professional background"),
    ("pendidikan", r"education|academic|qualifications"),
    ("keterampilan", r"skills?|competenc(?:y|ies)|technologies|technical proficiency|tools|expertise"),
    ("profil", r"summary|profile|objective|about me|overview"),
    # headings that close the previous section but are not one of the six
    ("lainnya", r"contact|awards?|achievements?|honou?rs|languages?|interests|hobbies|references?|"
                r"publications?|volunteer(?:ing)?|activities|organi[sz]ations?|leadership|extracurricular|"
                r"personal (?:details|information)"),
]
_HEADING_RE = [(sec, re.compile(rf"\b(?:{pat})\b", re.I)) for sec, pat in _HEADING_KEYWORDS]
_BULLET_RE = re.compile(r"^\s*(?:[*\-•·▪●–—➢>]|\d{1,2}[.)])\s+")
_MD_RE = re.compile(r"[#*_`]+")


def _clean_heading(line: str) -> str:
    return _MD_RE.sub("", line).strip().rstrip(":").strip()


def heading_of(line: str) -> str | None:
    """Section name if the line looks like a heading ("Work Experience:", "## SKILLS"), else None."""
    if not line.strip() or _BULLET_RE.match(line):
        return None
    text = _clean_heading(line)
    if not text or len(text) > 45 or len(text.split()) > 5 or text.endswith("."):
        return None
    if re.search(r"\d{4}", text):          # "Data Analyst, ABC (2019-2021)" is a job title, not a heading
        return None
    for sec, rx in _HEADING_RE:
        if rx.search(text):
            return sec
    return None


@dataclass
class Segmented:
    sections: dict[str, list[str]] = field(default_factory=dict)   # section -> content lines
    headings_found: list[str] = field(default_factory=list)        # recognised headings, in order

    def found(self, sec: str) -> bool:
        return sec in self.sections

    def is_empty(self, sec: str) -> bool:
        return not any(l.strip() for l in self.sections.get(sec, []))


def segment(text: str) -> Segmented:
    seg = Segmented()
    current = None
    for line in text.splitlines():
        sec = heading_of(line)
        if sec is not None:
            current = sec
            seg.headings_found.append(sec)
            if sec != "lainnya":
                seg.sections.setdefault(sec, [])
            # "Skills: Python, SQL" keeps the content written after the colon
            rest = line.split(":", 1)[1].strip() if ":" in line else ""
            if rest and sec != "lainnya":
                seg.sections[sec].append(rest)
            continue
        if current and current != "lainnya":
            seg.sections[current].append(line)
    return seg


# ------------------------------------------------------------------ bullet points
_YEAR_RE = re.compile(r"\b(?:19|20)\d{2}\b|\b(?:19|20)\d{2}\s*[-–]\s*(?:(?:19|20)\d{2}|present|now|sekarang)\b", re.I)
_QUANT_RE = re.compile(
    r"\d|%|\$|€|£|\brp\.?\b|\busd\b|\bidr\b|"
    r"\b(?:million|billion|thousand|hundred|dozens?|double[ds]?|tripled?|half|juta|ribu|miliar)\b",
    re.I,
)
_DATE_LINE_RE = re.compile(r"\(?\b(?:19|20)\d{2}\b.*\)?\s*$")


def bullet_points(lines: list[str]) -> list[str]:
    """Bullet-marked lines of a section; if the section has no bullet markers, its longer sentences."""
    marked = [_BULLET_RE.sub("", l).strip() for l in lines if _BULLET_RE.match(l)]
    marked = [b for b in marked if len(b.split()) >= 4
              and not (len(b.split()) <= 10 and _DATE_LINE_RE.search(b))]   # bulleted job-title lines
    if marked:
        return marked
    out = []
    for l in lines:
        s = l.strip()
        if len(s.split()) >= 8 and not (len(s.split()) <= 10 and _DATE_LINE_RE.search(s)):
            out.append(s)
    return out


def is_quantified(bullet: str) -> bool:
    """True if the bullet has a number, percentage or money value other than a year or date range."""
    return bool(_QUANT_RE.search(_YEAR_RE.sub(" ", bullet)))


# Action verbs (past and base form) compiled by the team from common resume-writing guides.
_VERB_STEMS = """
accelerate achieve administer advise align analyse analyze architect arrange assemble assess audit
automate balance boost build calculate champion clarify coach collaborate compile complete conceive
conduct configure consolidate construct consult contribute control convert coordinate create cultivate
curate cut debug decrease define deliver deploy design detect determine develop devise diagnose direct
discover document draft drive earn edit educate eliminate enable engineer enhance establish estimate
evaluate examine execute expand expedite facilitate finalize forecast formulate found generate grow guide
handle head identify implement improve increase influence initiate innovate inspect install institute
integrate interpret interview introduce investigate launch lead led maintain manage map market maximize
measure mentor merge migrate minimize model moderate modernize monitor motivate negotiate operate optimize
orchestrate organize originate outperform overhaul oversee oversaw partner perform pilot pioneer plan
prepare present prioritize produce program promote propose prototype provide publish quantify raise
rebuild recommend reconcile record recruit redesign reduce refactor refine regulate remodel reorganize
replace report represent research resolve restructure revamp review revise run saved save scale schedule
secure select serve shape simplify solve spearhead standardize steer streamline strengthen structure
supervise support surpass synthesize systematize tailor target teach test train transform translate
troubleshoot unify upgrade utilize validate visualize win won write wrote extract annotate
""".split()


def _verb_forms(stem: str) -> set[str]:
    forms = {stem}
    if stem.endswith("e"):
        forms |= {stem + "d", stem + "s", stem[:-1] + "ing"}
    elif stem.endswith("y") and stem[-2:-1] not in "aeiou":
        forms |= {stem[:-1] + "ied", stem[:-1] + "ies", stem + "ing"}
    else:
        forms |= {stem + "ed", stem + "s", stem + "ing"}
    return forms


ACTION_VERBS = frozenset().union(*(_verb_forms(v) for v in _VERB_STEMS)) | {
    "built", "drove", "grew", "led", "ran", "taught", "won", "wrote", "oversaw", "sold", "spoke", "began",
    "brought", "chose", "dealt", "found", "held", "made", "set", "upheld", "co-founded", "co-led",
    "planned", "managed", "shipped", "scaled", "cut", "spearheaded", "programmed", "modeled", "modelled",
    "designed", "mapped", "audited", "piloted", "launched", "trimmed", "troubleshot",
    "co-developed", "co-authored", "co-designed", "co-organized",
}
WEAK_STARTS = ("responsible for", "worked on", "helped", "assisted", "involved in", "duties included",
               "tasked with", "participated in", "in charge of")


def first_word(bullet: str) -> str:
    m = re.match(r"\s*([A-Za-z][A-Za-z\-']*)", bullet)
    return m.group(1).lower() if m else ""


def starts_with_action_verb(bullet: str) -> bool:
    low = bullet.strip().lower()
    if low.startswith(WEAK_STARTS):
        return False
    return first_word(bullet) in ACTION_VERBS


# ------------------------------------------------------------------ result
@dataclass
class RuleResult:
    segmented: Segmented
    empty_sections: list[str]                 # (a)
    bullets: list[str]                        # experience + project bullets checked for (b)
    unquantified: list[str]                   # (b)
    experience_bullets: list[str]             # bullets checked for (c)
    no_action_verb: list[str]                 # (c)
    ats_issues: list[dict]                    # (d) [{"kode", "bukti"}]


def _count(n: int, word: str, plural: str | None = None) -> str:
    return f"{n} {word if n == 1 else (plural or word + 's')}"


def check_ats(seg: Segmented, layout: dict | None) -> list[dict]:
    issues = []
    n_known = len({h for h in seg.headings_found if h != "lainnya"})
    if n_known < 3:
        issues.append({"kode": "judul_tidak_dikenali",
                       "bukti": f"only {_count(n_known, 'standard section heading')} recognised"})
    layout = layout or {}
    if layout.get("tables", 0) > 0:
        issues.append({"kode": "tabel", "bukti": f"{_count(layout['tables'], 'table')} in the document"})
    if layout.get("images", 0) > 0:
        issues.append({"kode": "gambar", "bukti": f"{_count(layout['images'], 'image')} in the document"})
    if layout.get("two_column"):
        issues.append({"kode": "dua_kolom", "bukti": "two-column layout detected"})
    if layout.get("text_boxes", 0) > 0:
        issues.append({"kode": "kotak_teks", "bukti": f"{_count(layout['text_boxes'], 'text box', 'text boxes')} in the document"})
    pages, empty_pages = layout.get("pages", 0), layout.get("pages_without_text", 0)
    if layout.get("garbled_ratio", 0) > 0.01 or (pages and 0 < empty_pages < pages):
        issues.append({"kode": "teks_sebagian",
                       "bukti": f"{empty_pages} of {_count(pages, 'page')} without readable text"
                       if empty_pages else "some characters could not be read"})
    return issues


def run_checks(text: str, layout: dict | None = None) -> RuleResult:
    seg = segment(text)
    empty = [s for s in SECTIONS if not seg.found(s) or seg.is_empty(s)]
    exp = bullet_points(seg.sections.get("pengalaman", []))
    proj = bullet_points(seg.sections.get("proyek", []))
    bullets = exp + proj
    return RuleResult(
        segmented=seg,
        empty_sections=empty,
        bullets=bullets,
        unquantified=[b for b in bullets if not is_quantified(b)],
        experience_bullets=exp,
        no_action_verb=[b for b in exp if not starts_with_action_verb(b)],
        ats_issues=check_ats(seg, layout),
    )
