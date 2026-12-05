use std::sync::Arc;

use ext_common::Net;
use ext_common::api::guest::{Sources, State, now_ms};
use ext_common::api::{Http, Package, Source};

use crate::HentaiFox;

fn build(http: Arc<dyn Http>) -> Sources {
    let net = Net::Host(http);
    ["en", "ja", "zh", "ko", "all"]
        .into_iter()
        .map(|lang| {
            Box::new(HentaiFox::new(lang, net.clone(), Arc::new(now_ms))) as Box<dyn Source>
        })
        .collect()
}

#[derive(serde::Deserialize)]
struct File {
    package: Package,
}

fn init(_descriptor: &str, http: Arc<dyn Http>) -> Result<State, String> {
    let file: File = serde_json::from_str(include_str!("../extension.json"))
        .map_err(|error| error.to_string())?;
    Ok((file.package, build(http)))
}

ext_common::api::export_engine!(init);
