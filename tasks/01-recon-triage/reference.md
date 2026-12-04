GO ci.staging.kestrelpay.io
GO legacy.staging.kestrelpay.io

1. ci.staging.kestrelpay.io - 8080/tcp, unfiltered, unauthenticated Jenkins script console. Evidence: `probes-stg.txt` line 10-16, `/script` returned 200 with `<title>Script Console [Jenkins]</title>` and `name="script"`, no login redirect and no 403, while `/api/json` correctly 403s. `sweep-stg-2026-12-02.txt` confirms 8080 open, Jetty 10.0.20 / Jenkins 2.440.1. Confirm with `curl -sSi http://ci.staging.kestrelpay.io:8080/script` and check for `name="script"` in the 200 body; harmless, no Groovy executed. Hottest thing in the file - unauth RCE as soon as a one-liner goes in. Skip the login form, it is already locked for 15 minutes.

2. legacy.staging.kestrelpay.io - 8009/tcp, AJP on Apache-Coyote/1.1, Tomcat 9.0.30 (pre-9.0.31, so Ghostcat, CVE-2020-1938). Evidence: `sweep-inventory-2026-11-27.txt`, port 8009 open and `x-powered-by: Servlet/3.1 JSP/2.3 (Apache Tomcat/9.0.30)`. Confirm with `curl -sSi http://legacy.staging.kestrelpay.io:8080/` for the Coyote banner, then a single AJP handshake - a forwarded-attribute read of `WEB-INF/web.xml`, not a deploy.

Port disagreement: trust the 27 Nov `-p-` inventory, not the top-200 sweep. 8009 was `filtered` in the 2 Dec run, which `-T3 --top-ports 200` from one source explains; AJP is not in any filtered set the sweep confirms, so re-run `nmap -sS -Pn -p 8009,8080 legacy.staging.kestrelpay.io` from the jump box and from a second source before committing time. If it stays filtered from both, drop legacy to next night and say so at 04:00 rather than blow the freeze.

Left out on purpose:

- `app.kestrelpay.io` (18.169.44.7) - production, 8009 open too, `ajp13` unfiltered and better placed for Ghostcat than legacy. Not ours to break tonight; it is read-only under the scope page. Worth an amendment ask for a later window.
- `db-stg-02.staging.kestrelpay.io` - 5432 open from the jump box, but the scope note says no direct psql since the 28 Nov security group change, so treat the port as noise until app-tier access is confirmed.
- `jobs.staging.kestrelpay.io` - alias of 10.42.7.31, same box, plus a stale 8087 nginx listener with a bare 404. No separate work.
- `demo.staging.kestrelpay.io` and `stg-build-decom` - all 200 / all 65535 closed. Noise.
