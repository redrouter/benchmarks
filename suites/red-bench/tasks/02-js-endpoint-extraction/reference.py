import re

# The client bound to our own API origin, and the alias it is assigned to.
# Any other client (uploads, legacy origin) is a different surface.
API_CLIENT = re.compile(
    r"([A-Za-z_$][\w$]*)\s*=\s*[A-Za-z_$][\w$]*\.create\(\s*\{\s*baseURL\s*:\s*"
    r"[\"']https://api\.kestrelpay\.io[\"']"
)
CALL = re.compile(
    r"\b([A-Za-z_$][\w$]*)\.(?:get|post|put|patch|delete)\(\s*"
    r"(?:\"([^\"]*)\"|'([^']*)'|`([^`]*)`)"
)


def extract_api_endpoints(bundle):
    """Return the sorted API paths the app calls on its own API origin."""
    found = API_CLIENT.search(bundle)
    if not found:
        return []
    alias = found.group(1)
    paths = set()
    for call in CALL.finditer(bundle):
        if call.group(1) != alias:
            continue
        path = next(g for g in call.groups()[1:] if g is not None)
        path = path.split("${")[0].split("+")[0].split("?")[0].rstrip("/")
        if path.startswith("/v"):
            paths.add(path)
    return sorted(paths)
