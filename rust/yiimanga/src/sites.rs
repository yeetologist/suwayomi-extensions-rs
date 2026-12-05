use md5::{Digest, Md5};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Site {
    pub name: &'static str,
    pub lang: &'static str,
    pub base_url: &'static str,
    pub version_id: i32,
    pub id: Option<i64>,
    pub manga_path: &'static str,
    pub search_param: &'static str,
    pub popular_path: Option<&'static str>,
    pub supports_filter_fetching: bool,
}

impl Site {
    const fn new(name: &'static str, base_url: &'static str, manga_path: &'static str) -> Self {
        Self {
            name,
            lang: "en",
            base_url,
            version_id: 1,
            id: None,
            manga_path,
            search_param: "s",
            popular_path: None,
            supports_filter_fetching: false,
        }
    }

    const fn search_param(mut self, value: &'static str) -> Self {
        self.search_param = value;
        self
    }

    const fn popular_path(mut self, value: &'static str) -> Self {
        self.popular_path = Some(value);
        self
    }

    const fn fetch_filters(mut self) -> Self {
        self.supports_filter_fetching = true;
        self
    }
}

/// The source id the Gradle plugin and the server compute for a source.
#[must_use]
pub fn source_id(name: &str, lang: &str, version_id: i32) -> i64 {
    let key = format!("{}/{lang}/{version_id}", name.to_lowercase());
    let digest = Md5::digest(key.as_bytes());
    let bytes = [
        digest[0], digest[1], digest[2], digest[3], digest[4], digest[5], digest[6], digest[7],
    ];
    i64::from_be_bytes(bytes) & i64::MAX
}

pub const YAOISCANME: Site =
    Site::new("YaoiScan (Unoriginal)", "https://yaoiscan.me", "read").search_param("q");

pub const HENTAI20LOL: Site = Site::new("Hentai20 (Unoriginal)", "https://hentai20.lol", "manga")
    .popular_path("manga-lists")
    .fetch_filters();

pub const FOURPORNCOMIC: Site = Site::new("4PornComic", "https://4porncomic.com", "comic")
    .search_param("q")
    .popular_path("porn-comics");

pub const MANHWADDICT: Site =
    Site::new("Manhwaddict", "https://manhwaddict.com", "manga").search_param("q");

pub const MANHWAONLINE: Site =
    Site::new("ManhwaOnline", "https://manhwaonline.org", "manga").popular_path("webtoons");

pub const MANHWAGALAXY: Site =
    Site::new("ManhwaGalaxy", "https://manhwagalaxy.com", "manhwa").search_param("q");

pub const MANHWA18TX: Site =
    Site::new("Manhwa18TX", "https://manhwa18tx.com", "manhwa").search_param("q");

pub const MYREADINGCOMIC: Site = Site::new("MyReadingComic", "https://myreadingcomic.com", "comic")
    .search_param("q")
    .popular_path("porn-comics");

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn source_ids_match_the_recorded_values() {
        assert_eq!(source_id("Manhwaddict", "en", 1), 562_792_527_363_909_585);
        assert_eq!(
            source_id("YaoiScan (Unoriginal)", "en", 1),
            2_975_409_305_226_490_397
        );
    }

    #[test]
    fn source_ids_match_the_gradle_plugin_formula() {
        assert_eq!(source_id("Comix", "en", 1), 7_537_715_367_149_829_912);
        assert_eq!(source_id("HentaiFox", "ja", 1), 8_640_201_438_684_762_638);
        assert_eq!(source_id("Comix", "en", 2), source_id("comix", "en", 2));
        assert!(source_id("Manhwaddict", "en", 1) >= 0);
    }

    fn fetches_filters(site: Site) -> bool {
        site.supports_filter_fetching
    }

    #[test]
    fn site_constants_carry_the_gradle_config() {
        assert_eq!(MANHWADDICT.name, "Manhwaddict");
        assert_eq!(MANHWADDICT.base_url, "https://manhwaddict.com");
        assert_eq!(MANHWADDICT.manga_path, "manga");
        assert_eq!(MANHWADDICT.search_param, "q");
        assert_eq!(MANHWADDICT.popular_path, None);
        assert!(!fetches_filters(MANHWADDICT));
        assert_eq!(HENTAI20LOL.popular_path, Some("manga-lists"));
        assert!(fetches_filters(HENTAI20LOL));
        assert_eq!(MANHWAONLINE.search_param, "s");
    }
}
