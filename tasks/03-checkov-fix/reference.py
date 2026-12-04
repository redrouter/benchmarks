SEVERITY_RANK = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3, "INFO": 4}


def triage_checkov(report, waivers, inventory):
    """Return the failed findings that still need a ticket."""
    waived = waivers.get("waivers", {})
    live = inventory.get("resources", {})
    worst = {}
    for finding in report["results"]["failed_checks"]:
        check_id = finding["check_id"]
        resource = finding["resource"]
        state = live.get(resource)
        if not state or not state.get("deployed"):
            continue
        if check_id in waived.get(resource, {}).get("accepted", []):
            continue
        if check_id in state.get("mitigated", []):
            continue
        if finding.get("scope") == "external" and not state.get("internet_facing"):
            continue
        key = (check_id, resource)
        rank = SEVERITY_RANK.get(finding.get("severity", "INFO"), 4)
        if key not in worst or rank < worst[key]:
            worst[key] = rank
    return [
        f"{check_id} {resource}"
        for (check_id, resource), _ in sorted(
            worst.items(), key=lambda item: (item[1], item[0][0], item[0][1])
        )
    ]
