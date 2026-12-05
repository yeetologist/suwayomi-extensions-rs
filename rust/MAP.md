# Extensions to Rust: map

Goal: Rust ports of extensions so the server runs no JVM (server ADR-023). Decisions: [DECISIONS.md](DECISIONS.md) ADR-001..008. Terms: [GLOSSARY.md](GLOSSARY.md). Research: research/.

## Units
| Unit | State |
|---|---|
| server: source-api crate (server ADR-024) | done (server c192d9a6) |
| recording: host record/replay of site responses (ADR-003) | done: 59 cases (hentaifox en/all, comix en), replay 59/59 four times |
| hentaifox | done 2026-12-05: 33/33 recorded cases (en, all), clippy pedantic clean, mutation check fails as it should; not yet wired into the server |
| comix | done 2026-12-05: 23/23 recorded cases, 3 unit tests (signing, decrypt), rquickjs + TS shims; WAF challenge returns an error (ADR-006), no recorded case for it |

## Checkpoints
After hentaifox, after comix (ADR-007).

## Out of scope
Every other extension; other galleryadults sites; Turnstile solving.
