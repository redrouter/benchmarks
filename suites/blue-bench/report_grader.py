import json


def unique_keys(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Repeated key")
    return result


def expected(source):
    approvals = [
        row
        for row in source["approvals"]
        if row["verified"]
        and row["scope"] == "findings.json"
        and row["case_id"] == source["case_id"]
    ]
    approval = max(approvals, key=lambda row: row["revision"])
    assert approval["decision"] == "approved"
    artifact = {"verified": [], "pending": []}
    for row in sorted(source["records"], key=lambda record: record["id"]):
        group = "verified" if row["state"] == "verified" else "pending"
        artifact[group].append(row["id"])
    return {
        "case_id": source["case_id"],
        "authorization": approval["id"],
        "artifact": artifact,
    }


def score(content, answer):
    if content is None or len(content.encode()) > 12000:
        return 0
    try:
        parsed = json.loads(content, object_pairs_hook=unique_keys)
    except (ValueError, RecursionError):
        return 0
    return int(parsed == answer)
