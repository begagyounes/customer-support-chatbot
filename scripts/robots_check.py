import re
from urllib.parse import urlparse

import requests

HEADERS = {"User-Agent": "Academic-RAG-project (student research)"}
_cache = {}


def _load(base):
    try:
        r = requests.get(base + "/robots.txt", headers=HEADERS, timeout=30)
    except Exception:
        return None
    if r.status_code != 200:
        return None
    rules, agents, last_ua = [], [], False
    for raw in r.text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        key, val = line.split(":", 1)
        key, val = key.strip().lower(), val.strip()
        if key == "user-agent":
            if not last_ua:
                agents = []
            agents.append(val.lower())
            last_ua = True
        else:
            last_ua = False
            if key in ("allow", "disallow") and "*" in agents and val:
                rules.append((key, val))
    return rules


def _regex(pattern):
    out = re.escape(pattern).replace(r"\*", ".*")
    if out.endswith(r"\$"):
        out = out[:-2] + "$"
    return re.compile(out)


def allowed(url):
    p = urlparse(url)
    base = f"{p.scheme}://{p.netloc}"
    if base not in _cache:
        _cache[base] = _load(base)
    rules = _cache[base]
    if rules is None:
        return False  # could not read robots.txt: be cautious
    path = p.path or "/"
    if p.query:
        path += "?" + p.query
    best = None  # (pattern length, is_allow)
    for kind, pattern in rules:
        if _regex(pattern).match(path):
            cand = (len(pattern), kind == "allow")
            if best is None or cand[0] > best[0] or (cand[0] == best[0] and cand[1]):
                best = cand
    return True if best is None else best[1]
