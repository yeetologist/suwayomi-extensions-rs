# Extensions to Rust: map

Goal: Rust ports of every extension so the server runs no JVM (server ADR-023). Decisions: [DECISIONS.md](DECISIONS.md) ADR-001..016 (scope ADR-011, waves ADR-012, theme proof ADR-013, bulk agent ADR-015). Terms: [GLOSSARY.md](GLOSSARY.md). Research: research/.

## Units
| Unit | State |
|---|---|
| server: source-api crate (server ADR-024) | done (server c192d9a6) |
| recording: host record/replay of site responses (ADR-003) | done: 59 cases (hentaifox en/all, comix en), replay 59/59 four times |
| hentaifox | done 2026-12-05: 33/33 recorded cases (en, all), clippy pedantic clean, mutation check fails as it should; not yet wired into the server |
| yiimanga | 2026-12-06: reference theme engine; 8 of 12 sites as sites/*.json (tmomanhwa, toongodcc, leermanhwas, manhwabuddy not ported yet), configure(descriptor), live-verified |
| store | 2026-12-06: `cargo run -p store -- <wasm-dir> <out> <base-url>` builds the signed index (engines with sites/*.json descriptors, standalone crates with extension.json); CI `.github/workflows/rust-store.yml` builds every crate with src/wasm.rs, signs with secret STORE_SIGNING_KEY and deploys to Pages; local end-to-end with the server verified |
| comix | done 2026-12-05: 23/23 recorded cases, 3 unit tests (signing, decrypt), rquickjs + TS shims; 2026-12-05: reads the key from `secure-*.js` (signs `z|` + `~`, `x-enc: 3` raw-deflate body) and falls back to the old apicore/`x-enc: 2` path the tape was recorded on; live popular verified as comix.wasm; WAF challenge returns an error (ADR-006), no recorded case for it |
| server wiring: registry prefers Rust ports, kill switch | done 2026-12-05 (server 984117c1): `rust/core/src/source/rust_ports.rs` registers HentaiFox (5 langs) and Comix at boot under their original ids; path deps on this repo (git dep fails on Windows path length); live smoke test not run |
| wave 1: zeistmanga (cases: ar/manhatok, pt/duoscans) | claimed by opencode agent 2026-12-05, worktree ext-wt/zeistmanga, branch rust/zeistmanga |
| wave 1: mangacatalog (cases: en/readichithewitchmangaonline, en/readberserkmanga) | claimed by opencode agent 2026-12-05, worktree ext-wt/mangacatalog, branch rust/mangacatalog |
| yiimanga | done 2026-12-05: recorded cases pass, clippy pedantic clean; reviewed and merged by supervisor |
| pizzareader | done 2026-12-05: all recorded cases pass (fmteam, phoenixscans), 8 unit tests, clippy pedantic clean, 8 sites (FMTEAM manga-URL override as a Site field) |
| wave 1: foolslide (cases: en/deathtollscans, it/nifteam) | claimed by opencode agent 2026-12-05, worktree ext-wt/foolslide, branch rust/foolslide |
| wave 2: madara (230 sites, 99 with no overrides) | open |
| wave 2: mangathemesia (109 sites, 69 with no overrides) | open |

## Blocked (ADR-014)
(none yet)

## Recording notes
- Use the official jars from the repo index (`gzip -dc index.pb`, `releases/download/.../*.jar`); locally built APKs fail in the host (debug: kotlinx.serialization 1.11 vs server 1.13; release: VerifyError after dex2jar).

## Checkpoints
After each wave (ADR-016).

## Out of scope for now
WebView, Turnstile and JS-engine extensions (last wave, ADR-011); sites that override theme code (later units).
