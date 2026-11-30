import re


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


def chunk_documents(docs, max_chars=1200, overlap=200):
    out = []
    for doc in docs:
        meta = doc["meta"]
        stem = meta["file"].rsplit(".", 1)[0]
        n = 0
        for heading, body in split_sections(doc["text"]) or [("", doc["text"])]:
            for piece in split_long(body, max_chars, overlap):
                prefix = meta["title"] + (" > " + heading if heading else "")
                out.append({
                    "id": f"{stem}-{n:03d}",
                    "text": f"{prefix}\n{piece}",
                    "metadata": {
                        "source": meta["source"],
                        "title": meta["title"],
                        "section": heading,
                        "language": meta["language"],
                        "file": meta["file"],
                    },
                })
                n += 1
    return out
