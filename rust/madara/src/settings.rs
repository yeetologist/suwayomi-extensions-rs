use ext_common::api::{PrefValue, Preference};
use url::Url;

use crate::sites::{Quirk, Site};

pub(crate) struct Settings {
    pub(crate) base_url: String,
    mirror: usize,
    pub(crate) hide_premium: bool,
}

impl Settings {
    pub(crate) fn new(site: &Site) -> Self {
        Self {
            base_url: site.base_url.clone(),
            mirror: 0,
            hide_premium: true,
        }
    }

    pub(crate) fn preferences(&self, site: &Site) -> Vec<Preference> {
        let mut preferences = Vec::new();
        if site.custom_base_url {
            preferences.push(self.custom_url_preference(site));
        }
        if site.mirrors.len() > 1 {
            preferences.push(self.mirror_preference(site));
        }
        if site.quirks.contains(&Quirk::PremiumChapterPreference) {
            preferences.push(Preference::SwitchPreference {
                key: Some("hide_premium_chapters".to_owned()),
                title: Some("Hide premium chapters".to_owned()),
                summary: Some("Restart the app to apply changes".to_owned()),
                visible: true,
                enabled: true,
                current_value: Some(self.hide_premium),
                default: true,
            });
        }
        preferences
    }

    pub(crate) fn set(&mut self, site: &Site, position: usize, value: PrefValue) {
        match (position, value) {
            (0, PrefValue::Text(value)) if site.custom_base_url => {
                if value.trim().is_empty() {
                    self.base_url.clone_from(&site.base_url);
                } else if let Ok(url) = Url::parse(value.trim())
                    && matches!(url.scheme(), "http" | "https")
                {
                    self.base_url = url.origin().ascii_serialization();
                }
            }
            (0, PrefValue::Text(value)) if site.mirrors.len() > 1 => {
                self.mirror = value
                    .parse::<usize>()
                    .unwrap_or(0)
                    .min(site.mirrors.len() - 1);
                self.base_url.clone_from(&site.mirrors[self.mirror]);
            }
            (position, PrefValue::Bool(value))
                if position == usize::from(site.custom_base_url || site.mirrors.len() > 1)
                    && site.quirks.contains(&Quirk::PremiumChapterPreference) =>
            {
                self.hide_premium = value;
            }
            _ => {}
        }
    }

    fn custom_url_preference(&self, site: &Site) -> Preference {
        let (title, dialog) = match site.lang.as_str() {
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
            "uk" => (
                "Домен",
                "Залиште пустим, щоб завантажити домен за замовчуванням",
            ),
            "vi" => ("Tên miền tùy chọn", "Bỏ trống để sử dụng giá trị mặc định"),
            "zh" => ("自定义基础 URL", "留空则使用默认 URL"),
            _ => ("Custom Base URL", "Leave blank to use the default URL."),
        };
        Preference::EditTextPreference {
            key: Some("overrideBaseUrl".to_owned()),
            title: Some(title.to_owned()),
            summary: Some(self.base_url.clone()),
            visible: true,
            enabled: true,
            current_value: Some(self.base_url.clone()),
            default: Some(site.base_url.clone()),
            dialog_title: Some(title.to_owned()),
            dialog_message: Some(dialog.to_owned()),
            text: None,
        }
    }

    fn mirror_preference(&self, site: &Site) -> Preference {
        let title = match site.lang.as_str() {
            "ar" => "الخادم البديل المفضل",
            "es" => "Dominio preferido",
            "pt-BR" => "Domínio preferido",
            _ => "Preferred Mirror",
        };
        Preference::ListPreference {
            key: Some("preferred_mirror".to_owned()),
            title: Some(title.to_owned()),
            summary: Some("%s".to_owned()),
            visible: true,
            enabled: true,
            current_value: Some(self.mirror.to_string()),
            default: Some("0".to_owned()),
            entries: site
                .mirrors
                .iter()
                .map(|value| {
                    Url::parse(value)
                        .ok()
                        .and_then(|url| url.host_str().map(str::to_owned))
                        .unwrap_or_else(|| value.clone())
                })
                .collect(),
            entry_values: (0..site.mirrors.len())
                .map(|index| index.to_string())
                .collect(),
        }
    }
}
