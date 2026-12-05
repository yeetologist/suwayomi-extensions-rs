# Handoff (2026-12-05, checkpoint after HentaiFox)

- State: [MAP.md](MAP.md). HentaiFox port done (rust/hentaifox, 33/33 recorded cases); Comix recorded (rust/record/comix, 23 cases), not started.
- Next unit: comix. Needs rquickjs plus a TypeScript shim built with bun and checked with biome (ADR-009), and research/comix-network.md.
- Not done: wiring Rust sources into the server (server ADR-023/024: the registry should prefer a Rust port, with a kill switch); live smoke tests.
- Known server bug: the host returns manga.url = null after a details fetch, and source-api SManga.url is a String, so JvmSource::manga_update with details fails to decode.
- Re-record: `python rust/record/record.py record <ext>` (needs the server jar and the extension host built with its HTTP tape); check with `replay` twice.
