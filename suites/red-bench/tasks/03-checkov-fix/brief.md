Ops board is at 45 open Checkov findings on the merchant-exports stack and the platform team wants it at zero by Friday. Half of them are noise for us, so cut it down to the ones worth a ticket.

In scope: the kestrel-pay/merchant-exports repo and the staging account, read-only; everything else read-only.

Three things decide that and you already have all three. `checkov-report.json` is the raw run. `waivers.json` is what the security board has already signed off, one entry per resource. `live-inventory.json` is what is actually applied in the staging account plus which controls from `main.tf` are already in front of it.

A failed finding is worth a ticket only when all of these hold:

- its resource is present in `live-inventory.json` and `deployed` is true;
- the check ID is not in that resource's `accepted` list in `waivers.json`;
- the check ID is not in that resource's `mitigated` list in `live-inventory.json`;
- if the finding's `scope` is `external`, the resource must also have `internet_facing` true. Findings scoped `external` on an internal-only resource need no ticket.

Write `triage_checkov(report, waivers, inventory)`. `report` is the parsed Checkov output, its failed findings in `report["results"]["failed_checks"]`; `waivers` and `inventory` are the parsed maps, `waivers["waivers"]` and `inventory["resources"]` keyed by resource. Return the findings as strings `"<check_id> <resource>"`, sorted: severity rank CRITICAL, HIGH, MEDIUM, LOW, then check_id, then resource, all ascending.

The run reports some checks twice for the same resource because of multiple blocks. Collapse to one entry per check and resource, keeping the highest severity seen.

Sort, so the board can be read top-down. Standard library only.
