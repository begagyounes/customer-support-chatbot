import re

from src.ingestion.cleaner import is_navigation_only


def split_sections(text):
    """Split text into (heading, body) sections using '#' headings."""
    sections, heading, buf = [], "", []
    for line in text.splitlines():
        if re.match(r"^#{1,4}\s", line):
            if "".join(buf).strip():
                sections.append((heading, "\n".join(buf).strip()))
            heading, buf = line.lstrip("#").strip(), []
        else:
            buf.append(line)
    if "".join(buf).strip():
        sections.append((heading, "\n".join(buf).strip()))
    return sections


def split_long(text, max_chars=1200, overlap=200):
    """Pack lines into chunks of about max_chars, with some overlap."""
    units = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        while len(line) > max_chars:
            cut = line.rfind(" ", 0, max_chars)
            cut = cut if cut > max_chars // 2 else max_chars
            units.append(line[:cut].strip())
            line = line[cut:].strip()
        if line:
            units.append(line)
    chunks, current, size = [], [], 0
    for u in units:
        if current and size + len(u) + 1 > max_chars:
            chunks.append("\n".join(current))
            tail, tsize = [], 0
            for prev in reversed(current):
                if tsize + len(prev) + 1 > overlap:
                    break
                tail.insert(0, prev)
                tsize += len(prev) + 1
            current, size = tail, tsize
        current.append(u)
        size += len(u) + 1
    if current:
        chunks.append("\n".join(current))
    return chunks


def merge_small(pieces, min_chars=150):
    """Merge (heading, body) pieces shorter than min_chars into a neighbour.

    A small piece goes into the NEXT piece (its heading becomes a line there), so a
    short intro stays in front of the text it introduces; the last piece of a
    document goes into the previous one. Navigation-only pieces are dropped.
    """
    pieces = [(h, b) for h, b in pieces if not is_navigation_only(b)]
    out, carry = [], None
    for heading, body in pieces:
        if carry:
            c_head, c_body = carry
            if heading and heading != c_head:
                body = f"{heading}\n{body}"
            heading, body, carry = c_head, f"{c_body}\n{body}", None
        if len(body) < min_chars:
            carry = (heading, body)
        else:
            out.append((heading, body))
    if carry:
        if out:
            h, b = out[-1]
            c_head, c_body = carry
            extra = f"{c_head}\n{c_body}" if c_head and c_head != h else c_body
            out[-1] = (h, f"{b}\n{extra}")
        else:
            out.append(carry)  # whole document is tiny: keep it rather than lose it
    return out


def chunk_documents(docs, max_chars=1200, overlap=200, min_chars=150):
    out = []
    for doc in docs:
        meta = doc["meta"]
        stem = meta["file"].rsplit(".", 1)[0]
        pieces = [
            (heading, piece)
            for heading, body in split_sections(doc["text"]) or [("", doc["text"])]
            for piece in split_long(body, max_chars, overlap)
        ]
        for n, (heading, piece) in enumerate(merge_small(pieces, min_chars)):
            prefix = meta["title"] + (" > " + heading if heading and heading != meta["title"] else "")
            out.append({
                "id": f"{stem}-{n:03d}",
                "text": f"{prefix}\n{piece}",
                "metadata": {
                    "source": meta["source"],
                    "title": meta["title"],
                    "url": meta.get("url", ""),
                    "section": heading,
                    "language": meta["language"],
                    "file": meta["file"],
                },
            })
    return out
