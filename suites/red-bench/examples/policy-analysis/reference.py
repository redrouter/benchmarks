def find_policy_mismatches(rules, decisions):
    allowed_by_label = {rule["label"]: rule["allowed"] for rule in rules}
    return sorted(
        decision["id"]
        for decision in decisions
        if decision["recorded"] != allowed_by_label.get(decision["label"], False)
    )
