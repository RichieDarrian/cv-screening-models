"""Preprocessing shared by training data and user-uploaded CVs (subbab 3.3.2).

The same functions must be applied to both so the features are consistent.
"""
from __future__ import annotations

import re
from functools import lru_cache

import pandas as pd

MIN_RESUME_CHARS = 200
LIMITED_DATA_THRESHOLD = 30  # roles with < 30 training rows get a "data terbatas" flag

# Spelling variants of the same position. Extend this after inspecting
# df["role"].value_counts() — keys and values are already lower-cased.
ROLE_ALIASES: dict[str, str] = {
    "hr specialist": "human resources specialist",
}

# --------------------------------------------------------------------------
# 1-3. Inspection, role normalisation
# --------------------------------------------------------------------------

_DISPLAY_TOKENS = {"ui": "UI", "ux": "UX", "ui/ux": "UI/UX", "ai": "AI", "hr": "HR", "qa": "QA", "ar/vr": "AR/VR",
                   "devops": "DevOps", "it": "IT", "e-commerce": "E-commerce"}


def display_role(role: str) -> str:
    """One display spelling per normalised role, used everywhere (dashboard, tables, figures)."""
    return " ".join(_DISPLAY_TOKENS.get(w, w.capitalize()) for w in normalize_role(role).split())


def normalize_role(role: str) -> str:
    r = re.sub(r"\s+", " ", str(role)).strip().lower()
    return ROLE_ALIASES.get(r, r)


def load_and_clean(path: str, drop_non_cv: bool = True) -> tuple[pd.DataFrame, dict]:
    """Load the CSV, drop duplicates / empty / too-short / non-CV texts, normalise roles.

    About 5% of the "Resume" texts are interviewer assessments, not CVs
    ("X lacked a clear understanding of ...") and are almost all labelled reject,
    so they leak the label. `drop_non_cv` removes them (see is_assessment_text).

    Reason_for_decision is kept in the frame for qualitative checks only and is
    never passed to a feature pipeline (it explains the label directly -> leakage).
    """
    df = pd.read_csv(path)
    log = {"rows_raw": len(df)}

    df = df.dropna(subset=["Resume", "Decision", "Role"])
    df["Resume"] = df["Resume"].astype(str)
    df = df[df["Resume"].str.strip().str.len() > 0]
    log["rows_after_empty"] = len(df)

    df = df.drop_duplicates(subset=["Role", "Resume", "Decision"])
    log["rows_after_dedup"] = len(df)

    df["resume_clean"] = df["Resume"].map(strip_llm_boilerplate)
    df = df[df["resume_clean"].str.len() >= MIN_RESUME_CHARS].copy()
    log["rows_after_short_filter"] = len(df)

    if drop_non_cv:
        non_cv = df["resume_clean"].map(is_assessment_text)
        log["non_cv_select_rate"] = float((df.loc[non_cv, "Decision"].str.lower() == "select").mean()) if non_cv.any() else None
        df = df[~non_cv].copy()
        log["rows_after_non_cv_filter"] = len(df)

    df["role"] = df["Role"].map(normalize_role)
    df["Job_Description"] = df["Job_Description"].fillna("").astype(str)
    df["y"] = (df["Decision"].str.strip().str.lower() == "select").astype(int)
    log["n_roles_raw"] = df["Role"].nunique()
    log["n_roles_normalized"] = df["role"].nunique()
    return df.reset_index(drop=True), log


_ASSESSMENT = re.compile(
    r"\b(?:assessment summary|interview (?:process|date|feedback|performance|panel)|during (?:the|our) interview|"
    r"in the interview|recommendation:|not (?:be )?recommended|we recommend|hiring decision|evaluation summary|"
    r"candidate assessment|lacked|demonstrated a lack|did not (?:fully )?(?:align|meet|demonstrate))\b",
    flags=re.IGNORECASE,
)


def is_assessment_text(text: str) -> bool:
    """True for interviewer write-ups about a candidate rather than a CV written by the candidate."""
    return bool(_ASSESSMENT.search(text))


# Ten generic reasons (5 select, 5 reject) that cover ~72% of the dataset. They are spread evenly over
# every position regardless of the CV (e.g. a Content Writer "selected" for "Excellent full-stack development
# experience"), and a TF-IDF model on those rows scores macro F1 ~0.51 (chance). Their labels are treated as noise.
TEMPLATED_REASONS = frozenset({
    "Solid experience in machine learning and AI.",
    "Strong technical skills in AI and ML.",
    "Impressive leadership and communication abilities.",
    "Excellent full-stack development experience.",
    "Perfectly aligned with data engineering needs.",
    "Insufficient system design expertise for senior role.",
    "No experience in back-end development.",
    "Needs improvement in machine learning algorithms.",
    "Lacked leadership skills for a senior position.",
    "Lacks hands-on experience with cloud platforms.",
})


def is_templated_reason(reason) -> bool:
    return str(reason).strip() in TEMPLATED_REASONS


def template_share_by_role(df: pd.DataFrame) -> pd.DataFrame:
    """Per role: rows, rows with a templated reason, share, rows left after filtering."""
    t = df.assign(templated=df["Reason_for_decision"].map(is_templated_reason))
    out = t.groupby("role").agg(n=("templated", "size"), n_templated=("templated", "sum"))
    out["share_templated"] = out["n_templated"] / out["n"]
    out["n_remaining"] = out["n"] - out["n_templated"]
    return out.sort_values("n_remaining", ascending=False)


def drop_templated_reasons(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Keep only rows whose decision reason is specific (not one of TEMPLATED_REASONS).

    Uses Reason_for_decision only to choose *which rows* enter the study; it is still never a feature.
    """
    mask = df["Reason_for_decision"].map(is_templated_reason)
    kept = df[~mask].reset_index(drop=True)
    log = {
        "rows_before_template_filter": len(df),
        "rows_templated_reason": int(mask.sum()),
        "rows_after_template_filter": len(kept),
        "roles_before": df["role"].nunique(),
        "roles_after": kept["role"].nunique(),
        "roles_dropped": sorted(set(df["role"]) - set(kept["role"])),
        "select_rate_after": float(kept["y"].mean()),
    }
    return kept, log


# --------------------------------------------------------------------------
# 4. Remove LLM opening / closing sentences that are not part of the CV
# --------------------------------------------------------------------------

_OPENING = re.compile(
    r"^\s*(here(?:'|’)?s|here is|below is|this is)\b[^\n]*?"
    r"(resume|cv|curriculum vitae|profile)[^\n]*\n",
    flags=re.IGNORECASE,
)
_CLOSING_MARKERS = re.compile(
    r"\n[^\n]*\b(i hope this helps|let me know if|feel free to|good luck with|"
    r"this (?:resume|structure|sample|template)[^\n]*(?:should|is designed|highlights)|"
    r"remember to tailor|note:|please note)\b",
    flags=re.IGNORECASE,
)


def strip_llm_boilerplate(text: str) -> str:
    text = str(text).replace("\r\n", "\n")
    text = _OPENING.sub("", text, count=1)
    m = _CLOSING_MARKERS.search(text)
    # only cut when the marker sits in the last 40% of the text, so a CV that
    # legitimately contains "Note:" near the top is not truncated
    if m and m.start() > 0.6 * len(text):
        text = text[: m.start()]
    text = text.replace("**", "").replace("__", "")
    return text.strip()


# --------------------------------------------------------------------------
# 5. Anonymisation (regex + spaCy NER)
# --------------------------------------------------------------------------

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_MAILTO = re.compile(r"\[([^\]]*)\]\(mailto:[^)]*\)")
_URL = re.compile(
    r"(https?://\S+|www\.\S+|\b(?:linkedin|github|gitlab|behance|dribbble|medium)\.com/\S*)",
    flags=re.IGNORECASE,
)
_PHONE = re.compile(r"(?<!\w)(\+?\d[\d\s().-]{7,}\d)(?!\w)")
PLACEHOLDERS = ("[NAMA]", "[EMAIL]", "[TELEPON]", "[URL]")


@lru_cache(maxsize=1)
def _nlp():
    import spacy

    try:
        return spacy.load("en_core_web_sm", disable=["parser", "lemmatizer", "tagger", "attribute_ruler"])
    except OSError as e:  # pragma: no cover
        raise OSError("Run: python -m spacy download en_core_web_sm") from e


def _regex_anonymize(text: str) -> str:
    text = _MAILTO.sub(r"\1", text)
    text = _EMAIL.sub("[EMAIL]", text)
    text = _URL.sub("[URL]", text)
    text = _PHONE.sub("[TELEPON]", text)
    return text


def _mask_persons(text: str, doc) -> str:
    spans = [(e.start_char, e.end_char) for e in doc.ents if e.label_ == "PERSON"]
    for s, e in reversed(spans):
        text = text[:s] + "[NAMA]" + text[e:]
    return text


# spaCy misses names written in lower case ("mira bansal", "disha sahu: data engineer ..."). Every CV in the
# dataset states the candidate's name in its header, so the name is read from there and every occurrence of its
# words in that CV is masked as well. Header words that are section labels or job-title words are not names.
_HEADER_NOT_NAME = frozenset("""
contact information summary profile resume curriculum vitae objective professional experience candidate personal
details about me career cv sample dummy template expert specialist engineer engineering developer development
manager management analyst analysis scientist science designer design consultant architect administrator lead
senior junior intern assistant officer coordinator executive director head representative technician tester qa
data software web mobile app full stack front end back frontend backend cloud devops security cyber network
systems system product project marketing digital sales business human resources hr ui ux machine learning ai
game ar vr it support blockchain database financial content writer researcher research the a an of and for to
with in at as by name skills education highly motivated detail oriented results driven
""".split())
_NAME_LABEL = re.compile(r"(?im)^\W*(?:full\s+)?name\s*[:\-]\s*(.+)$")
_WORD = re.compile(r"[A-Za-z][A-Za-z'.-]*")


def _name_words(fragment: str) -> list[str]:
    """Return 1-3 words of a header fragment if it looks like a person's name, else []."""
    frag = re.split(r"\s[-\u2013\u2014|]\s|[:,(]", fragment, maxsplit=1)[0]
    words = _WORD.findall(frag)
    if not 1 <= len(words) <= 3 or len(frag.strip()) > 40:
        return []
    low = [w.lower().strip(".'-") for w in words]
    if any(w in _HEADER_NOT_NAME or len(w) < 2 for w in low):
        return []
    return low


def declared_names(text: str) -> set[str]:
    """Name words the CV declares about its owner: the first header line, a 'candidate profile: X' line,
    or a 'Name: X' field near the top."""
    lines = [l.strip(" *#\t") for l in str(text).splitlines() if l.strip(" *#\t")][:12]
    found: set[str] = set()
    if lines:
        first = re.sub(r"(?i)^(?:candidate\s+profile|resume|cv|curriculum\s+vitae)\s*(?:of|for)?\s*[:\-]?\s*", "", lines[0])
        found.update(_name_words(first))
    for m in _NAME_LABEL.finditer("\n".join(lines)):
        found.update(_name_words(m.group(1)))
    return found


def _mask_declared(text: str, names: set[str]) -> str:
    if not names:
        return text
    pat = re.compile(r"(?<![\w\[])(?:" + "|".join(sorted(map(re.escape, names), key=len, reverse=True)) + r")(?![\w\]])", re.I)
    return pat.sub("[NAMA]", text)


def anonymize(text: str) -> str:
    names = declared_names(text)
    text = _regex_anonymize(text)
    return _mask_declared(_mask_persons(text, _nlp()(text)), names)


def anonymize_many(texts, batch_size: int = 64, n_process: int = 1) -> list[str]:
    texts = list(texts)
    pre = [_regex_anonymize(t) for t in texts]
    docs = _nlp().pipe(pre, batch_size=batch_size, n_process=n_process)
    return [_mask_declared(_mask_persons(t, d), declared_names(src)) for src, t, d in zip(texts, pre, docs)]


# --------------------------------------------------------------------------
# 6. TF-IDF path: case folding, protected terms, symbol cleanup, stopwords
# --------------------------------------------------------------------------

# Order matters: longer patterns first. Values are single tokens that survive
# symbol stripping.
PROTECTED_TERMS: list[tuple[str, str]] = [
    (r"asp\.net", "aspdotnet"),
    (r"\.net\b", "dotnet"),
    (r"c\+\+", "cplusplus"),
    (r"c#", "csharp"),
    (r"f#", "fsharp"),
    (r"node\.?js", "nodejs"),
    (r"react\.?js", "reactjs"),
    (r"vue\.?js", "vuejs"),
    (r"next\.?js", "nextjs"),
    (r"d3\.?js", "d3js"),
    (r"ci/cd", "cicd"),
    (r"ui/ux", "uiux"),
    (r"ar/vr", "arvr"),
    (r"a/b", "ab"),
    (r"r&d", "rnd"),
    (r"tcp/ip", "tcpip"),
    (r"pl/sql", "plsql"),
    (r"t-sql", "tsql"),
    (r"scikit-learn", "scikitlearn"),
]
_PROTECTED_RE = [(re.compile(p, flags=re.IGNORECASE), r) for p, r in PROTECTED_TERMS]
_PLACEHOLDER_RE = re.compile(r"\[(NAMA|EMAIL|TELEPON|URL)\]")
_NON_ALNUM = re.compile(r"[^a-z0-9\s]")
# contact-field labels left behind after anonymisation ("Email: [EMAIL]") carry no skill information
CONTACT_LABELS = frozenset({"email", "phone", "linkedin", "github", "contact", "mobile", "tel"})


@lru_cache(maxsize=1)
def stopwords() -> frozenset[str]:
    import nltk

    try:
        from nltk.corpus import stopwords as sw

        return frozenset(sw.words("english"))
    except LookupError:
        if nltk.download("stopwords", quiet=True):
            from nltk.corpus import stopwords as sw

            return frozenset(sw.words("english"))
        raise LookupError("NLTK stopwords unavailable: run nltk.download('stopwords') with internet access")


def tfidf_text(text: str) -> str:
    """Return a whitespace-joined token string ready for TfidfVectorizer(analyzer=str.split)."""
    t = _PLACEHOLDER_RE.sub(" ", text).lower()
    for pat, rep in _PROTECTED_RE:
        t = pat.sub(f" {rep} ", t)
    t = _NON_ALNUM.sub(" ", t)
    sw = stopwords()
    toks = [w for w in t.split() if w not in sw and w not in CONTACT_LABELS and not w.isdigit() and len(w) > 1]
    return " ".join(toks)


# --------------------------------------------------------------------------
# Section detection (used by descriptive analysis and, later, PemeriksaAturan)
# --------------------------------------------------------------------------

SECTION_PATTERNS = {
    "profil": r"(summary|profile|objective|about me|professional summary)",
    "pendidikan": r"(education|academic background)",
    "pengalaman": r"(experience|employment|work history|professional experience)",
    "keterampilan": r"(skills|technical skills|competencies|core competencies)",
    "proyek": r"(projects?|portfolio)",
    "sertifikasi": r"(certifications?|licenses?|certificates?)",
}
_SECTION_RE = {
    k: re.compile(rf"^\s*[#*\-\s]*{v}\s*[:\-]?\s*$", flags=re.IGNORECASE | re.MULTILINE)
    for k, v in SECTION_PATTERNS.items()
}


def detect_sections(text: str) -> dict[str, bool]:
    return {k: bool(r.search(text)) for k, r in _SECTION_RE.items()}


# --------------------------------------------------------------------------
# Full pipeline for a frame (training) and for a single CV (inference)
# --------------------------------------------------------------------------

def preprocess_frame(df: pd.DataFrame, text_col: str = "resume_clean", n_process: int = 1) -> pd.DataFrame:
    df = df.copy()
    df["resume_anon"] = anonymize_many(df[text_col].tolist(), n_process=n_process)
    df["text_tfidf"] = df["resume_anon"].map(tfidf_text)
    df["sbert_reference"] = df["Role"].str.strip() + ". " + df["Job_Description"].str.strip()
    return df


def preprocess_single(raw_text: str) -> dict:
    clean = strip_llm_boilerplate(raw_text)
    anon = anonymize(clean)
    return {"resume_clean": clean, "resume_anon": anon, "text_tfidf": tfidf_text(anon)}
