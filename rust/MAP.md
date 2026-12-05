# Extensions to Rust: map

Goal: Rust ports of every extension so the server runs no JVM (server ADR-023). Decisions: [DECISIONS.md](DECISIONS.md) ADR-001..016 (scope ADR-011, waves ADR-012, theme proof ADR-013, bulk agent ADR-015). Terms: [GLOSSARY.md](GLOSSARY.md). Research: research/.

## Units
| Unit | State |
|---|---|
| server: source-api crate (server ADR-024) | done (server c192d9a6) |
| recording: host record/replay of site responses (ADR-003) | done: 59 cases (hentaifox en/all, comix en), replay 59/59 four times |
| hentaifox | done 2026-12-05: 33/33 recorded cases (en, all), clippy pedantic clean, mutation check fails as it should; not yet wired into the server |
| comix | done 2026-12-05: 23/23 recorded cases, 3 unit tests (signing, decrypt), rquickjs + TS shims; WAF challenge returns an error (ADR-006), no recorded case for it |
| server wiring: registry prefers Rust ports, kill switch | done 2026-12-05 (server 984117c1): `rust/core/src/source/rust_ports.rs` registers HentaiFox (5 langs) and Comix at boot under their original ids; path deps on this repo (git dep fails on Windows path length); live smoke test not run |
| wave 1: zeistmanga (cases: ar/manhatok, pt/duoscans) | claimed by opencode agent 2026-12-05, worktree ext-wt/zeistmanga, branch rust/zeistmanga |
| wave 1: mangacatalog (cases: en/readichithewitchmangaonline, en/readberserkmanga) | claimed by opencode agent 2026-12-05, worktree ext-wt/mangacatalog, branch rust/mangacatalog |
| wave 1: yiimanga (cases: en/manhwaddict, en/yaoiscanme) | claimed by opencode agent 2026-12-05, worktree ext-wt/yiimanga, branch rust/yiimanga |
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
