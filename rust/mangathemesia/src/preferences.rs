use ext_common::api::{PrefValue, Preference, SourceError};
use url::Url;

use crate::Preferences;
use crate::html::error;
use crate::sites::{Quirk, Site};

#[derive(Clone, Copy)]
enum Setting {
    Base,
    Dynamic,
    Paid,
}

fn settings(site: &Site) -> Vec<Setting> {
    let mut settings = Vec::new();
    if site.custom_base_url {
        settings.push(Setting::Base);
    }
    if site.has(Quirk::VariableSlug) {
        settings.push(Setting::Dynamic);
    }
    if site.has_paid_chapters() {
        settings.push(Setting::Paid);
    }
    settings
}

impl Preferences {
    pub fn list(&self, site: &Site) -> Vec<Preference> {
        settings(site).into_iter().map(|setting| match setting {
            Setting::Base => self.base_preference(&site.lang),
            Setting::Dynamic => switch(
                "pref_auto_random_url",
                "Automatically update dynamic URLs",
                "Automatically update random numbers in manga URLs.\nHelps mitigating HTTP 404 errors during update and \"in library\" marks when browsing.\nNote: This setting may require clearing database in advanced settings and migrating all manga to the same source.",
                self.dynamic_urls.unwrap_or(true),
            ),
            Setting::Paid => switch(
                "pref_hide_paid_chapters",
                "Hide chapters which require a purchase",
                "Hide chapters which must be purchased using coins.\nYou might want to disable this if you want to be notified of paid chapters so that you can go purchase them.",
                self.hide_paid.unwrap_or(true),
            ),
        }).collect()
    }

    fn base_preference(&self, lang: &str) -> Preference {
        let (title, message) = match lang {
            "ar" => (
                "عنوان أساسي مخصص",
                "اترك الحقل فارغًا لاستخدام العنوان الافتراضي",
            ),
            "es" => (
                "URL base personalizada",
                "Dejar en blanco para usar la predeterminada",
            ),
            "pt-BR" => (
                "URL base personalizada",
                "Deixe em branco para usar a URL padrão",
            ),
            _ => ("Custom Base URL", "Leave blank to use the default URL."),
        };
        Preference::EditTextPreference {
            key: Some("pref_base_url".to_owned()),
            title: Some(title.to_owned()),
            summary: self.custom_base.clone(),
            visible: true,
            enabled: true,
            current_value: self.custom_base.clone(),
            default: Some(String::new()),
            dialog_title: Some(title.to_owned()),
            dialog_message: Some(message.to_owned()),
            text: self.custom_base.clone(),
        }
    }

    pub fn set(
        &mut self,
        site: &Site,
        position: usize,
        value: PrefValue,
    ) -> Result<bool, SourceError> {
        match (settings(site).get(position), value) {
            (Some(Setting::Dynamic), PrefValue::Bool(value)) => self.dynamic_urls = Some(value),
            (Some(Setting::Paid), PrefValue::Bool(value)) => self.hide_paid = Some(value),
            (Some(Setting::Base), PrefValue::Text(value)) => {
                let raw = value.trim().trim_end_matches('/');
                let base = if raw.is_empty() {
                    None
                } else {
                    let url = Url::parse(raw).map_err(|err| error(err.to_string()))?;
                    if !matches!(url.scheme(), "http" | "https") {
                        return Err(error("expected an HTTP or HTTPS base URL"));
                    }
                    Some(raw.to_owned())
                };
                let changed = self.custom_base != base;
                self.custom_base = base;
                return Ok(changed);
            }
            _ => {}
        }
        Ok(false)
    }
}

fn switch(key: &str, title: &str, summary: &str, value: bool) -> Preference {
    Preference::SwitchPreference {
        key: Some(key.to_owned()),
        title: Some(title.to_owned()),
        summary: Some(summary.to_owned()),
        visible: true,
        enabled: true,
        current_value: Some(value),
        default: true,
    }
}
