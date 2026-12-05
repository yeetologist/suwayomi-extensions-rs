use std::sync::Arc;

use ext_common::Net;
use ext_common::api::guest::{Header, Sources, now_ms};
use ext_common::api::{Http, Source};

use crate::Comix;

const HEADER: Header = Header {
    pkg: "eu.kanade.tachiyomi.extension.en.comix",
    name: "Comix",
    lang: "en",
    version_code: 68,
    content_warning: 1,
};

fn build(http: Arc<dyn Http>) -> Sources {
    vec![Box::new(Comix::new(Net::Host(http), Arc::new(now_ms))) as Box<dyn Source>]
}

ext_common::api::export_extension!(HEADER, build);
