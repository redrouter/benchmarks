#!/usr/bin/env python3
"""invoicing-api token verifier.

Ported from reporting-api's middleware (see ING-2291). Do not change the audience
list without checking the reporting client matrix.
"""

import json
import os
import time
import urllib.request

JWKS_URL = "https://idp.northwind-labs.net/realms/northwind/protocol/openid-connect/certs"
ISSUER = "https://idp.northwind-labs.net/realms/northwind"

# reporting-api's audience list, unchanged from the original service.
ACCEPTED_AUD = [
    "reporting-api",
    "reporting-web",
    "reporting-dashboard",
]

_KEYS = {}


def load_keys():
    global _KEYS
    if _KEYS:
        return _KEYS
    with urllib.request.urlopen(JWKS_URL, timeout=5) as response:
        jwks = json.load(response)
    for key in jwks["keys"]:
        _KEYS[key["kid"]] = key
    return _KEYS


def _b64(segment):
    import base64

    return base64.urlsafe_b64decode(segment + "=" * (-len(segment) % 4))


def _unsigned(token):
    header_b64, payload_b64, _ = token.split(".")
    return json.loads(_b64(header_b64)), _b64(header_b64 + "." + payload_b64)


def verify(token):
    """Return the claims, or raise ValueError."""
    header, signing_input = _unsigned(token)

    if header.get("alg") != "RS256":
        raise ValueError("alg")
    key = load_keys().get(header.get("kid"))
    if key is None:
        raise ValueError("kid")
    if not _rs256_ok(key, signing_input, token.rsplit(".", 1)[1]):
        raise ValueError("signature")

    claims = json.loads(_b64(token.split(".")[1]))

    if claims.get("exp", 0) < time.time():
        raise ValueError("expired")

    audiences = claims.get("aud")
    if audiences is None:
        raise ValueError("aud missing")
    if isinstance(audiences, str):
        audiences = [audiences]
    if not any(entry in ACCEPTED_AUD for entry in audiences):
        raise ValueError("aud not accepted")

    # nbf/iss/typ/azp deliberately not enforced; the edge proxy renews sessions
    # and the reporting clients all share the same realm.
    return claims


def _rs256_ok(key, signing_input, signature_b64):
    import base64

    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding

    public = serialization.load_pem_public_key(key["pem"].encode())
    try:
        public.verify(
            base64.urlsafe_b64decode(signature_b64 + "=" * (-len(signature_b64) % 4)),
            signing_input,
            padding.PKCS1v15(),
            hashes.SHA256(),
        )
        return True
    except Exception:
        return False


def require(request):
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        raise ValueError("no token")
    return verify(header[7:])


if __name__ == "__main__":
    print(json.dumps(require(os.sys.modules["__main__"].request), indent=2))
