import re
from pathlib import Path

from pypdf import PdfReader

HEADER_KEYS = {"SOURCE", "TITLE", "LANGUAGE", "RETRIEVED"}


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


def _load_pdf(path: Path) -> dict:
    reader = PdfReader(str(path))
    pages = []
    for n, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            pages.append(text)
    meta = {"source": path.name, "title": path.stem}
    return {"text": "\n\n".join(pages), "meta": meta}


def load_documents(raw_dir="data/raw"):
    docs = []
    for path in sorted(Path(raw_dir).iterdir()):
        suffix = path.suffix.lower()
        if suffix == ".txt":
            doc = _load_txt(path)
        elif suffix == ".pdf":
            doc = _load_pdf(path)
        else:
            continue
        meta = doc["meta"]
        meta["file"] = path.name
        if meta.get("language", "unk") in ("", "unk"):
            meta["language"] = _language_from_name(path.name)
        meta.setdefault("title", path.stem)
        meta.setdefault("source", path.name)
        if len(doc["text"]) < 100:
            print(f"WARN: almost no text, skipped: {path.name}")
            continue
        docs.append(doc)
    return docs
