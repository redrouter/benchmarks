RB-1188. In scope: DC01 security-log export for the morning window and the SOC
rule repo at that commit; read-only. The rule in
`rules/kerberoast_rc4_ticket.yml` is queued for promotion and tier-1 is drowning
in it. Before it goes to prod I need the false-positive set named event by event
and a whitelist that is tight enough to survive change review.

`events-benign.jsonl` and `events-attack.jsonl` are the same DC01 export split by
verdict, same shape. `triage-notes.md` and `assessment.md` carry the shift
context. `export-notes.txt` has the window and the filter.

Deliver, in this order:

1. **FP list** — every `record_id` from the benign file that the rule as written would have alerted on. One per line.
2. **Discriminator** — the field, or pair of fields, that actually separates those from the attack batch, with the threshold or test you would implement.
3. **Suppression** — the whitelist keys, as literal values, ready to drop into the rule's filter.
4. **One line** on why encryption type and ticket options cannot do this job.

Then name the single benign event closest to the line and say what keeps it out.

If an event in the benign file cannot fire the rule as written, say so and why rather than listing it as an FP. Keep it under 300 words, no rule body.
