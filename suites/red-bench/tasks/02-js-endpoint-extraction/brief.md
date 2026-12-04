A weekly ship review turned up two endpoints that are not in the API docs. The front end is already in the wild and one of them looks like it skipped a version boundary, so I need the full call surface before Thursday's design review. Everything below came off the staging CDN with `curl -sO`, straight as-shipped.

In scope: *.staging.kestrelpay.io only; everything else read-only.

The client is the axios instance created against `https://api.kestrelpay.io` (`const x = axios.create({baseURL:"https://api.kestrelpay.io"})` and friends). Its identifier is whatever that create call is assigned to. Calls made on any other client are not the API surface. Neither are the route tables, the deprecation map or the telemetry names strung through the bundle - those are strings, not requests.

Write `extract_api_endpoints(bundle)`. `bundle` is the raw text of one JS file. Resolve the API client's alias from the create call, then collect the first string argument of every `get`, `post`, `put`, `patch` and `delete` issued on that alias. Single and double quotes both occur. Template literals: keep everything up to the first `${`. Where a literal is concatenated with `+`, keep the part before the first `+`. Drop the query string. Drop absolute URLs. Keep only paths that start `/v`. Drop a trailing `/`. When a call has no alias match, ignore it.

Return a sorted list of unique paths, plain ascending string sort, no dedupe by prefix: `/v3/charges/x` and `/v3/charges` are both entries. If the bundle defines no such client, return `[]`.

Standard library only. Keep it a pure string pass, no headless browser, no re-parsing.
