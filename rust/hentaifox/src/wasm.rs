use std::sync::Arc;

use ext_common::Net;
use ext_common::api::guest::{Header, Sources, now_ms};
use ext_common::api::{Http, Source};

use crate::HentaiFox;

const HEADER: Header = Header {
    pkg: "eu.kanade.tachiyomi.extension.all.hentaifox",
    name: "HentaiFox",
    lang: "all",
    version_code: 10,
    content_warning: 2,
};

fn build(http: Arc<dyn Http>) -> Sources {
    let net = Net::Host(http);
    ["en", "ja", "zh", "ko", "all"]
        .into_iter()
        .map(|lang| {
            Box::new(HentaiFox::new(lang, net.clone(), Arc::new(now_ms))) as Box<dyn Source>
        })
        .collect()
}

ext_common::api::export_extension!(HEADER, build);
