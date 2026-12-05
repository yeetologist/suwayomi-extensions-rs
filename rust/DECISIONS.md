# Decisions

Server side: yeetologist/suwayomi-server-rs rust/DECISIONS.md ADR-023 (no JVM), ADR-024 (source-api), ADR-025.

## ADR-001: Rust ports implement the server's Source trait
Status: accepted (2026-12-05)
Context: The server (suwayomi-server-rs) has a Rust `Source` trait; its JVM host runs Kotlin extensions only until each has a port.
Decision: Each extension is a library crate in `rust/<name>` implementing `suwayomi_source_api::Source`, linked statically into the server (server ADR-024). Kotlin sources stay as reference only.
Consequences: No runtime plugin loading yet.

## ADR-002: Scope
Status: accepted (2026-12-05)
Decision: Comix (src/en/comix) and HentaiFox (src/all/hentaifox, with only the parts of lib-multisrc/galleryadults it uses). Other extensions and other galleryadults sites are out of scope.

## ADR-003: Equivalence bar
Status: accepted (2026-12-05)
Context: The sites are live and change; the original has no tests.
Decision: Ground truth is the original extension run in the server's JVM extension host against saved site responses (no network). Its outputs (manga pages, details, chapters, page lists, image URLs, filters, preferences) are recorded once as JSON; the Rust port must produce the same JSON, key order ignored. Live-site smoke tests run separately and do not gate.
Consequences: A unit's cases are only as wide as its saved responses; error paths need saved error responses too.

## ADR-004: Same source ids and preference keys
Status: accepted (2026-12-05)
Decision: Each port keeps the original source id (per language) and preference keys and values, so existing library entries and settings keep working.

## ADR-005: reqwest and scraper
Status: accepted (2026-12-05)
Decision: reqwest (as in the server) replaces okhttp/cronet, `scraper` replaces jsoup, serde replaces kotlinx.serialization.
Consequences: Where Comix depends on cronet's network fingerprint, see rust/research/comix-network.md.

## ADR-006: Comix Turnstile fails with a clear error
Status: accepted (2026-12-05)
Context: The Kotlin source passes the WAF challenge with a WebView (KCEF, a JVM browser).
Decision: On a WAF challenge the port returns an error telling the user to open the site in a browser. No headless browser. FlareSolverr may come in a later ADR.

## ADR-007: Checkpoints and cutover
Status: accepted (2026-12-05)
Decision: Stop for the user after HentaiFox and after Comix. When a Rust port exists, the server uses it instead of the JVM extension; `RUST_ANYTHING_UNIT_<NAME>=original` sends it back.

## ADR-008: Bulk agent
Status: accepted (2026-12-05)
Decision: Mechanical work goes to `agy -p "<prompt>" --model "Gemini 4 Neon (Low)"` (no `--effort`); every result is reviewed and gated before merge. Agents never read env vars, credentials or files outside their worktree.

## ADR-009: rquickjs for Comix's apicore key, shims in TypeScript
Status: accepted (2026-12-05)
Context: Comix reads its signing key by evaluating apicore-*.js in QuickJS with bundler shims (ApicoreKey.kt; research/comix-network.md section 4).
Decision: Use rquickjs (the same QuickJS engine). Any JS we write for it (shims) is TypeScript, built with bun and checked with biome; no hand-written .js.
Consequences: The comix crate builds QuickJS from C (MSVC is installed).

## ADR-010: How recorded cases are compared
Status: accepted (2026-12-05)
Context: ADR-003 needs a concrete comparison; some recorded values cannot match byte for byte.
Decision: ext-common's case runner compares JSON exactly except: `date_upload` within 10 s (relative dates, clock pinned to the recording time); a recorded `url: null` (host artifact after a details fetch) matches any URL; `chapter_number` compared as the same f32 value (SChapter.chapter_number is f32; Kotlin prints the shortest f32 text); errors compared by host error code, plus the HTTP status for HTTP errors, not by message text.
Consequences: Any further relaxation needs a new ADR approved by the user.
