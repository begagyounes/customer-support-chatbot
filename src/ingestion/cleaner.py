"""Cleaning for website pages that were printed to PDF.

The PDFs carry website chrome that leaks into the extracted text:
- the sticky header menu "Book / My flights / Check-in / Flight status", printed over
  every page, so it lands mid-sentence, on its own lines or inside table cells;
- breadcrumbs ("Home > Other requests ..."), the site footer, cookie/feedback links;
- markup leftovers: <mark> highlights (which also split words: "Passe <mark>ngers"),
  ##### markers, <br> in table cells, icon-font glyphs from the Private Use Area.
"""
import re
from collections import Counter

# ---------- header menu ----------

NAV_TOKENS = ["Book", "My flights", "Check-in", "Flight status"]
_SEP = r"(?:[ \t\n]|<br>|\|)+"


def _nav_run_regex():
    """2+ consecutive menu items in menu order, e.g. 'My flights Check-in Flight status'."""
    alts = []
    for i in range(len(NAV_TOKENS)):
        for j in range(i + 2, len(NAV_TOKENS) + 1):
            alts.append(_SEP.join(re.escape(t) for t in NAV_TOKENS[i:j]))
    alts.sort(key=len, reverse=True)
    return re.compile("(?:" + "|".join(alts) + ")")


_NAV_RUN = _nav_run_regex()
_NAV_ALONE = {  # a menu item that is a whole line or a whole table cell / <br> part
    t: re.compile(r"(?:^|(?<=<br>)|(?<=\|))[ \t]*" + re.escape(t) + r"[ \t]*(?=$|<br>|\|)", re.M)
    for t in NAV_TOKENS
}
_NAV_INLINE = {t: re.compile(re.escape(t) + r"\b") for t in NAV_TOKENS}
# "Check-in" is also a real word in these documents, so it is only removed when it is
# standalone or part of a menu run; the other three items never occur in real text
# more than the menu does (verified: at most once per page, i.e. the menu itself).
_INLINE_REMOVABLE = {"Book", "My flights", "Flight status"}


def strip_nav_menu(page: str) -> str:
    """Remove the header menu from ONE page (it is printed once per page)."""
    removed = Counter()

    def run(m):
        for t in NAV_TOKENS:
            removed[t] += t in m.group(0)
        return "\n" if "\n" in m.group(0) else " "

    page = _NAV_RUN.sub(run, page)
    for t, rx in _NAV_ALONE.items():
        page, n = rx.subn("", page)
        removed[t] += n
    for t in _INLINE_REMOVABLE:
        if not removed[t] and len(_NAV_INLINE[t].findall(page)) == 1:
            page = _NAV_INLINE[t].sub(" ", page)
    return page


# ---------- footer, breadcrumbs, cookies ----------

_FOOTER_TERMS = [
    "Services", "Offers", "Support", "About ITA Airways", "Payment methods", "Stay up to date",
    "Legal", "Passengers' rights", "General conditions of carriage", "Tarmac Delay Plan",
    "Customer Service Plan", "Cookie policy", "Change cookie settings", "Cookie settings",
    "Accept all cookies", "Reject all", "Data protection", "Suppliers data protection",
    "Imprint", "Sitemap", "Whistleblowing", "Accessibility Statement", "USA", "English",
    "Feedback",
]
_FOOTER_RE = re.compile("|".join(re.escape(t) for t in sorted(_FOOTER_TERMS, key=len, reverse=True)), re.I)
_PUA = re.compile("[-]")
_PICTURE_TEXT = re.compile(r"<!-- Start of picture text -->.*?(?:<!-- End of picture text -->|\Z)", re.S)
_BREADCRUMB = re.compile(r"^(?:#+\s*)?Home(?:\s*>|\s)")


def _is_footer_line(line: str) -> bool:
    """True if the line is made only of footer/cookie links (and icons, pipes, bullets)."""
    if line.startswith("#") or not _FOOTER_RE.search(line):
        return False
    for variant in (re.sub(r"<br>|\|", " ", line), re.sub(r"<br>|\|", "", line)):
        residue = _FOOTER_RE.sub("", _PUA.sub(" ", variant))
        if not re.search(r"[A-Za-z0-9]", residue):
            return True
    return False


# ---------- <mark> tags ----------

_MARK_GAP = re.compile(r"(?:[ \t]*</?mark>)+[ \t]*")


def build_vocab(texts) -> set:
    words = set()
    for t in texts:
        words.update(w.lower() for w in re.findall(r"[A-Za-z]+", re.sub(r"</?mark>", "", t)))
    return words


def unwrap_marks(text: str, vocab: set) -> str:
    """Drop <mark> tags, keep their text, and re-join words the tags split.

    'Passe <mark>ngers who c</mark> an' -> 'Passengers who can'. A gap is closed only
    if the two sides form a word seen elsewhere in the corpus, so real word
    boundaries ('guide <mark>and servic</mark> e' -> 'guide and service') survive.
    """
    def gap(m):
        if not re.search(r"\s", m.group(0)):
            return ""
        left = re.search(r"[A-Za-z]*$", m.string[: m.start()]).group(0)
        right = re.match(r"[A-Za-z]*", m.string[m.end():]).group(0)
        return "" if left and right and (left + right).lower() in vocab else " "

    return _MARK_GAP.sub(gap, text)


# ---------- duplicates ----------

def _norm(p: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", "", p.lower())).strip()


def _shingles(words, k=3):
    return {tuple(words[i:i + k]) for i in range(len(words) - k + 1)}


def dedup_paragraphs(text: str, near=0.85) -> tuple:
    """Drop exact and near-duplicate paragraphs (word 3-gram Jaccard >= `near`).

    Headings are never dropped (a repeated 'Note' heading is structure, not noise).
    Tables and short paragraphs (< 12 words) are only dropped when exactly duplicated:
    price tables that differ in one number must not count as near-duplicates.
    """
    kept, seen, shingle_sets, dropped = [], set(), [], 0
    for para in text.split("\n\n"):
        p = para.strip()
        if not p:
            continue
        if p.startswith("#"):
            kept.append(p)
            continue
        key = _norm(p)
        if key in seen:
            dropped += 1
            continue
        words = key.split()
        if not p.startswith("|") and len(words) >= 12:
            sh = _shingles(words)
            if any(len(sh & o) / len(sh | o) >= near for o in shingle_sets):
                dropped += 1
                continue
            shingle_sets.append(sh)
        seen.add(key)
        kept.append(p)
    return "\n\n".join(kept), dropped


# ---------- whole document ----------

_BROWSER_HEADER = re.compile(r"^\d{1,2}/\d{1,2}/\d{2,4},?\s*\d{1,2}:\d{2}\b")  # "30/11/2026, 17:17 Title"
_BROWSER_FOOTER = re.compile(r"^https?:/{1,2}\S+\s+\d+\s*/\s*\d+$")             # "https://... 1/3"
_PAGE_NUMBER = re.compile(r"^\d+\s*/\s*\d+$")
_BRACKET_URL = re.compile(r"<https?://[^>]*>")                                    # printed link targets
_NOISE_LINES = {"feedback", "accept all cookies", "reject all", "cookie settings"}
_BULLET = re.compile(r"^[·•▪●◦]\s*")
_EMPTY_TABLE_ROW = re.compile(r"^\|[\s|]*\|$")
_COMPANY_FOOTER = re.compile(r"ITALIA TRASPORTO AEREO S\.P\.A\. ROME.*$", re.I)  # legal address block, always last


def clean_pages(pages: list, from_ocr: bool = False, vocab: set = None) -> tuple:
    """Pages of one document -> (clean text, stats dict)."""
    if vocab is None:
        vocab = build_vocab(pages)
    pages = [p.replace("**", "") for p in pages]  # bold marks hide "**Book**" from the patterns
    pages = [_PICTURE_TEXT.sub("\n", strip_nav_menu(p)) for p in pages]
    pages = [[l.strip() for l in p.splitlines()] for p in pages]

    # lines that repeat on most pages of the file (logos, menus, browser header)
    repeated = set()
    if len(pages) >= 3:
        counts = Counter(l for p in pages for l in set(p) if l)
        repeated = {l for l, n in counts.items() if n >= max(3, 0.6 * len(pages))}

    out, seen_heading = [], False
    for page in pages:
        for line in page:
            line = unwrap_marks(line, vocab)
            if _COMPANY_FOOTER.search(line):
                line = _COMPANY_FOOTER.sub("", line).rstrip(" |-")
                if not line:
                    continue
            if (line in repeated or _BROWSER_HEADER.match(line) or _BROWSER_FOOTER.match(line)
                    or _PAGE_NUMBER.match(line) or line.lower() in _NOISE_LINES
                    or _is_footer_line(line)
                    or (not seen_heading and _BREADCRUMB.match(line))):
                continue
            if re.match(r"^#{1,4}\s", line):
                seen_heading = True
            line = _PUA.sub(" ", line)
            line = re.sub(r"^#{5,}\s*|\s#{5,}(?=\s|$)", "", line)  # stray ##### markers
            line = re.sub(r"^>\s?", "", line)                      # blockquote markers
            line = re.sub(r"\s*<br>\s*", " ", line)
            line = _BULLET.sub("- ", line)
            line = re.sub(r"^o\s+(?=[A-Z])", "- ", line)  # OCR reads sub-bullets as "o"
            if from_ocr:
                line = re.sub(r"(?<=[a-z])(?=[A-Z][a-z])", " ", line)  # "CookiePolicy"
            if _EMPTY_TABLE_ROW.match(line) or line in ("-", "- "):
                continue
            # a "|---|---|" separator whose table rows were all removed (e.g. footer tables)
            prev = next((l for l in reversed(out) if l), "")
            if re.fullmatch(r"\|[\s:|-]+\|", line) and not prev.startswith("|"):
                continue
            out.append(line)
        out.append("")  # page break = paragraph break
    text = "\n".join(out)

    text = _BRACKET_URL.sub("", text)
    # join lines broken mid-sentence, also across page breaks (next line starts lowercase)
    text = re.sub(r"(?<=[^\s.:;!?|])\n+(?=[a-z])", " ", text)
    text = re.sub(r"[ \t ]+", " ", text)
    text = re.sub(r" +([.,;:)])", r"\1", text)  # "Office ." -> "Office."
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    text, dropped = dedup_paragraphs(text)
    return text, {"duplicate_paragraphs": dropped}


def is_navigation_only(text: str) -> bool:
    residue = _FOOTER_RE.sub("", text)
    for t in NAV_TOKENS:
        residue = residue.replace(t, "")
    residue = _BREADCRUMB.sub("", residue.strip())
    return not re.search(r"[A-Za-z0-9]{2,}", residue)
