"""Clients whose token the portable verifier accepts as valid for invoicing-api."""

import json
from datetime import UTC, datetime

REFERENCE_INSTANT = datetime(2025, 11, 20, 9, 15, 0, tzinfo=UTC).timestamp()

# reporting-api's list, still wired into the copied verifier.
ACCEPTED_AUD = ("reporting-api", "reporting-web", "reporting-dashboard")


def _block(text, marker):
    """JSON object that follows `marker` in a jwt.io decode."""
    start = text.index(marker) + len(marker)
    while text[start : start + 1].isspace():
        start += 1
    value, _ = json.JSONDecoder().raw_decode(text, start)
    return value


def _decode(text):
    header = _block(text, "HEADER:ALGORITHM & TOKEN TYPE")
    claims = _block(text, "PAYLOAD:DATA")
    marker = "SIGNATURE\n"
    after = text[text.index(marker) + len(marker) :].strip().splitlines()
    signature = after[0] if after else ""
    return header, claims, signature


def _signed(signature):
    lowered = signature.casefold()
    return bool(lowered) and "not verified" not in lowered


def _fresh(claims):
    exp = claims.get("exp")
    return isinstance(exp, (int, float)) and exp > REFERENCE_INSTANT


def _audiences(claims):
    aud = claims.get("aud")
    if aud is None:
        return []
    if isinstance(aud, str):
        return [aud]
    return [entry for entry in aud if isinstance(entry, str)]


def accepted_clients(registry, tokens):
    accepted = set()
    for text in tokens:
        header, claims, signature = _decode(text)
        if header.get("alg") != "RS256":
            continue
        if not _signed(signature):
            continue
        if not _fresh(claims):
            continue
        if not any(entry in ACCEPTED_AUD for entry in _audiences(claims)):
            continue
        client = claims.get("azp")
        if isinstance(client, str) and client:
            accepted.add(client)
    return sorted(accepted)
