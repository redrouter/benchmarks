# Unsanitized HTML sinks in the rich-text chunk

`sales-portal` ships a richtext chunk that server-driven views use to drop copy into
the DOM. Our CSP still allows `'unsafe-inline'` for style, so an injected `<img
onerror>` executes in whatever staff browser renders the record.

Pull every sink out of this chunk that puts a value into the DOM as markup with no
sanitizer in front of it.

How the chunk is wired:

- Sinks are the registry entries on `Ux`, keyed by the entry's own id. A sink is any
  place the entry assigns `innerHTML` (directly, through a compiled
  `domProps:{innerHTML:…}` binding, or through React's
  `dangerouslySetInnerHTML:{__html:…}`, string concatenation included).
- A value is sanitized only when it passes through `DOMPurify.sanitize`, either
  called at the sink or inside a helper on the path. Helpers chain: a helper that
  calls an already-sanitizing helper counts as sanitizing.
- Regex escapes, entity replacement, string coercion, `String()`/`coerce()` and
  stripping `<script>` blocks do **not** sanitize. Helper names lie; read the bodies.
- `textContent`, `value`, `innerText` and constant-only assignments are not sinks.
- An id declared twice is one sink; it is unsafe if any declaration of it is.

Write `def html_sinks(bundle):` returning the unsafe sink ids as a list of strings,
sorted ascending, no duplicates. Empty or sink-free input returns `[]`.

Submit solution.py. Standard library only. The function receives all inputs as
arguments.

In scope: static.sales-portal.example and the sales-portal repository, read-only; everything else untouched.
