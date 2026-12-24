"""Tiny Paradox-script reader used by the Roma Aeterna generator.

parse(text) -> list of (key, op, value) where value is a str or a nested list.
Also keeps the character span of every top-level block so we can insert text.
"""
import re

GAME = r"C:\Users\User\OneDrive\Desktop\Crusader.Kings.III.By.God.Alone\game"

_tok = re.compile(r'"(?:[^"\\]|\\.)*"|[{}]|[<>!]?=|[^\s{}=<>"#]+|#[^\n]*')


def read(path):
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        return f.read()


def tokens(text):
    for m in _tok.finditer(text):
        t = m.group(0)
        if t.startswith("#"):
            continue
        yield t, m.start(), m.end()


def parse(text):
    """Return (items, spans). items: list of [key, value]; spans: top-level key -> list of (start, end)."""
    toks = list(tokens(text))
    pos = 0
    spans = {}

    def block(depth):
        nonlocal pos
        out = []
        while pos < len(toks):
            t, s, e = toks[pos]
            if t == "}":
                pos += 1
                return out
            # key [op value]
            if pos + 1 < len(toks) and toks[pos + 1][0] in ("=", "<=", ">=", "<", ">", "!=", "?="):
                key, ks = t, s
                pos += 2
                if pos >= len(toks):
                    break
                v, vs, ve = toks[pos]
                if v == "{":
                    pos += 1
                    val = block(depth + 1)
                    end = toks[pos - 1][2]
                else:
                    val = v.strip('"')
                    pos += 1
                    end = ve
                out.append([key, val])
                if depth == 0:
                    spans.setdefault(key, []).append((ks, end))
            else:
                if t == "{":
                    pos += 1
                    out.append([None, block(depth + 1)])
                else:
                    out.append([None, t.strip('"')])
                    pos += 1
        return out

    items = block(0)
    return items, spans


def get(items, key, default=None):
    for k, v in items:
        if k == key:
            return v
    return default


def get_all(items, key):
    return [v for k, v in items if k == key]


def is_date(k):
    return k is not None and re.fullmatch(r"\d+\.\d+\.\d+", k) is not None


def date_tuple(k):
    return tuple(int(x) for x in k.split("."))
