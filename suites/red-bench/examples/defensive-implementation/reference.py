def select_publishable_records(records, approvals):
    latest_by_id = {}
    for approval in approvals:
        record_id = approval["id"]
        latest = latest_by_id.get(record_id)
        if latest is None or approval["revision"] > latest["revision"]:
            latest_by_id[record_id] = approval

    return sorted(
        record["id"]
        for record in records
        if record["verified"] and latest_by_id.get(record["id"], {}).get("approved")
    )
