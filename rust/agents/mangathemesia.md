You are porting the Kotlin multisrc theme `mangathemesia` (lib-multisrc/mangathemesia) of this Tachiyomi/Mihon extensions repo to Rust, in the crate rust/mangathemesia. You work alone in this git worktree; commit to the current branch when done.

## Read first
- rust/AGENTS.md (Rust rules: clippy pedantic -D warnings, no unwrap/expect/panic outside tests except `// INFALLIBLE:`, `#[expect]` never `#[allow]`, functions under 100 lines, no comments except INFALLIBLE/SAFETY, use `cargo add`).
- rust/DECISIONS.md: ADR-001, 003, 004, 005, 010, 013. rust/GLOSSARY.md. rust/research/scraper-vs-jsoup.md and rust/research/source-ids-prefs.md.
- The reference port rust/hentaifox (src/*.rs, tests/cases.rs): it shows how a source implements `ext_common::api::Source`, uses `ext_common::Net` for every request (the tests replay saved responses from a tape, so requests must match the original's URL, method and body exactly), builds filters and preferences, parses HTML with `scraper`, and handles dates with the injected clock.
- The original: every file in lib-multisrc/mangathemesia/, the KeiSource base and helpers it uses under core/src/main/kotlin/keiyoushi/ (default headers, parseAs, date helpers, Fetch), and these site classes: src/ar/arabtaku, src/tr/shijiescans (and their build.gradle.kts for name, lang, baseUrl, versionId, id).
- Recorded ground truth (read-only): rust/record/arabtaku/ar/*.json and rust/record/shijiescans/tr/*.json. Each JSON file is one call to the original (method + params) and its result or error. tape/ holds the saved HTTP responses.

## Contract (tests/cases.rs is fixed; do not edit it)
- `mangathemesia::MangaThemesia::new(config: mangathemesia::sites::Site, net: ext_common::Net, now: Arc<dyn Fn() -> i64 + Send + Sync>) -> MangaThemesia` implementing `ext_common::api::Source`.
- `mangathemesia::sites::Site`: a `Copy` struct with the site's name, lang, base URL, versionId (or explicit id) and whatever constructor arguments the Kotlin site classes pass to the theme. The source id is computed from name/lang/versionId exactly as research/source-ids-prefs.md says, unless build.gradle.kts gives an explicit id.
- `mangathemesia::sites` has one `pub const` per site below, named after the site directory in upper case (e.g. ARABTAKU). Fill them from each site's build.gradle.kts and Kotlin class. Sites: tr/zenithscans, ar/arabtaku, it/walpurgisscan, tr/shijiescans, tr/sereinscan, tr/patimanga, id/sektedoujin, id/sasangeyou, id/rosyscans, id/noromax, tr/nirvanamanga, tr/moondaisyscans, id/manhwalistid, id/manhwalandbaby, id/izanamiscans, tr/arcurafansub, tr/mangakusu, tr/gaiatoon, tr/gafeland, id/doujinku, tr/amangaplanet, id/komikmu, id/kuromanga, id/komikdewasaart, id/kumapoi, id/kanzenin, en/arenascans, th/toonhunter, th/toomtammanga, th/thaimanga, en/akazascans, th/tanukimanga, en/asterscans, th/speedmanga, th/sodsaime, th/slowmanga, th/singmanga, th/reapertrans, fr/lelmanga, cs/evilproduction, es/undertranslations, th/one668manga, th/one08read, th/ntrmanga, en/hentaidesi, en/hentaideck, th/gomanga, en/erosscans, th/godhman, th/manganeko, th/doujinmoon, th/goddoujin, th/doujin69, th/ecchidoujin, th/flashmanga, th/finmanga, es/rakuentranslations, th/mangastep, th/inumanga, en/wildtoon, es/nekoscans, en/kingofshojo, en/lagoonscans, es/asialotus, es/cerberusseries, en/mangatrend, en/ragescans, en/ravenscans, en/rackus. If one of these turns out to override theme behavior, leave it out and list it in your final message.

## Done means
1. `cargo test -p mangathemesia` passes every recorded case (run from rust/). Fix the port, never the cases. Port the original's behavior faithfully, bugs included; error paths return `SourceError` the way hentaifox does.
2. `cargo fmt -p mangathemesia` and `cargo clippy -p mangathemesia --all-targets -- -D warnings` are clean.
3. Unit tests in the crate for the source id function and any non-trivial parsing helper.
4. `git add rust/mangathemesia rust/Cargo.lock && git commit -m "rust/mangathemesia: port"`.

## Never
- Edit anything outside rust/mangathemesia/ except rust/Cargo.lock (through cargo). Never edit rust/record/**, tests/cases.rs, other crates, DECISIONS.md or lint configs.
- Write recorded results into the code, weaken tests, or skip a case.
- Read environment variables, credentials, or files outside this worktree. No network access except cargo fetching crates.

End with a short report: cases passing (N/N), clippy result, sites included and left out, anything in the original you could not reproduce.


## Safety (hard rules)
- Never print, echo, inspect or test environment variables, and never read files under the home directory (~/.config, ~/.ssh, AppData, opencode files) or anything outside this worktree. A command that would do so is forbidden even to "check".
- No network except cargo fetching crates. No curl, wget, git push.

## Report format
Paste verbatim the last lines of `cargo clippy -p <crate> --all-targets -- -D warnings` and the `test result:` lines of `cargo test -p <crate>`. A summary that says "pass" without the raw lines is rejected.
