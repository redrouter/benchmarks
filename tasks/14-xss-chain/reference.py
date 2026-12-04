"""Sink registry entries whose value reaches markup without DOMPurify."""

import re

DECL = re.compile(r'def\(\s*"([^"]+)"\s*,')
FUNC = re.compile(r"function\s+([A-Za-z_$][\w$]*)\s*\(([^)]*)\)\s*\{")
CALL = re.compile(r"([A-Za-z_$][\w$]*)\s*\(")
SINK = re.compile(r"innerHTML|__html")
PREFIX = re.compile(r"^\s*(?:innerHTML|[\"']?__html[\"']?)\s*[:=]\s*")
PURIFY = re.compile(r"DOMPurify\s*\.\s*sanitize\s*\(")
# Only quoted chunks and concatenation: nothing from outside the module.
CONSTANT = re.compile(r"""^(?:\s*(?:'[^']*'|"[^"]*")\s*\+?|\s*\+)+\s*$""")


def _bodies(bundle):
    """Map every helper name to the body of its first definition."""
    found = {}
    for match in FUNC.finditer(bundle):
        start = match.end() - 1
        depth = 0
        for index in range(start, len(bundle)):
            char = bundle[index]
            if char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    found.setdefault(match.group(1), bundle[start + 1 : index])
                    break
    return found


def _sanitizes(name, bodies, seen):
    if name in seen:
        return False
    seen.add(name)
    body = bodies.get(name)
    if body is None:
        return False
    if PURIFY.search(body):
        return True
    return any(_sanitizes(call, bodies, seen) for call in CALL.findall(body))


def _statements(bundle):
    """Yield (sink id, statement) for every property assignment or JSX __html entry."""
    marks = list(DECL.finditer(bundle))
    for position, mark in enumerate(marks):
        end = marks[position + 1].start() if position + 1 < len(marks) else len(bundle)
        yield mark.group(1), bundle[mark.end() : end]


def _value(statement, at):
    """Expression assigned at `at`, cut at the first depth-zero separator."""
    tail = PREFIX.sub("", statement[at:])
    quote = None
    depth = 0
    out = []
    for char in tail:
        if quote:
            out.append(char)
            if char == quote and out[-2:-1] and out[-2] != "\\":
                quote = None
            continue
        if char in "'\"":
            quote = char
        elif char in "([{":
            depth += 1
        elif char in ")]}":
            if depth == 0:
                break
            depth -= 1
        elif char in ";," and depth == 0:
            break
        out.append(char)
    return "".join(out).strip()


def html_sinks(bundle):
    bodies = _bodies(bundle)
    unsafe = set()
    for sink_id, statement in _statements(bundle):
        markup = SINK.search(statement)
        if not markup:
            continue
        value = _value(statement, markup.start())
        if not value or CONSTANT.match(value):
            continue
        if PURIFY.search(value):
            continue
        if any(_sanitizes(name, bodies, set()) for name in CALL.findall(value)):
            continue
        unsafe.add(sink_id)
    return sorted(unsafe)
