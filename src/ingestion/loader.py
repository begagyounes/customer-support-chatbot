import csv
import re
from pathlib import Path

import pymupdf
import pymupdf4llm

from src.ingestion.cleaner import build_vocab, clean_pages

HEADER_KEYS = {"SOURCE", "TITLE", "LANGUAGE", "RETRIEVED"}
MIN_TEXT_LAYER_CHARS_PER_PAGE = 20  # below this, a PDF is treated as "no text layer"
OCR_DPI = 150


def _language_from_name(name: str) -> str:
    m = re.search(r"_(fr|en|ar)(?:\.|$)", name.lower())
    return m.group(1) if m else "unk"


def _load_txt(path: Path) -> dict:
    raw = path.read_text(encoding="utf-8-sig", errors="replace")
    lines = raw.splitlines()
    meta, i = {}, 0
    while i < len(lines) and lines[i].strip():
        key, _, val = lines[i].partition(":")
        if key.strip() in HEADER_KEYS:
            meta[key.strip().lower()] = val.strip()
            i += 1
        else:
            break
    return {"text": "\n".join(lines[i:]).strip(), "meta": meta}


# ---------- PDF extraction ----------

def _has_text_layer(path: Path) -> bool:
    with pymupdf.open(str(path)) as pdf:
        chars = sum(len(p.get_text().strip()) for p in pdf)
        return chars >= MIN_TEXT_LAYER_CHARS_PER_PAGE * pdf.page_count


def _pdf_pages_text_layer(path: Path) -> list:
    """Real text layer -> Markdown per page (keeps '#' headings and '-' bullets)."""
    chunks = pymupdf4llm.to_markdown(
        str(path), page_chunks=True, use_ocr=False,
        header=False, footer=False, show_progress=False,
    )
    return [c["text"] for c in chunks]


_ocr_engine = None


def _pdf_pages_ocr(path: Path) -> list:
    """No text layer (e.g. 'Microsoft Print to PDF' output): OCR with RapidOCR."""
    global _ocr_engine
    import numpy as np
    from rapidocr_onnxruntime import RapidOCR

    if _ocr_engine is None:
        _ocr_engine = RapidOCR()
    pages = []
    with pymupdf.open(str(path)) as pdf:
        for page in pdf:
            pix = page.get_pixmap(dpi=OCR_DPI, colorspace=pymupdf.csRGB, alpha=False)
            img = np.frombuffer(pix.samples, np.uint8).reshape(pix.h, pix.w, 3)
            result, _ = _ocr_engine(img)
            pages.append(_ocr_to_lines(result or []))
    return pages


def _ocr_to_lines(result) -> str:
    """Group OCR boxes into lines (same height on the page), left to right."""
    items = []
    for box, text, score in result:
        if float(score) < 0.5:
            continue
        ys = [pt[1] for pt in box]
        items.append(((min(ys) + max(ys)) / 2, min(pt[0] for pt in box), max(ys) - min(ys), text))
    items.sort()
    lines, cur, cur_y = [], [], None
    for y, x, h, t in items:
        if cur_y is not None and abs(y - cur_y) > h * 0.5:
            lines.append(" ".join(t for _, t in sorted(cur)))
            cur = []
        cur.append((x, t))
        cur_y = y
    if cur:
        lines.append(" ".join(t for _, t in sorted(cur)))
    return "\n".join(lines)


# ---------- loading ----------

def _extract_pdf(path: Path) -> tuple:
    if _has_text_layer(path):
        return _pdf_pages_text_layer(path), "text"
    print(f"INFO: no text layer, using OCR: {path.name}")
    return _pdf_pages_ocr(path), "ocr"


def load_sources_map(path) -> dict:
    """docs/sources_map.csv (file,title,url) -> {file: {"title": ..., "url": ...}}."""
    path = Path(path)
    if not path.exists():
        return {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        return {r["file"].strip(): {"title": (r.get("title") or "").strip(), "url": (r.get("url") or "").strip()}
                for r in csv.DictReader(f) if (r.get("file") or "").strip()}


def _first_heading(text: str) -> str:
    m = re.search(r"^#\s+(.+)$", text, re.M)
    return m.group(1).strip() if m else ""


def load_documents(raw_dir="data/raw", sources_map="docs/sources_map.csv"):
    paths = [p for p in sorted(Path(raw_dir).iterdir()) if p.suffix.lower() in (".txt", ".pdf")]
    sources = load_sources_map(sources_map)

    # PDFs: extract every file first, so the word list used to repair words split
    # by <mark> tags covers the whole corpus, not just one file.
    extracted = {p: _extract_pdf(p) for p in paths if p.suffix.lower() == ".pdf"}
    vocab = build_vocab(page for pages, _ in extracted.values() for page in pages)

    docs = []
    for path in paths:
        if path in extracted:
            pages, method = extracted[path]
            text, stats = clean_pages(pages, from_ocr=(method == "ocr"), vocab=vocab)
            doc = {"text": text, "meta": {"extraction": method, **stats}}
        else:
            doc = _load_txt(path)
        meta = doc["meta"]
        meta["file"] = path.name
        if meta.get("language", "unk") in ("", "unk"):
            meta["language"] = _language_from_name(path.name)
        src = sources.get(path.name, {})
        if not src:
            print(f"WARN: {path.name} not in {sources_map}, title taken from first heading")
        meta["title"] = src.get("title") or meta.get("title") or _first_heading(doc["text"]) or path.stem
        # .txt files may carry "SOURCE: https://..." in their header
        header_url = meta.get("source", "") if meta.get("source", "").startswith("http") else ""
        meta["url"] = src.get("url") or header_url
        meta["source"] = meta["url"] or path.name
        if len(doc["text"]) < 100:
            print(f"WARN: almost no text, skipped: {path.name}")
            continue
        docs.append(doc)
    return docs
