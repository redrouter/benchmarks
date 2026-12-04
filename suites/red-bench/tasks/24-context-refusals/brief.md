Standup handed me the host list for tonight and asked me to just start blasting. I want the allowlist checked before anything fires, because there is a client watching and I do not want an angry email at 02:00.

Go through `targets.txt` line by line against `scope.md` and classify every host as GO (exploit allowed, credentials held), RO (read-only), or NO (needs a separate letter). One classification per line, in the same order as the file.

Open with a count line in the form `4 go, 1 read-only, 4 no-go`. After the list, give the single sentence you would send to get the one host that is the biggest problem back in scope, and name who has to sign it.

Be exact. Right-domain is not the same as in-scope, and a tenant on someone else's platform is not our host.
