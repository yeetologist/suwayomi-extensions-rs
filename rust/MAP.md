# Extensions to Rust: map

Goal: Rust ports of every extension so the server runs no JVM (server ADR-023). Decisions: [DECISIONS.md](DECISIONS.md) ADR-001..016 (scope ADR-011, waves ADR-012, theme proof ADR-013, bulk agent ADR-015). Terms: [GLOSSARY.md](GLOSSARY.md). Research: research/.

## Units
| Unit | State |
|---|---|
| server: source-api crate (server ADR-024) | done (server c192d9a6) |
| recording: host record/replay of site responses (ADR-003) | done: 59 cases (hentaifox en/all, comix en), replay 59/59 four times |
| hentaifox | done 2026-12-05: 33/33 recorded cases (en, all), clippy pedantic clean, mutation check fails as it should; not yet wired into the server |
| comix | done 2026-12-05: 23/23 recorded cases, 3 unit tests (signing, decrypt), rquickjs + TS shims; WAF challenge returns an error (ADR-006), no recorded case for it |
| server wiring: registry prefers Rust ports, kill switch | open |
| wave 1: zeistmanga (cases: ar/manhatok, pt/duoscans) | open |
| wave 1: mangacatalog (cases: en/readichithewitchmangaonline, en/readberserkmanga) | open |
| wave 1: yiimanga (cases: en/manhwaddict, en/yaoiscanme) | open |
| wave 1: pizzareader (cases: fr/fmteam, it/phoenixscans) | open |
| wave 1: foolslide (cases: en/deathtollscans, it/nifteam) | open |
| wave 2: madara (230 sites, 99 with no overrides) | open |
| wave 2: mangathemesia (109 sites, 69 with no overrides) | open |

## Blocked (ADR-014)
(none yet)

## Checkpoints
After each wave (ADR-016).

## Out of scope for now
WebView, Turnstile and JS-engine extensions (last wave, ADR-011); sites that override theme code (later units).
