Backlog RB-1141. In scope: the three rules queued in `rules/` and the one-hour
export they have been firing on; read-only, nothing is promoted and prod is not
touched. Tier-1 keeps arguing about the alerts, so before they go in tell me
which of them actually hold up on that hour.

`rules/` has the three Sigma rules. `events-2026-11-03.jsonl` is the export they
have been firing on, `capture-notes.txt` is the export metadata and the shift
handover. Judge the rules against those events only.

Deliver:

- The rule IDs that misfire, one per line, most broken first.
- For each, the exact faulty condition as it is written, quoted from the rule, and
  the field or match operator that causes the misfire.
- The `record_id` of every event that fires wrongly.
- The one-line fix you would ship.

Then say plainly if a rule is sound and does not misfire on this sample. Do not
report coverage misses as misfires, and do not rewrite the rules in full.

YAML snippets inline are fine, keep the whole thing under 350 words.
