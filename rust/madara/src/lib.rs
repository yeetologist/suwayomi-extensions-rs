pub mod sites;

mod browse;
mod date;
mod html;
mod markdown;
mod parse;
mod protector;
mod settings;
#[cfg(target_arch = "wasm32")]
mod wasm;

use std::collections::VecDeque;
use std::fmt::Write;
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};

use async_trait::async_trait;
use ext_common::api::{
    Fetched, Filter, FilterChange, MangaUpdate, MangasPage, Page, PrefValue, Preference, SChapter,
    SManga, Source, SourceError, SourceInfo,
};
use ext_common::{Net, Request, Response};
use serde::Deserialize;
use serde_json::Value;
use tokio::sync::mpsc::Sender;
use url::Url;

use crate::browse::Browse;
use crate::html::Document;
use crate::parse::GenreRoute;
use crate::settings::Settings;
use crate::sites::{ChapterMode, Quirk, RateScope, Site};

type Clock = Arc<dyn Fn() -> i64 + Send + Sync>;

pub struct Madara {
    site: Site,
    info: SourceInfo,
    net: Net,
    now: Clock,
    genres: Mutex<Option<Vec<GenreRoute>>>,
    settings: Mutex<Settings>,
    dispatches: Mutex<VecDeque<Instant>>,
}

impl Madara {
    #[must_use]
    pub fn new(site: Site, net: Net, now: Clock) -> Self {
        let home = if site.quirks.contains(&Quirk::HtmlArchive) {
            site.base_url.clone()
        } else {
            format!(
                "{}/{}/?m_orderby=views",
                site.base_url, site.manga_sub_string
            )
        };
        let info = SourceInfo {
            id: site.id,
            name: site.name.clone(),
            lang: site.lang.clone(),
            display_name: format!("{} ({})", site.name, site.lang.to_uppercase()),
            base_url: Some(site.base_url.clone()),
            home_url: Some(home),
            supports_latest: site.supports_latest,
            is_configurable: site.custom_base_url
                || site.mirrors.len() > 1
                || site.quirks.contains(&Quirk::PremiumChapterPreference),
        };
        Self {
            settings: Mutex::new(Settings::new(&site)),
            dispatches: Mutex::new(VecDeque::new()),
            site,
            info,
            net,
            now,
            genres: Mutex::new(None),
        }
    }

    fn base_url(&self) -> String {
        self.settings.lock().map_or_else(
            |_| self.site.base_url.clone(),
            |settings| settings.base_url.clone(),
        )
    }

    fn hide_premium(&self) -> bool {
        self.site.quirks.contains(&Quirk::PremiumChapterPreference)
            && self
                .settings
                .lock()
                .is_ok_and(|settings| settings.hide_premium)
    }

    async fn send(&self, request: Request) -> Result<Response, SourceError> {
        if self.site.quirks.contains(&Quirk::RateLimited) && !matches!(self.net, Net::Tape(_)) {
            self.wait_for_slot(&request.url);
        }
        self.net.send(request).await
    }

    fn wait_for_slot(&self, request_url: &str) {
        let Some(rate) = self
            .site
            .rate_limit
            .filter(|rate| rate.permits > 0 && rate.seconds > 0)
        else {
            return;
        };
        let Ok(url) = url(request_url) else {
            return;
        };
        let applies = match rate.scope {
            RateScope::All => true,
            RateScope::ExcludeUploads => !url.path().starts_with("/wp-content/uploads/"),
            RateScope::SameHost => self
                .base()
                .is_ok_and(|base| base.host_str() == url.host_str()),
        };
        if !applies {
            return;
        }
        let period = Duration::from_secs(rate.seconds);
        loop {
            let wait = {
                let Ok(mut dispatches) = self.dispatches.lock() else {
                    return;
                };
                let now = Instant::now();
                while dispatches
                    .front()
                    .is_some_and(|first| now.duration_since(*first) >= period)
                {
                    dispatches.pop_front();
                }
                if dispatches.len() < rate.permits {
                    dispatches.push_back(now);
                    return;
                }
                dispatches
                    .front()
                    .map(|first| period.saturating_sub(now.duration_since(*first)))
            };
            if let Some(wait) = wait {
                std::thread::sleep(wait);
            }
        }
    }

    fn base(&self) -> Result<Url, SourceError> {
        url(&self.base_url())
    }

    fn resolve(&self, path: &str) -> Result<Url, SourceError> {
        self.base()?
            .join(path)
            .map_err(|err| error(err.to_string()))
    }

    fn archive_root(&self) -> String {
        format!("{}/{}/", self.base_url(), self.site.manga_sub_string)
    }

    fn admin_ajax(&self) -> String {
        format!("{}/wp-admin/admin-ajax.php", self.base_url())
    }

    async fn get_doc(&self, url: String) -> Result<Document, SourceError> {
        self.document(&self.send(Request::get(url)).await?.success()?)
    }

    async fn post_doc(
        &self,
        url: String,
        form: Form,
        referer: Option<&str>,
    ) -> Result<Document, SourceError> {
        self.document(&self.post(url, form, referer).await?.success()?)
    }

    async fn post(
        &self,
        url: String,
        form: Form,
        referer: Option<&str>,
    ) -> Result<Response, SourceError> {
        let mut request = Request::post(url, form.0.into_bytes())
            .header("Content-Type", "application/x-www-form-urlencoded")
            .header("X-Requested-With", "XMLHttpRequest");
        if let Some(referer) = referer {
            request = request.header("Referer", self.resolve(referer)?.as_str());
        }
        self.send(request).await
    }

    fn document(&self, response: &Response) -> Result<Document, SourceError> {
        Ok(parse::document(
            &response.text(),
            url(&response.url)?,
            &self.site,
        ))
    }

    fn post_url(&self, id: &str) -> Result<Url, SourceError> {
        let mut url = url(&format!("{}/", self.base_url()))?;
        let mut query = Form::new();
        query.add("post_type", "wp-manga");
        query.add("p", id);
        url.set_query(Some(query.as_str()));
        Ok(url)
    }

    fn manga_url(&self, manga: &SManga) -> Result<Url, SourceError> {
        if let Some(path) =
            manga_path(manga).or_else(|| (!numeric(&manga.url)).then_some(manga.url.as_str()))
            && let Ok(url) = self.resolve(path)
        {
            return Ok(url);
        }
        self.post_url(manga_id(manga).unwrap_or(&manga.url))
    }

    fn chapter_url(&self, chapter: &SChapter) -> Result<String, SourceError> {
        if chapter.url.contains('/') {
            return Err(error("Refresh the chapter list."));
        }
        let path = chapter
            .memo
            .get("mangaPath")
            .and_then(Value::as_str)
            .ok_or_else(|| error("Refresh the chapter list."))?;
        Ok(format!(
            "{}{}/{}/",
            self.base_url(),
            path.trim_end_matches('/'),
            chapter.url
        ))
    }

    async fn details_response(&self, manga: &SManga) -> Result<Response, SourceError> {
        let mut id = manga_id(manga).map(str::to_owned);
        if let Some(path) =
            manga_path(manga).or_else(|| (!numeric(&manga.url)).then_some(manga.url.as_str()))
        {
            let requested = self.resolve(path)?.to_string();
            let response = self.send(Request::get(&requested)).await?;
            if (200..300).contains(&response.code)
                && (response.url == requested || !self.site.supports_post_id)
            {
                return Ok(response);
            }
            if id.is_none() {
                id = parse::manga_id(&self.document(&response)?);
            }
        }
        let id = id.ok_or_else(|| error("Missing Madara post ID from redirection"))?;
        self.send(Request::get(self.post_url(&id)?.to_string()))
            .await?
            .success()
    }

    async fn details_document(&self, manga: &SManga) -> Result<Document, SourceError> {
        let response = self.details_response(manga).await?;
        self.track_view(&response).await;
        self.document(&response)
    }

    async fn manga_at(&self, url: &Url) -> Result<Option<SManga>, SourceError> {
        if url.host_str() != self.base()?.host_str() {
            return Ok(None);
        }
        let series = {
            let doc = self.get_doc(url.to_string()).await?;
            if doc.first("body.reading-manga").is_none() {
                return self.manga_from_document(&doc);
            }
            parse::manga_id(&doc)
        };
        let Some(series) = series else {
            return Ok(None);
        };
        let request =
            Request::get(self.post_url(&series)?.to_string()).header("Referer", url.as_str());
        let response = self.send(request).await?.success()?;
        self.manga_from_document(&self.document(&response)?)
    }

    fn manga_from_document(&self, doc: &Document) -> Result<Option<SManga>, SourceError> {
        if doc
            .first(&self.site.manga_details_selector_title)
            .map(html::own_text)
            .is_none_or(|title| title.trim().is_empty())
        {
            return Ok(None);
        }
        let id = if self.site.supports_post_id {
            let Some(id) = parse::manga_id(doc) else {
                return Ok(None);
            };
            id
        } else {
            String::new()
        };
        parse::details(doc, &self.site, &id, None).map(Some)
    }

    async fn fetch_chapters(&self, path: &str, id: &str) -> Result<Vec<SChapter>, SourceError> {
        let mut form = Form::new();
        let endpoint = match self.site.chapter_mode {
            ChapterMode::MangaPage => {
                return Err(error("Manga page is required for this chapter mode"));
            }
            ChapterMode::AdminAjax => {
                form.add("action", "manga_get_chapters");
                form.add("manga", id);
                self.admin_ajax()
            }
            ChapterMode::MangaAjax => self.chapter_ajax(path),
            ChapterMode::MangaAjaxPaginated => return self.paginated_chapters(path).await,
            ChapterMode::MangaAjaxQuery => {
                let slug = path
                    .trim_end_matches('/')
                    .rsplit('/')
                    .next()
                    .unwrap_or_default();
                form.add("manga-core", slug);
                form.add("manga_ajax", "1");
                form.add("maction", "get_chapters");
                format!("{}/index.php", self.base_url())
            }
        };
        let doc = self.post_doc(endpoint, form, Some(path)).await?;
        Ok(parse::chapters(
            &doc,
            &self.site,
            path,
            (self.now)(),
            self.hide_premium(),
        ))
    }

    fn chapter_ajax(&self, path: &str) -> String {
        format!(
            "{}{}/ajax/chapters/",
            self.base_url(),
            path.trim_end_matches('/')
        )
    }

    async fn paginated_chapters(&self, path: &str) -> Result<Vec<SChapter>, SourceError> {
        let mut result: Vec<SChapter> = Vec::new();
        let mut page = 1;
        loop {
            let endpoint = format!(
                "{}?{}={page}",
                self.chapter_ajax(path),
                self.site.chapter_ajax_paginated_param
            );
            let response = self.post(endpoint, Form::new(), Some(path)).await?;
            if response.code == 404 {
                break;
            }
            let doc = self.document(&response.success()?)?;
            let chapters =
                parse::chapters(&doc, &self.site, path, (self.now)(), self.hide_premium());
            if chapters.is_empty()
                || chapters.last().map(|chapter| &chapter.url)
                    == result.last().map(|chapter| &chapter.url)
            {
                break;
            }
            result.extend(chapters);
            page += 1;
        }
        Ok(result)
    }

    async fn update(
        &self,
        mut manga: SManga,
        chapters: Vec<SChapter>,
        fetch_details: bool,
        fetch_chapters: bool,
    ) -> Result<MangaUpdate, SourceError> {
        if !fetch_details && !fetch_chapters {
            return Err(error("Nothing to fetch"));
        }
        let id = if self.site.supports_post_id {
            manga_id(&manga)
        } else {
            Some("")
        };
        if fetch_chapters
            && self.site.chapter_mode != ChapterMode::MangaPage
            && let (Some(path), Some(id)) = (manga_path(&manga), id)
        {
            if !fetch_details {
                let chapters = self.fetch_chapters(path, id).await?;
                manga.initialized = true;
                return Ok(MangaUpdate { manga, chapters });
            }
            let details = async {
                let doc = self.details_document(&manga).await?;
                parse::details(&doc, &self.site, id, Some(&manga.url))
            };
            let (manga, chapters) = tokio::join!(details, self.fetch_chapters(path, id));
            return Ok(MangaUpdate {
                manga: manga?,
                chapters: chapters?,
            });
        }
        let (manga, path, id, chapters) = {
            let doc = self.details_document(&manga).await?;
            let id = id
                .map(str::to_owned)
                .or_else(|| parse::manga_id(&doc))
                .ok_or_else(|| error("Missing Madara post ID"))?;
            let path = doc.location.path().to_owned();
            let manga = parse::details(&doc, &self.site, &id, Some(&manga.url))?;
            let chapters = if fetch_chapters && self.site.chapter_mode == ChapterMode::MangaPage {
                parse::chapters(&doc, &self.site, &path, (self.now)(), self.hide_premium())
            } else {
                chapters
            };
            (manga, path, id, chapters)
        };
        let chapters = if fetch_chapters && self.site.chapter_mode != ChapterMode::MangaPage {
            self.fetch_chapters(&path, &id).await?
        } else {
            chapters
        };
        Ok(MangaUpdate { manga, chapters })
    }

    async fn track_view(&self, response: &Response) {
        if !self.site.send_view_count {
            return;
        }
        let Some(data) = self.document(response).ok().and_then(|doc| {
            let script = doc
                .first("script#wp-manga-js-extra")?
                .text()
                .collect::<String>();
            let (_, data) = script.split_once("var manga = ")?;
            serde_json::from_str::<ViewData>(data.rsplit_once(';').map_or(data, |(json, _)| json))
                .ok()
        }) else {
            return;
        };
        if data.enable_manga_view.as_deref() != Some("1") {
            return;
        }
        let Some(id) = data.manga_id.filter(|id| !id.trim().is_empty()) else {
            return;
        };
        let mut form = Form::new();
        form.add("action", "manga_views");
        form.add("manga", id);
        if let Some(chapter) = data.chapter_slug {
            form.add("chapter", chapter);
        }
        if let Some(nonce) = data.nonce.filter(|nonce| !nonce.trim().is_empty()) {
            form.add("nonce", nonce);
        }
        let _ = self
            .post(self.admin_ajax(), form, Some(&response.url))
            .await;
    }
}

#[derive(Deserialize)]
struct ViewData {
    enable_manga_view: Option<String>,
    manga_id: Option<String>,
    chapter_slug: Option<String>,
    nonce: Option<String>,
}

#[async_trait]
impl Source for Madara {
    fn info(&self) -> &SourceInfo {
        &self.info
    }

    async fn filters(&self) -> Result<Vec<Filter>, SourceError> {
        Ok(self.build_filters().await)
    }

    async fn preferences(&self) -> Result<Vec<Preference>, SourceError> {
        self.settings
            .lock()
            .map(|settings| settings.preferences(&self.site))
            .map_err(|_| error("Preferences unavailable"))
    }

    async fn set_preference(
        &self,
        position: usize,
        value: PrefValue,
    ) -> Result<Vec<Preference>, SourceError> {
        let mut settings = self
            .settings
            .lock()
            .map_err(|_| error("Preferences unavailable"))?;
        let previous_url = settings.base_url.clone();
        settings.set(&self.site, position, value);
        if settings.base_url != previous_url
            && let Ok(mut genres) = self.genres.lock()
        {
            *genres = None;
        }
        Ok(settings.preferences(&self.site))
    }

    async fn popular(&self, page: i32) -> Result<MangasPage, SourceError> {
        self.browse(page, Browse::Popular, "", &[]).await
    }

    async fn latest(&self, page: i32) -> Result<MangasPage, SourceError> {
        self.browse(page, Browse::Latest, "", &[]).await
    }

    async fn search(
        &self,
        page: i32,
        query: &str,
        filters: &[FilterChange],
    ) -> Result<MangasPage, SourceError> {
        if let Ok(url) = Url::parse(query)
            && matches!(url.scheme(), "https" | "http")
        {
            return Ok(MangasPage {
                mangas: self.manga_at(&url).await?.into_iter().collect(),
                has_next_page: false,
            });
        }
        self.browse(page, Browse::Search, query, filters).await
    }

    async fn manga_update(
        &self,
        manga: SManga,
        chapters: Vec<SChapter>,
        fetch_details: bool,
        fetch_chapters: bool,
    ) -> Result<MangaUpdate, SourceError> {
        self.update(manga, chapters, fetch_details, fetch_chapters)
            .await
    }

    async fn urls(
        &self,
        manga: Option<&SManga>,
        chapters: &[SChapter],
    ) -> Result<(Option<String>, Vec<Option<String>>), SourceError> {
        let manga = manga
            .and_then(|manga| self.manga_url(manga).ok())
            .map(Into::into);
        let chapters = chapters
            .iter()
            .map(|chapter| self.chapter_url(chapter).ok())
            .collect();
        Ok((manga, chapters))
    }

    async fn page_list(&self, chapter: &SChapter) -> Result<Vec<Page>, SourceError> {
        let chapter_url = self.chapter_url(chapter)?;
        let response = if self.site.quirks.contains(&Quirk::PostVerifiedChapter) {
            let mut form = Form::new();
            form.add("verified", "1");
            self.send(
                Request::post(&chapter_url, form.0.into_bytes())
                    .header("Content-Type", "application/x-www-form-urlencoded"),
            )
            .await?
            .success()?
        } else {
            self.send(Request::get(&chapter_url)).await?.success()?
        };
        let single = self.document(&response)?.first("#single-pager").is_some();
        let response = if single {
            let mut url = url(&chapter_url)?;
            url.query_pairs_mut().append_pair("style", "list");
            self.send(Request::get(url.to_string())).await?.success()?
        } else {
            response
        };
        self.track_view(&response).await;
        parse::pages(&self.document(&response)?, &self.site)
    }

    async fn image_url(&self, page: &Page) -> Result<String, SourceError> {
        page.image_url
            .clone()
            .ok_or_else(|| error("Missing image URL"))
    }

    async fn fetch_image(
        &self,
        page: &Page,
        progress: Option<Sender<i32>>,
    ) -> Result<Fetched, SourceError> {
        let image = self.image_url(page).await?;
        let mut request = Request::get(&image).header("Referer", &page.url);
        if self.site.quirks.contains(&Quirk::WordPressImageUserAgent)
            && url(&image).is_ok_and(|url| {
                url.host_str()
                    .is_some_and(|host| host.ends_with(".wordpress.com"))
            })
        {
            request = request.header("User-Agent", "Mozilla/5.0");
        }
        let response = self.send(request).await?.success()?.into_fetched();
        if let Some(progress) = progress {
            let _ = progress.send(100).await;
        }
        Ok(response)
    }

    async fn fetch_thumbnail(&self, url: &str) -> Result<Fetched, SourceError> {
        Ok(self
            .send(Request::get(url))
            .await?
            .success()?
            .into_fetched())
    }
}

fn url(value: &str) -> Result<Url, SourceError> {
    Url::parse(value).map_err(|err| error(err.to_string()))
}

fn error(message: impl Into<String>) -> SourceError {
    SourceError::Other(message.into())
}

fn numeric(value: &str) -> bool {
    value.chars().all(char::is_numeric)
}

fn manga_id(manga: &SManga) -> Option<&str> {
    if numeric(&manga.url) {
        Some(&manga.url)
    } else {
        manga.memo.get("id").and_then(Value::as_str)
    }
}

fn manga_path(manga: &SManga) -> Option<&str> {
    manga
        .memo
        .get("path")
        .and_then(Value::as_str)
        .filter(|path| *path != "/")
}

struct Form(String);

impl Form {
    fn new() -> Self {
        Self(String::new())
    }
    fn is_empty(&self) -> bool {
        self.0.is_empty()
    }
    fn as_str(&self) -> &str {
        &self.0
    }

    fn add(&mut self, name: &str, value: impl AsRef<str>) {
        if !self.0.is_empty() {
            self.0.push('&');
        }
        form_escape(&mut self.0, name);
        self.0.push('=');
        form_escape(&mut self.0, value.as_ref());
    }
}

fn form_escape(out: &mut String, input: &str) {
    for byte in input.bytes() {
        if byte.is_ascii_alphanumeric() || b"-._*".contains(&byte) {
            out.push(char::from(byte));
        } else {
            let _ = write!(out, "%{byte:02X}");
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn okhttp_form_preserves_order_and_escapes_values() {
        let mut form = Form::new();
        form.add("vars[s]", "a b+c~*");
        form.add("page", "0");
        assert_eq!(form.as_str(), "vars%5Bs%5D=a%20b%2Bc%7E*&page=0");
    }
}
