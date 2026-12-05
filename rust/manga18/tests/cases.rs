use std::path::Path;
use std::sync::Arc;

use ext_common::{Net, run_cases};
use manga18::Manga18;

#[tokio::test]
async fn recorded_cases() {
    let manifest_dir = Path::new(env!("CARGO_MANIFEST_DIR"));
    let mut all_failures = Vec::new();
    for (site, lang, config) in [
        ("hanman18", "zh", manga18::sites::HANMAN18),
        ("eighteenporncomic", "en", manga18::sites::EIGHTEENPORNCOMIC),
    ] {
        let dir = manifest_dir.join("../record").join(site).join(lang);
        let tape_dir = dir.join("tape");
        let failures = run_cases(&dir, |recorded_at| {
            Manga18::new(
                config,
                Net::Tape(tape_dir.clone()),
                Arc::new(move || recorded_at),
            )
        })
        .await
        .expect("run_cases failed");
        for failure in failures {
            eprintln!(
                "[{site}] FAIL {}\n  expected: {}\n  actual:   {}",
                failure.case, failure.expected, failure.actual
            );
            all_failures.push(format!("{site}/{}", failure.case));
        }
    }
    assert!(
        all_failures.is_empty(),
        "failed cases: {}",
        all_failures.join(", ")
    );
}
