use std::fmt::Write;
use std::path::PathBuf;

use serde::Deserialize;
use sha2::{Digest, Sha256};
use suwayomi_source_api::SourceError;

#[derive(Debug, Clone, Default)]
pub struct Request {
    pub method: String,
    pub url: String,
    pub headers: Vec<(String, String)>,
    pub body: Option<Vec<u8>>,
}

impl Request {
    #[must_use]
    pub fn get(url: impl Into<String>) -> Self {
        Self {
            method: "GET".to_owned(),
            url: url.into(),
            ..Self::default()
        }
    }

    #[must_use]
    pub fn post(url: impl Into<String>, body: Vec<u8>) -> Self {
        Self {
            method: "POST".to_owned(),
            url: url.into(),
            body: Some(body),
            ..Self::default()
        }
    }

    #[must_use]
    pub fn header(mut self, name: &str, value: impl Into<String>) -> Self {
        self.headers.push((name.to_owned(), value.into()));
        self
    }
}

#[derive(Debug, Clone)]
pub struct Response {
    pub code: u16,
    pub url: String,
    pub headers: Vec<(String, String)>,
    pub body: Vec<u8>,
}

impl Response {
    #[must_use]
    pub fn header(&self, name: &str) -> Option<&str> {
        self.headers
            .iter()
            .find(|(key, _)| key.eq_ignore_ascii_case(name))
            .map(|(_, value)| value.as_str())
    }

    #[must_use]
    pub fn text(&self) -> String {
        String::from_utf8_lossy(&self.body).into_owned()
    }

    #[must_use]
    pub fn is_success(&self) -> bool {
        (200..300).contains(&self.code)
    }

    pub fn success(self) -> Result<Self, SourceError> {
        if self.is_success() {
            Ok(self)
        } else {
            Err(SourceError::Http { code: self.code })
        }
    }
}

#[derive(Debug, Clone)]
pub enum Net {
    Live(reqwest::Client),
    Tape(PathBuf),
}

#[derive(Deserialize)]
struct TapeMeta {
    url: String,
    code: u16,
    headers: Vec<(String, String)>,
}

impl Net {
    pub fn live(user_agent: &str) -> Result<Self, SourceError> {
        reqwest::Client::builder()
            .user_agent(user_agent)
            .cookie_store(true)
            .build()
            .map(Self::Live)
            .map_err(|error| SourceError::Other(error.to_string()))
    }

    pub async fn send(&self, request: Request) -> Result<Response, SourceError> {
        match self {
            Self::Live(client) => live(client, request).await,
            Self::Tape(dir) => tape(dir, &request),
        }
    }
}

async fn live(client: &reqwest::Client, request: Request) -> Result<Response, SourceError> {
    let method = reqwest::Method::from_bytes(request.method.as_bytes())
        .map_err(|error| SourceError::Other(error.to_string()))?;
    let mut builder = client.request(method, &request.url);
    for (name, value) in &request.headers {
        builder = builder.header(name, value);
    }
    if let Some(body) = request.body {
        builder = builder.body(body);
    }
    let response = builder.send().await.map_err(|error| SourceError::Io {
        host_unreachable: error.is_connect(),
    })?;
    let code = response.status().as_u16();
    let url = response.url().to_string();
    let headers = response
        .headers()
        .iter()
        .map(|(name, value)| {
            (
                name.as_str().to_owned(),
                String::from_utf8_lossy(value.as_bytes()).into_owned(),
            )
        })
        .collect();
    let body = response
        .bytes()
        .await
        .map_err(|_| SourceError::Io {
            host_unreachable: false,
        })?
        .to_vec();
    Ok(Response {
        code,
        url,
        headers,
        body,
    })
}

#[must_use]
pub fn tape_name(request: &Request) -> String {
    let mut digest = Sha256::new();
    digest.update(format!("{} {}\n", request.method, request.url).as_bytes());
    if let Some(body) = &request.body {
        digest.update(body);
    }
    let hex = digest
        .finalize()
        .iter()
        .take(8)
        .fold(String::new(), |mut hex, byte| {
            let _ = write!(hex, "{byte:02x}");
            hex
        });
    let host = request
        .url
        .split("://")
        .nth(1)
        .and_then(|rest| rest.split(['/', '?', '#']).next())
        .unwrap_or_default();
    format!("{host}-{hex}")
}

fn tape(dir: &std::path::Path, request: &Request) -> Result<Response, SourceError> {
    let name = tape_name(request);
    let missing = || SourceError::Io {
        host_unreachable: false,
    };
    let meta = std::fs::read_to_string(dir.join(format!("{name}.json"))).map_err(|_| {
        SourceError::Other(format!(
            "tape: no recording for {} {}",
            request.method, request.url
        ))
    })?;
    let meta: TapeMeta = serde_json::from_str(&meta).map_err(|_| missing())?;
    let body = std::fs::read(dir.join(format!("{name}.body"))).map_err(|_| missing())?;
    Ok(Response {
        code: meta.code,
        url: meta.url,
        headers: meta.headers,
        body,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[derive(Deserialize)]
    struct Recorded {
        method: String,
        request: String,
    }

    #[test]
    fn tape_names_match_the_host_recordings() {
        let dir =
            std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../record/hentaifox/en/tape");
        let mut checked = 0;
        for entry in std::fs::read_dir(&dir).unwrap().filter_map(Result::ok) {
            let path = entry.path();
            if path.extension().is_none_or(|ext| ext != "json") {
                continue;
            }
            let meta: Recorded =
                serde_json::from_str(&std::fs::read_to_string(&path).unwrap()).unwrap();
            if meta.method != "GET" {
                continue;
            }
            let stem = path.file_stem().unwrap().to_string_lossy().into_owned();
            assert_eq!(tape_name(&Request::get(meta.request)), stem);
            checked += 1;
        }
        assert!(checked > 5);
    }
}
