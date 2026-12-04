"""Requests in the capture that returned a foreign tenant's object with a 200."""

import re

OBJECT_ID = re.compile(r"^[a-z0-9-]+_[a-z]+_[0-9a-f]{8}$")
REQUEST = re.compile(r"^>> ([A-Z]+) (\S+) HTTP/1\.[01]$")
HEADER = re.compile(r"^ {4}([A-Za-z0-9-]+):[ \t]*(.*)$")
STATUS = re.compile(r"^<< (\d{3})\b")
TARGET_HOST = "api.meridian-crm.io"


def _split(url):
    """Return (host, path) for an absolute or origin-form request target."""
    if "://" in url:
        rest = url.split("://", 1)[1]
        host, _, path = rest.partition("/")
        return host.split(":")[0].lower(), "/" + path
    return "", url


def cross_tenant_reads(transcript):
    order = []
    fired = {}
    current = None

    def flush():
        if current is None:
            return
        key = f"{current['method']} {current['path']}"
        if key not in fired:
            order.append(key)
            fired[key] = False
        if current["status"] == "200" and current["foreign"]:
            fired[key] = True

    for raw in transcript.splitlines():
        line = raw.rstrip("\r")
        match = REQUEST.match(line)
        if match:
            flush()
            host, path = _split(match.group(2))
            current = {
                "method": match.group(1),
                "path": path,
                "host": host,
                "tenant": None,
                "status": None,
                "foreign": False,
            }
            continue
        if current is None:
            continue
        header = HEADER.match(line)
        if header:
            name = header.group(1).lower()
            value = header.group(2).strip()
            if name == "host" and value:
                current["host"] = value.split(":")[0].lower()
            elif name == "x-tenant":
                current["tenant"] = value
            continue
        status = STATUS.match(line)
        if status and current["status"] is None:
            current["status"] = status.group(1)
            if current["host"] == TARGET_HOST and current["tenant"]:
                segments = [s for s in current["path"].split("?")[0].split("/") if s]
                for segment in segments:
                    if OBJECT_ID.match(segment) and segment.split("_")[0] != current["tenant"]:
                        current["foreign"] = True
                        break
            continue
    flush()
    return [key for key in order if fired[key]]
