use std::sync::Arc;

use ext_common::Net;
use ext_common::api::Source;

#[test]
fn extension_json_lists_the_built_sources() {
    let file: serde_json::Value = serde_json::from_str(include_str!("../extension.json")).unwrap();
    let net = Net::Tape("unused".into());
    let listed: Vec<i64> = file["sources"]
        .as_array()
        .unwrap()
        .iter()
        .map(|source| source["id"].as_i64().unwrap())
        .collect();
    let built: Vec<i64> = ["en", "ja", "zh", "ko", "all"]
        .into_iter()
        .map(|lang| {
            hentaifox::HentaiFox::new(lang, net.clone(), Arc::new(|| 0))
                .info()
                .id
        })
        .collect();
    assert_eq!(listed, built);
}
