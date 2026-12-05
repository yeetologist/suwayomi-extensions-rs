use std::collections::HashSet;
use std::sync::LazyLock;

use ext_common::api::{Page, SChapter, SManga, SourceError, UpdateStrategy};
use regex::Regex;
use scraper::ElementRef;
use serde::{Deserialize, Serialize};
use serde_json::{Map, Value, json};

use crate::html::{Document, own_text, text};
use crate::sites::{Quirk, Site};
use crate::{date, error, markdown, protector};

static WORDPRESS_SIZE: LazyLock<Option<Regex>> =
    LazyLock::new(|| Regex::new(r"-\d+x\d+(\.\w+)$").ok());

#[derive(Clone, Deserialize, Serialize)]
pub(crate) struct GenreRoute {
    pub(crate) name: String,
    pub(crate) slug: String,
    pub(crate) path: String,
}

pub(crate) fn document(input: &str, location: url::Url, site: &Site) -> Document {
    let selectors = [
        site.archive_selector.as_str(),
        &site.search_card_selector,
        &site.archive_url_selector,
        &site.manga_details_selector_title,
        &site.manga_details_selector_author,
        &site.manga_details_selector_artist,
        &site.manga_details_selector_status,
        &site.manga_details_selector_description,
        &site.manga_details_selector_thumbnail,
        &site.manga_details_selector_genre,
        &site.manga_details_selector_tag,
        &site.series_type_selector,
        &site.alt_name_selector,
        &site.chapter_list_selector,
        &site.chapter_url_selector,
        &site.chapter_date_selector,
        &site.page_list_parse_selector,
        &site.filter_genres_selector,
        &site.next_page_selector,
        site.archive_title_selector.as_deref().unwrap_or(""),
        site.chapter_name_selector.as_deref().unwrap_or(""),
    ];
    Document::new(input, location, &selectors)
}

fn nonblank(value: &str) -> bool {
    !value.trim().is_empty()
}

fn largest_srcset(value: &str) -> Option<String> {
    let candidates = value
        .split(',')
        .filter_map(|item| {
            let (url, descriptor) = item
                .trim()
                .split_once(char::is_whitespace)
                .unwrap_or((item.trim(), ""));
            if !url.starts_with("http://") && !url.starts_with("https://") {
                return None;
            }
            let size = descriptor
                .trim()
                .strip_suffix(['w', 'x'])
                .and_then(|size| size.parse::<f64>().ok())
                .filter(|size| size.is_finite());
            Some((url, size))
        })
        .collect::<Vec<_>>();
    candidates
        .iter()
        .filter_map(|&(url, size)| Some((url, size?)))
        .reduce(|a, b| if b.1 > a.1 { b } else { a })
        .map(|(url, _)| url)
        .or_else(|| candidates.iter().map(|(url, _)| *url).max())
        .map(str::to_owned)
}

fn image_url(doc: &Document, el: ElementRef<'_>, site: &Site) -> Option<String> {
    if site.quirks.contains(&Quirk::AbsoluteImageCandidates) {
        for attr in [
            "data-src",
            "data-lazy-src",
            "data-cfsrc",
            "data-manga-src",
            "src",
        ] {
            if let Some(value) = el.attr(attr).map(str::trim).filter(|val| !val.is_empty()) {
                if value.starts_with("http") {
                    return Some(value.to_owned());
                }
                break;
            }
        }
    }
    let attr = [
        "data-src",
        "data-lazy-src",
        "data-lzl-src",
        "data-cfsrc",
        "data-manga-src",
        "srcset",
    ]
    .into_iter()
    .find(|attr| el.attr(attr).is_some())
    .unwrap_or("src");
    let src = if attr == "srcset" {
        let raw = el.attr(attr)?.trim();
        let first = raw
            .split_once(char::is_whitespace)
            .map_or(raw, |(first, _)| first);
        let absolute = doc.base.join(first).ok()?.to_string();
        largest_srcset(&format!("{absolute}{}", &raw[first.len()..]))?
    } else {
        doc.url(el, attr).map_or_else(String::new, Into::into)
    };
    if site.quirks.contains(&Quirk::TrimImages)
        || site.quirks.contains(&Quirk::AbsoluteImageCandidates)
    {
        Some(src.trim().to_owned())
    } else {
        Some(src)
    }
}

fn thumbnail(doc: &Document, el: ElementRef<'_>, site: &Site, from_search: bool) -> Option<String> {
    let url = image_url(doc, el, site)?;
    if site.quirks.contains(&Quirk::OriginalThumbnailByContext) {
        let suffix = if from_search { "-193x278" } else { "-175x238" };
        return Some(url.replacen(suffix, "", 1));
    }
    if site.quirks.contains(&Quirk::OriginalThumbnails)
        && let Some(regex) = WORDPRESS_SIZE.as_ref()
    {
        return Some(regex.replace(&url, "$1").into_owned());
    }
    Some(url)
}

pub(crate) fn memo(path: &str, genres: &[GenreRoute], id: Option<&str>) -> Map<String, Value> {
    let mut memo = Map::new();
    memo.insert("path".to_owned(), json!(path));
    if !genres.is_empty() {
        memo.insert("genres".to_owned(), json!(genres));
    }
    if let Some(id) = id {
        memo.insert("id".to_owned(), json!(id));
    }
    memo
}

pub(crate) fn manga_id(doc: &Document) -> Option<String> {
    for (css, attr) in [
        ("[id^=manga-chapters-holder]", "data-id"),
        ("input.rating-post-id", "value"),
        ("a[data-post]", "data-post"),
    ] {
        if let Some(id) = doc
            .first(css)
            .and_then(|el| el.attr(attr))
            .filter(|id| nonblank(id))
        {
            return Some(id.to_owned());
        }
    }
    let url = doc.url(doc.first("link[rel=shortlink]")?, "href")?;
    url.query_pairs()
        .find(|(key, val)| key == "p" && nonblank(val))
        .map(|(_, val)| val.into_owned())
}

fn archive_entry(
    doc: &Document,
    site: &Site,
    item: ElementRef<'_>,
    id: Option<&str>,
) -> Option<SManga> {
    let link = doc.inside(item, &site.archive_url_selector)?;
    let url = doc.url(link, "href")?;
    let title = site
        .archive_title_selector
        .as_deref()
        .and_then(|css| doc.inside(item, css))
        .map_or_else(|| text(link), text);
    let thumb_el = if site.quirks.contains(&Quirk::ArchiveThumbnailWithoutEio) {
        doc.inside(item, "img:not([data-eio])")
            .or_else(|| doc.inside(item, "img"))
    } else {
        doc.inside(item, "img")
    };
    Some(SManga {
        url: id.unwrap_or(url.path()).to_owned(),
        title: Some(title),
        thumbnail_url: thumb_el.and_then(|el| thumbnail(doc, el, site, true)),
        memo: memo(url.path(), &[], None),
        ..SManga::default()
    })
}

pub(crate) fn archive(doc: &Document, site: &Site) -> Vec<SManga> {
    doc.all(&site.archive_selector)
        .into_iter()
        .filter_map(|item| {
            let id = if site.supports_post_id {
                Some(
                    item.attr("data-post-id")
                        .filter(|id| nonblank(id))
                        .or_else(|| {
                            if site.quirks.contains(&Quirk::PostIdFromDataId) {
                                item.attr("data-id").filter(|id| nonblank(id))
                            } else {
                                doc.inside(item, "[data-post-id]")
                                    .and_then(|el| el.attr("data-post-id"))
                                    .filter(|id| nonblank(id))
                            }
                        })?,
                )
            } else {
                None
            };
            archive_entry(doc, site, item, id)
        })
        .collect()
}

pub(crate) fn search_cards(doc: &Document, site: &Site) -> Vec<SManga> {
    doc.all(&site.search_card_selector)
        .into_iter()
        .filter_map(|item| archive_entry(doc, site, item, None))
        .collect()
}

fn genre_route(doc: &Document, el: ElementRef<'_>) -> Option<GenreRoute> {
    let href = doc.url(el, "href")?;
    let path = href.path();
    let slug = path
        .trim_end_matches('/')
        .rsplit('/')
        .next()
        .filter(|slug| !slug.is_empty())?;
    Some(GenreRoute {
        name: text(el),
        slug: slug.to_owned(),
        path: path.to_owned(),
    })
}

pub(crate) fn filter_genres(doc: &Document, site: &Site) -> Vec<GenreRoute> {
    let prefix = format!("/{}/", site.genre_directory);
    let mut seen = HashSet::new();
    let Ok(anchor) = scraper::Selector::parse("a[href]") else {
        return Vec::new();
    };
    doc.all(&site.filter_genres_selector)
        .into_iter()
        .flat_map(|el| el.select(&anchor))
        .filter(|el| el.attr("href").is_some_and(|href| href.contains(&prefix)))
        .filter_map(|el| genre_route(doc, el))
        .filter(|route| nonblank(&route.name) && seen.insert(route.slug.clone()))
        .collect()
}

fn updating(value: &str) -> bool {
    let value = value.to_lowercase();
    value.contains("updating") || value.contains("atualizando")
}

fn names(doc: &Document, css: &str) -> Option<String> {
    let names = doc
        .all(css)
        .into_iter()
        .map(text)
        .filter(|name| !name.is_empty() && !updating(name))
        .collect::<Vec<_>>()
        .join(", ");
    (!names.is_empty()).then_some(names)
}

const STATUSES: [(i32, &[&str]); 4] = [
    (
        2,
        &[
            "completed",
            "completo",
            "completado",
            "concluído",
            "concluido",
            "finalizado",
            "achevé",
            "terminé",
            "hoàn thành",
            "مكتملة",
            "مكتمل",
            "已完结",
            "tamamlandı",
            "đã hoàn thành",
            "завершено",
            "tamamlanan",
            "complété",
        ],
    ),
    (
        1,
        &[
            "ongoing",
            "on going",
            "updating",
            "продолжается",
            "em lançamento",
            "em andamento",
            "en cours",
            "ativo",
            "lançando",
            "đang tiến hành",
            "còn nữa",
            "devam ediyor",
            "in corso",
            "in arrivo",
            "مستمرة",
            "مستمر",
            "en curso",
            "emision",
            "curso",
            "en marcha",
            "publicandose",
            "publicándose",
            "en emision",
            "连载中",
            "đang làm",
            "em postagem",
            "devam eden",
            "em progresso",
            "atualizações semanais",
            "виходить",
            "đang ra",
        ],
    ),
    (
        6,
        &[
            "on hold",
            "hiatus",
            "pausado",
            "en espera",
            "durduruldu",
            "beklemede",
            "đang chờ",
            "متوقف",
            "en pause",
            "заморожено",
            "en attente",
            "tạm dừng",
        ],
    ),
    (
        5,
        &[
            "canceled",
            "cancelled",
            "cancelado",
            "iptal edildi",
            "đã hủy",
            "ملغي",
            "abandonné",
            "заброшено",
            "annulé",
        ],
    ),
];

fn status(value: &str, site: &Site) -> i32 {
    let value = value.to_lowercase();
    if let Some(id) = STATUSES.iter().find_map(|(id, options)| {
        options
            .iter()
            .any(|option| value.contains(option))
            .then_some(*id)
    }) {
        return id;
    }
    if site.quirks.contains(&Quirk::VietnameseOngoingStatus) && value.contains("đang dịch") {
        return 1;
    }
    if site.quirks.contains(&Quirk::PortugueseStatusAliases) {
        if value.contains("hiato") {
            return 6;
        }
        if value.contains("dropado") {
            return 5;
        }
    }
    0
}

pub(crate) fn details(
    doc: &Document,
    site: &Site,
    id: &str,
    preserve_url: Option<&str>,
) -> Result<SManga, SourceError> {
    let path = doc.location.path();
    let legacy = preserve_url.filter(|url| !crate::numeric(url));
    let title = doc
        .first(&site.manga_details_selector_title)
        .map(own_text)
        .ok_or_else(|| error("Missing manga title"))?;
    let alternative = doc
        .first(&site.alt_name_selector)
        .map(own_text)
        .filter(|alt| alt != &title && !updating(alt));
    let genres: Vec<_> = doc
        .all(&site.manga_details_selector_genre)
        .into_iter()
        .filter_map(|el| genre_route(doc, el))
        .collect();
    let mut seen = HashSet::new();
    let genre = genres
        .iter()
        .map(|route| route.name.clone())
        .chain(
            doc.all(&site.manga_details_selector_tag)
                .into_iter()
                .map(text),
        )
        .chain(
            doc.first(&site.series_type_selector)
                .map(text)
                .filter(|value| !value.is_empty()),
        )
        .filter(|name| seen.insert(name.to_lowercase()))
        .collect::<Vec<_>>()
        .join(", ");
    Ok(SManga {
        url: if site.supports_post_id {
            legacy.unwrap_or(id)
        } else {
            path
        }
        .to_owned(),
        title: Some(title),
        author: names(doc, &site.manga_details_selector_author),
        artist: names(doc, &site.manga_details_selector_artist),
        description: markdown::description(
            doc,
            &site.manga_details_selector_description,
            alternative.as_deref(),
        ),
        thumbnail_url: doc
            .first(&site.manga_details_selector_thumbnail)
            .and_then(|el| thumbnail(doc, el, site, false)),
        status: doc
            .all(&site.manga_details_selector_status)
            .last()
            .map_or(0, |el| status(&text(*el), site)),
        genre: nonblank(&genre).then_some(genre),
        memo: memo(path, &genres, legacy.map(|_| id)),
        initialized: true,
        update_strategy: if site.quirks.contains(&Quirk::OnlyFetchOnce) {
            UpdateStrategy::OnlyFetchOnce
        } else {
            UpdateStrategy::AlwaysUpdate
        },
    })
}

pub(crate) fn chapters(
    doc: &Document,
    site: &Site,
    path: &str,
    now: i64,
    hide_premium: bool,
) -> Vec<SChapter> {
    let selector = if hide_premium {
        "li.wp-manga-chapter:not(.premium-block)"
    } else {
        &site.chapter_list_selector
    };
    let mut list: Vec<SChapter> = doc
        .all(selector)
        .into_iter()
        .filter_map(|el| {
            let link = doc.inside(el, &site.chapter_url_selector)?;
            let href = link.attr("href")?.trim();
            if href.starts_with('#') || href.starts_with("javascript:") {
                return None;
            }
            let url = doc.url(link, "href")?;
            let slug = url
                .path()
                .trim_end_matches('/')
                .rsplit('/')
                .next()
                .filter(|slug| !slug.is_empty())?;
            let name = site
                .chapter_name_selector
                .as_deref()
                .and_then(|css| doc.inside(el, css))
                .map_or_else(|| text(link), text);
            let date_upload = if site.quirks.contains(&Quirk::UnsetChapterDates) {
                0
            } else {
                let date = doc
                    .inside(el, "img:not(.thumb)")
                    .and_then(|img| img.attr("alt"))
                    .filter(|value| nonblank(value))
                    .or_else(|| {
                        doc.inside(el, "span a")
                            .and_then(|a| a.attr("title"))
                            .filter(|value| nonblank(value))
                    })
                    .map(str::to_owned)
                    .or_else(|| doc.inside(el, &site.chapter_date_selector).map(text));
                date.map_or(0, |date| {
                    date::parse(
                        &date,
                        &site.chapter_date_format,
                        &site.chapter_date_locale,
                        now,
                    )
                })
            };
            Some(SChapter {
                url: slug.to_owned(),
                name,
                chapter_number: -1.0,
                date_upload,
                memo: Map::from_iter([("mangaPath".to_owned(), json!(path))]),
                ..SChapter::default()
            })
        })
        .collect();
    if site.quirks.contains(&Quirk::RawChaptersByLanguage) {
        list.retain(|chapter| match site.lang.as_str() {
            "en" => !chapter.name.ends_with(" raw"),
            "ko" => chapter.name.ends_with(" raw"),
            _ => false,
        });
    }
    if site.quirks.contains(&Quirk::ReverseChapters) {
        list.reverse();
    }
    if site.quirks.contains(&Quirk::SpanishOneshotAndVideoNotice) && list.len() == 1 {
        "Capítulo".clone_into(&mut list[0].name);
    }
    list
}

pub(crate) fn pages(doc: &Document, site: &Site) -> Result<Vec<Page>, SourceError> {
    if let Some(script) = doc.first("#chapter-protector-data") {
        return Ok(protector::images(script)?
            .into_iter()
            .enumerate()
            .map(|(index, image)| page(index, doc, image))
            .collect());
    }
    let pages: Vec<_> = doc
        .all(&site.page_list_parse_selector)
        .into_iter()
        .enumerate()
        .filter_map(|(index, el)| {
            let img = doc.inside(el, "img")?;
            Some(page(index, doc, image_url(doc, img, site)?))
        })
        .collect();
    if pages.is_empty() && doc.first(".content-blocked.login-required").is_some() {
        return Err(error("Log in to the site in WebView to read this chapter"));
    }
    if pages.is_empty()
        && site.quirks.contains(&Quirk::SpanishOneshotAndVideoNotice)
        && doc.first(".reading-content iframe").is_some()
    {
        return Err(error("No se admiten vídeos"));
    }
    Ok(pages)
}

fn page(index: usize, doc: &Document, image: String) -> Page {
    Page {
        index: i32::try_from(index).unwrap_or(i32::MAX),
        url: doc.location.to_string(),
        image_url: Some(image),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn srcset_prioritizes_the_largest_explicit_descriptor() {
        assert_eq!(
            largest_srcset("https://a/large, https://a/small 320w, https://a/middle 640w")
                .as_deref(),
            Some("https://a/middle")
        );
    }

    #[test]
    fn status_uses_kotlin_substring_order() {
        let default = crate::sites::site("arbxcomix").unwrap();
        assert_eq!(status("Manga COMPLETED / ongoing", &default), 2);
        assert_eq!(status("em andamento", &default), 1);
    }
}
