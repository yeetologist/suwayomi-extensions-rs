import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import TextIO, TypedDict, cast

type JsonValue = (
    bool | int | float | str | list[JsonValue] | dict[str, JsonValue] | None
)
type JsonObject = dict[str, JsonValue]


class ExtConf(TypedDict):
    jar: str
    langs: list[str]
    query: str
    missing: dict[str, str]


HERE = Path(__file__).resolve().parent
SERVER = Path(os.environ.get("SUWAYOMI_SERVER", "D:/Documents/Github/Suwayomi-Server"))
SERVER_JAR = SERVER / "server/build/Suwayomi-Server-v2.4.2512.jar"
HOST_JAR = SERVER / "rust/extension-host/build/extension-host.jar"
SEP = ";" if os.name == "nt" else ":"

EXTS: dict[str, ExtConf] = {
    "hentaifox": {
        "jar": "tachiyomi-all.hentaifox-v1.6.22.jar",
        "langs": ["en", "all"],
        "query": "love",
        "missing": {"url": "/gallery/999999999/", "title": "missing"},
    },
    "comix": {
        "jar": "tachiyomi-en.comix-v1.6.68.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "/title/zzzzz-missing", "title": "missing"},
    },
    "manhatok": {
        "jar": "tachiyomi-ar.manhatok-v1.6.20.jar",
        "langs": ["ar"],
        "query": "love",
        "missing": {"url": "/2099/01/zzzz-missing.html", "title": "missing"},
    },
    "duoscans": {
        "jar": "tachiyomi-pt.duoscans-v1.6.19.jar",
        "langs": ["pt-BR"],
        "query": "love",
        "missing": {"url": "/2099/01/zzzz-missing.html", "title": "missing"},
    },
    "readichithewitchmangaonline": {
        "jar": "tachiyomi-en.readichithewitchmangaonline-v1.6.2.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {
            "url": "https://ww2.readichithewitch.com/manga/zzzz-missing/",
            "title": "missing",
        },
    },
    "readberserkmanga": {
        "jar": "tachiyomi-en.readberserkmanga-v1.6.2.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {
            "url": "https://readberserk.com/manga/zzzz-missing/",
            "title": "missing",
        },
    },
    "manhwaddict": {
        "jar": "tachiyomi-en.manhwaddict-v1.6.1.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "/manga/zzzz-missing/", "title": "missing"},
    },
    "yaoiscanme": {
        "jar": "tachiyomi-en.yaoiscanme-v1.6.1.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "/manga/zzzz-missing/", "title": "missing"},
    },
    "fmteam": {
        "jar": "tachiyomi-fr.fmteam-v1.6.10.jar",
        "langs": ["fr"],
        "query": "love",
        "missing": {"url": "/comics/zzzz-missing", "title": "missing"},
    },
    "phoenixscans": {
        "jar": "tachiyomi-it.phoenixscans-v1.6.10.jar",
        "langs": ["it"],
        "query": "love",
        "missing": {"url": "/comics/zzzz-missing", "title": "missing"},
    },
    "deathtollscans": {
        "jar": "tachiyomi-en.deathtollscans-v1.6.7.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "/series/zzzz-missing/", "title": "missing"},
    },
    "nifteam": {
        "jar": "tachiyomi-it.nifteam-v1.6.8.jar",
        "langs": ["it"],
        "query": "love",
        "missing": {"url": "/series/zzzz-missing/", "title": "missing"},
    },
    "arhentai": {
        "jar": "tachiyomi-ar.arhentai-v1.6.62.jar",
        "langs": ["ar"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "arabtaku": {
        "jar": "tachiyomi-ar.arabtaku-v1.6.2.jar",
        "langs": ["ar"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "shijiescans": {
        "jar": "tachiyomi-tr.shijiescans-v1.6.3.jar",
        "langs": ["tr"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "arbxcomix": {
        "jar": "tachiyomi-ar.arbxcomix-v1.6.62.jar",
        "langs": ["ar"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "azora": {
        "jar": "tachiyomi-ar.azora-v1.6.75.jar",
        "langs": ["ar"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "orionscans": {
        "jar": "tachiyomi-en.orionscans-v1.6.29.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "zinmanganet": {
        "jar": "tachiyomi-en.zinmanganet-v1.6.64.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "zinmangaart": {
        "jar": "tachiyomi-en.zinmangaart-v1.6.0.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "thebeginningaftertheendmangaonline": {
        "jar": "tachiyomi-en.thebeginningaftertheendmangaonline-v1.6.3.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "ruridragonmangaonline": {
        "jar": "tachiyomi-en.ruridragonmangaonline-v1.6.3.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "readmanga18": {
        "jar": "tachiyomi-en.readmanga18-v1.6.2.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "doctruyen5s": {
        "jar": "tachiyomi-vi.doctruyen5s-v1.6.1.jar",
        "langs": ["vi"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "guya": {
        "jar": "tachiyomi-en.guya-v1.6.2.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "hachirumi": {
        "jar": "tachiyomi-en.hachirumi-v1.6.2.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "hanman18": {
        "jar": "tachiyomi-zh.hanman18-v1.6.1.jar",
        "langs": ["zh"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "eighteenporncomic": {
        "jar": "tachiyomi-en.eighteenporncomic-v1.6.1.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "goda": {
        "jar": "tachiyomi-en.goda-v1.6.4.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "hentaitokyo": {
        "jar": "tachiyomi-pt.hentaitokyo-v1.6.1.jar",
        "langs": ["pt-BR"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "uzaymanga": {
        "jar": "tachiyomi-tr.uzaymanga-v1.6.49.jar",
        "langs": ["tr"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "tenshimanga": {
        "jar": "tachiyomi-tr.tenshimanga-v1.6.9.jar",
        "langs": ["tr"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "xarthunter": {
        "jar": "tachiyomi-all.xarthunter-v1.6.5.jar",
        "langs": ["all"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "ftvhunter": {
        "jar": "tachiyomi-all.ftvhunter-v1.6.5.jar",
        "langs": ["all"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "maidmanga": {
        "jar": "tachiyomi-id.maidmanga-v1.6.16.jar",
        "langs": ["id"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "crotpedia": {
        "jar": "tachiyomi-id.crotpedia-v1.6.6.jar",
        "langs": ["id"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "rawuwu": {
        "jar": "tachiyomi-ja.rawuwu-v1.6.3.jar",
        "langs": ["ja"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "rawsakura": {
        "jar": "tachiyomi-ja.rawsakura-v1.6.2.jar",
        "langs": ["ja"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "fansubscathentai": {
        "jar": "tachiyomi-ca.fansubscathentai-v1.6.2.jar",
        "langs": ["ca"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "fansubscat": {
        "jar": "tachiyomi-ca.fansubscat-v1.6.2.jar",
        "langs": ["ca"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "mangalt": {
        "jar": "tachiyomi-ja.mangalt-v1.6.3.jar",
        "langs": ["ja"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "magkan": {
        "jar": "tachiyomi-ja.magkan-v1.6.3.jar",
        "langs": ["ja"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "comicgardo": {
        "jar": "tachiyomi-ja.comicgardo-v1.6.2.jar",
        "langs": ["ja"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "comicyours": {
        "jar": "tachiyomi-ja.comicyours-v1.6.2.jar",
        "langs": ["ja"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "erisscans": {
        "jar": "tachiyomi-en.erisscans-v1.6.29.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "grimscans": {
        "jar": "tachiyomi-en.grimscans-v1.6.28.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "hentaizap": {
        "jar": "tachiyomi-all.hentaizap-v1.6.14.jar",
        "langs": ["all"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "merlinscans": {
        "jar": "tachiyomi-tr.merlinscans-v1.6.12.jar",
        "langs": ["tr"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "manhwa18cc": {
        "jar": "tachiyomi-all.manhwa18cc-v1.6.67.jar",
        "langs": ["all"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "utsukushii": {
        "jar": "tachiyomi-bg.utsukushii-v1.6.3.jar",
        "langs": ["bg"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "scanvf": {
        "jar": "tachiyomi-fr.scanvf-v1.6.2.jar",
        "langs": ["fr"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "tusachxinhxinh": {
        "jar": "tachiyomi-vi.tusachxinhxinh-v1.6.8.jar",
        "langs": ["vi"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "soaicacomic": {
        "jar": "tachiyomi-vi.soaicacomic-v1.6.11.jar",
        "langs": ["vi"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "rawlh": {
        "jar": "tachiyomi-ja.rawlh-v1.6.1.jar",
        "langs": ["ja"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "welovemangaone": {
        "jar": "tachiyomi-ja.welovemangaone-v1.6.2.jar",
        "langs": ["ja"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "klmanga": {
        "jar": "tachiyomi-ja.klmanga-v1.6.0.jar",
        "langs": ["ja"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "syosetuunoriginal": {
        "jar": "tachiyomi-ja.syosetuunoriginal-v1.6.0.jar",
        "langs": ["ja"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "manhuaplusorg": {
        "jar": "tachiyomi-en.manhuaplusorg-v1.6.1.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "roseveil": {
        "jar": "tachiyomi-id.roseveil-v1.6.7.jar",
        "langs": ["id"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "soulscans": {
        "jar": "tachiyomi-id.soulscans-v1.6.10.jar",
        "langs": ["id"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "jmanga": {
        "jar": "tachiyomi-ja.jmanga-v1.6.15.jar",
        "langs": ["ja"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "rawotaku": {
        "jar": "tachiyomi-ja.rawotaku-v1.6.6.jar",
        "langs": ["ja"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "hipertoon": {
        "jar": "tachiyomi-pt.hipertoon-v1.6.12.jar",
        "langs": ["pt-BR"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "hipercool": {
        "jar": "tachiyomi-pt.hipercool-v1.6.66.jar",
        "langs": ["pt-BR"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "mangabat": {
        "jar": "tachiyomi-en.mangabat-v1.6.29.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "vegitoons": {
        "jar": "tachiyomi-pt.vegitoons-v1.6.2.jar",
        "langs": ["pt-BR"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "coomer": {
        "jar": "tachiyomi-all.coomer-v1.6.5.jar",
        "langs": ["all"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "pawchive": {
        "jar": "tachiyomi-all.pawchive-v1.6.8.jar",
        "langs": ["all"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "mangaruhu": {
        "jar": "tachiyomi-tr.mangaruhu-v1.6.12.jar",
        "langs": ["tr"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "nhentaiyaoi": {
        "jar": "tachiyomi-all.nhentaiyaoi-v1.6.62.jar",
        "langs": ["all"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "aquamanga": {
        "jar": "tachiyomi-en.aquamanga-v1.6.81.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "kensscan": {
        "jar": "tachiyomi-en.kensscan-v1.6.63.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "lgbtics": {
        "jar": "tachiyomi-en.lgbtics-v1.6.64.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "mangahot": {
        "jar": "tachiyomi-en.mangahot-v1.6.63.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "toonily": {
        "jar": "tachiyomi-en.toonily-v1.6.81.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "zazamanga": {
        "jar": "tachiyomi-en.zazamanga-v1.6.66.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "montetai": {
        "jar": "tachiyomi-pt.montetai-v1.6.67.jar",
        "langs": ["pt-BR"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "noindexscan": {
        "jar": "tachiyomi-pt.noindexscan-v1.6.68.jar",
        "langs": ["pt-BR"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "mangalek": {
        "jar": "tachiyomi-ar.mangalek-v1.6.77.jar",
        "langs": ["ar"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "mangaspark": {
        "jar": "tachiyomi-ar.mangaspark-v1.6.71.jar",
        "langs": ["ar"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "mangastarz": {
        "jar": "tachiyomi-ar.mangastarz-v1.6.73.jar",
        "langs": ["ar"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "cocomic": {
        "jar": "tachiyomi-en.cocomic-v1.6.65.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "madaradex": {
        "jar": "tachiyomi-en.madaradex-v1.6.71.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "yakshacomics": {
        "jar": "tachiyomi-en.yakshacomics-v1.6.65.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "fleurblanche": {
        "jar": "tachiyomi-pt.fleurblanche-v1.6.69.jar",
        "langs": ["pt-BR"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "hotcabaretscan": {
        "jar": "tachiyomi-pt.hotcabaretscan-v1.6.63.jar",
        "langs": ["pt-BR"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "mangaisekaithai": {
        "jar": "tachiyomi-th.mangaisekaithai-v1.6.63.jar",
        "langs": ["th"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "ruyamanga": {
        "jar": "tachiyomi-tr.ruyamanga-v1.6.67.jar",
        "langs": ["tr"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "tonizutoon": {
        "jar": "tachiyomi-tr.tonizutoon-v1.6.65.jar",
        "langs": ["tr"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "fastestmanga": {
        "jar": "tachiyomi-all.fastestmanga-v1.6.62.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "hentai20ink": {
        "jar": "tachiyomi-all.hentai20ink-v1.6.62.jar",
        "langs": ["all"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "yonabar": {
        "jar": "tachiyomi-ar.yonabar-v1.6.63.jar",
        "langs": ["ar"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "allporncomic": {
        "jar": "tachiyomi-en.allporncomic-v1.6.66.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "battleinfivesecondsaftermeeting": {
        "jar": "tachiyomi-en.battleinfivesecondsaftermeeting-v1.6.63.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "cartoonporn": {
        "jar": "tachiyomi-en.cartoonporn-v1.6.63.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "frierenonline": {
        "jar": "tachiyomi-en.frierenonline-v1.6.62.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "mangadistrict": {
        "jar": "tachiyomi-en.mangadistrict-v1.6.81.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "novelcrow": {
        "jar": "tachiyomi-en.novelcrow-v1.6.64.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "rubycomics": {
        "jar": "tachiyomi-en.rubycomics-v1.6.62.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "topmanhuafan": {
        "jar": "tachiyomi-en.topmanhuafan-v1.6.63.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "webtoonscan": {
        "jar": "tachiyomi-en.webtoonscan-v1.6.63.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "otascans": {
        "jar": "tachiyomi-id.otascans-v1.6.67.jar",
        "langs": ["id"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "goodtoon": {
        "jar": "tachiyomi-ko.goodtoon-v1.6.66.jar",
        "langs": ["ko"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "laviniafansub": {
        "jar": "tachiyomi-tr.laviniafansub-v1.6.69.jar",
        "langs": ["tr"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "lunascans": {
        "jar": "tachiyomi-tr.lunascans-v1.6.67.jar",
        "langs": ["tr"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "merlinmanga": {
        "jar": "tachiyomi-tr.merlinmanga-v1.6.62.jar",
        "langs": ["tr"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "nonafansub": {
        "jar": "tachiyomi-tr.nonafansub-v1.6.62.jar",
        "langs": ["tr"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "sacguzellik": {
        "jar": "tachiyomi-tr.sacguzellik-v1.6.62.jar",
        "langs": ["tr"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "hongtrateam": {
        "jar": "tachiyomi-vi.hongtrateam-v1.6.63.jar",
        "langs": ["vi"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "jellycomics": {
        "jar": "tachiyomi-vi.jellycomics-v1.6.62.jar",
        "langs": ["vi"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "quadaocute": {
        "jar": "tachiyomi-vi.quadaocute-v1.6.63.jar",
        "langs": ["vi"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "truyentuoitho": {
        "jar": "tachiyomi-vi.truyentuoitho-v1.6.70.jar",
        "langs": ["vi"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "rokaricomics": {
        "jar": "tachiyomi-en.rokaricomics-v1.6.7.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "bloomscans": {
        "jar": "tachiyomi-es.bloomscans-v1.6.6.jar",
        "langs": ["es"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "mangatv": {
        "jar": "tachiyomi-es.mangatv-v1.6.7.jar",
        "langs": ["es"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "luvyaa": {
        "jar": "tachiyomi-id.Luvyaa-v1.6.8.jar",
        "langs": ["id"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "apkomik": {
        "jar": "tachiyomi-id.apkomik-v1.6.2.jar",
        "langs": ["id"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "astralscans": {
        "jar": "tachiyomi-id.astralscans-v1.6.13.jar",
        "langs": ["id"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "komiktap": {
        "jar": "tachiyomi-id.komiktap-v1.6.7.jar",
        "langs": ["id"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "mangacan": {
        "jar": "tachiyomi-id.mangacan-v1.6.3.jar",
        "langs": ["id"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "mangasusu": {
        "jar": "tachiyomi-id.mangasusu-v1.6.7.jar",
        "langs": ["id"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "tmomanhwa": {
        "jar": "tachiyomi-es.tmomanhwa-v1.6.1.jar",
        "langs": ["es"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "toongodcc": {
        "jar": "tachiyomi-en.toongodcc-v1.6.1.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "leermanhwas": {
        "jar": "tachiyomi-es.leermanhwas-v1.6.3.jar",
        "langs": ["es"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "manhwabuddy": {
        "jar": "tachiyomi-en.manhwabuddy-v1.6.3.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "kumopoi": {
        "jar": "tachiyomi-id.kumopoi-v1.6.6.jar",
        "langs": ["id"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "bakkin": {
        "jar": "tachiyomi-en.bakkin-v1.6.1.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "catharsisworld": {
        "jar": "tachiyomi-es.catharsisworld-v1.6.15.jar",
        "langs": ["es"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "jisumanhua": {
        "jar": "tachiyomi-zh.jisumanhua-v1.6.1.jar",
        "langs": ["zh"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "dm5": {
        "jar": "tachiyomi-zh.dm5-v1.6.4.jar",
        "langs": ["zh"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "eightmuses": {
        "jar": "tachiyomi-en.eightmuses-v1.6.2.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "erofus": {
        "jar": "tachiyomi-en.erofus-v1.6.3.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "ezmanga": {
        "jar": "tachiyomi-en.ezmanga-v1.6.3.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "qiscans": {
        "jar": "tachiyomi-en.qiscans-v1.6.4.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "luascans": {
        "jar": "tachiyomi-en.luascans-v1.6.54.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "omegascans": {
        "jar": "tachiyomi-en.omegascans-v1.6.53.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "hentaicosplay": {
        "jar": "tachiyomi-all.hentaicosplay-v1.6.2.jar",
        "langs": ["all"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "hentaiimage": {
        "jar": "tachiyomi-all.hentaiimage-v1.6.1.jar",
        "langs": ["all"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "lumoskomik": {
        "jar": "tachiyomi-id.lumoskomik-v1.6.59.jar",
        "langs": ["id"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "hwago": {
        "jar": "tachiyomi-id.hwago-v1.6.60.jar",
        "langs": ["id"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "puremanga": {
        "jar": "tachiyomi-ru.puremanga-v1.6.8.jar",
        "langs": ["ru"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "inkstory": {
        "jar": "tachiyomi-ru.inkstory-v1.6.9.jar",
        "langs": ["ru"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "komikindoid": {
        "jar": "tachiyomi-id.komikindoid-v1.6.4.jar",
        "langs": ["id"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "komiko": {
        "jar": "tachiyomi-fr.komiko-v1.6.1.jar",
        "langs": ["fr"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "hotmanga": {
        "jar": "tachiyomi-fr.hotmanga-v1.6.1.jar",
        "langs": ["fr"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "arcrelight": {
        "jar": "tachiyomi-en.arcrelight-v1.6.2.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "assortedscans": {
        "jar": "tachiyomi-en.assortedscans-v1.6.2.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "mangaworldadult": {
        "jar": "tachiyomi-it.mangaworldadult-v1.6.3.jar",
        "langs": ["it"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "mangaworld": {
        "jar": "tachiyomi-it.mangaworld-v1.6.3.jar",
        "langs": ["it"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "bladetoons": {
        "jar": "tachiyomi-pt.bladetoons-v1.6.1.jar",
        "langs": ["pt-BR"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "imperiodabritannia": {
        "jar": "tachiyomi-pt.imperiodabritannia-v1.6.2.jar",
        "langs": ["pt-BR"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "manhwalandmom": {
        "jar": "tachiyomi-id.manhwalandmom-v1.6.13.jar",
        "langs": ["id"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "manhwaindo": {
        "jar": "tachiyomi-id.manhwaindo-v1.6.14.jar",
        "langs": ["id"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "sayhentai": {
        "jar": "tachiyomi-vi.sayhentai-v1.6.26.jar",
        "langs": ["vi"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "rumanhua": {
        "jar": "tachiyomi-zh.rumanhua-v1.6.2.jar",
        "langs": ["zh"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "dumanwu": {
        "jar": "tachiyomi-zh.dumanwu-v1.6.2.jar",
        "langs": ["zh"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "monochromescans": {
        "jar": "tachiyomi-en.monochromescans-v1.6.1.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "monochromecustom": {
        "jar": "tachiyomi-en.monochromecustom-v1.6.1.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "traduccionesmoonlight": {
        "jar": "tachiyomi-es.traduccionesmoonlight-v1.6.2.jar",
        "langs": ["es"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "lectorasteria": {
        "jar": "tachiyomi-es.lectorasteria-v1.6.2.jar",
        "langs": ["es"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "pixhentai": {
        "jar": "tachiyomi-id.pixhentai-v1.6.1.jar",
        "langs": ["id"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "hentaicrot": {
        "jar": "tachiyomi-id.hentaicrot-v1.6.1.jar",
        "langs": ["id"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "hentaiorigines": {
        "jar": "tachiyomi-fr.hentaiorigines-v1.6.59.jar",
        "langs": ["fr"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "kenscans": {
        "jar": "tachiyomi-en.kenscans-v1.6.40.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "renascans": {
        "jar": "tachiyomi-en.renascans-v1.6.31.jar",
        "langs": ["en"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "senkuro": {
        "jar": "tachiyomi-ru.senkuro-v1.6.2.jar",
        "langs": ["ru"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "senkognito": {
        "jar": "tachiyomi-ru.senkognito-v1.6.2.jar",
        "langs": ["ru"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
    "vcpvmp": {
        "jar": "tachiyomi-es.vcpvmp-v1.6.9.jar",
        "langs": ["es"],
        "query": "love",
        "missing": {"url": "AUTO", "title": "missing"},
    },
}


class Host:
    def __init__(self, tape: Path, mode: str, data_root: Path, log: TextIO) -> None:
        env = dict(os.environ, HOST_HTTP_TAPE=str(tape), HOST_HTTP_TAPE_MODE=mode)
        self.proc = subprocess.Popen(
            [
                "java",
                "-cp",
                f"{SERVER_JAR}{SEP}{HOST_JAR}",
                "suwayomi.tachidesk.host.MainKt",
                str(data_root),
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=log,
            text=True,
            encoding="utf-8",
            env=env,
        )
        if self.proc.stdin is None or self.proc.stdout is None:
            raise RuntimeError("host pipes missing")
        self.stdin = self.proc.stdin
        self.stdout = self.proc.stdout
        self.next_id = 0

    def call(self, method: str, params: JsonObject) -> JsonObject:
        self.next_id += 1
        line = json.dumps(
            {"jsonrpc": "2.0", "id": self.next_id, "method": method, "params": params}
        )
        self.stdin.write(line + "\n")
        self.stdin.flush()
        while True:
            text = self.stdout.readline()
            if not text:
                raise RuntimeError("host exited")
            message = cast(JsonValue, json.loads(text))
            if isinstance(message, dict) and message.get("id") == self.next_id:
                return message

    def close(self) -> None:
        self.stdin.close()
        try:
            self.proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()


def same(expected: JsonValue, actual: JsonValue, shift: int) -> bool:
    if isinstance(expected, dict) and isinstance(actual, dict):
        if expected.keys() != actual.keys():
            return False
        for key in expected:
            expected_val = expected[key]
            actual_val = actual[key]
            if (
                key == "date_upload"
                and isinstance(expected_val, int)
                and isinstance(actual_val, int)
            ):
                if (
                    expected_val != actual_val
                    and abs(actual_val - expected_val - shift) > 10000
                ):
                    return False
            elif not same(expected_val, actual_val, shift):
                return False
        return True
    if isinstance(expected, list) and isinstance(actual, list):
        return len(expected) == len(actual) and all(
            same(e, a, shift) for e, a in zip(expected, actual, strict=False)
        )
    return expected == actual


def run_case(
    host: Host,
    out: Path,
    mode: str,
    name: str,
    method: str,
    params: JsonObject,
    failures: list[str],
) -> JsonValue:
    started = int(time.time() * 1000)
    reply = host.call(method, params)
    case: JsonObject = {"method": method, "params": params}
    if "error" in reply:
        err = reply["error"]
        if isinstance(err, dict):
            case["error"] = {k: err[k] for k in ("code", "message") if k in err}
    else:
        case["result"] = reply["result"]
    path = out / f"{name}.json"
    if mode == "record":
        case["recordedAt"] = started
        path.write_text(
            json.dumps(case, indent=1, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        time.sleep(1)
    else:
        expected = cast(JsonValue, json.loads(path.read_text(encoding="utf-8")))
        if not isinstance(expected, dict):
            raise RuntimeError(f"invalid case: {path}")
        recorded_at = expected.pop("recordedAt", started)
        shift = started - (recorded_at if isinstance(recorded_at, int) else started)
        if not same(expected, case, shift):
            failures.append(name)
            path.with_suffix(".actual").write_text(
                json.dumps(case, indent=1, ensure_ascii=False) + "\n", encoding="utf-8"
            )
            print(f"FAIL {path.parent.name}/{name}")
        else:
            print(f"PASS {path.parent.name}/{name}")
    return case.get("result")


def scenario(
    host: Host,
    out: Path,
    mode: str,
    sid: JsonValue,
    conf: ExtConf,
    supports_latest: bool,
    failures: list[str],
) -> None:
    def case(name: str, method: str, **params: JsonValue) -> JsonValue:
        return run_case(
            host, out, mode, name, method, dict(params, sourceId=sid), failures
        )

    case("01-info", "source.info")
    filters = case("02-filters", "source.filters")
    case("03-preferences", "source.preferences")
    popular = case("04-popular-1", "source.popular", page=1)
    case("05-popular-2", "source.popular", page=2)
    if supports_latest:
        case("06-latest-1", "source.latest", page=1)
    case("07-search-query", "source.search", page=1, query=conf["query"], filters=[])
    case("08-search-query-2", "source.search", page=2, query=conf["query"], filters=[])
    if isinstance(filters, list):
        for position, item in enumerate(filters):
            if not isinstance(item, dict):
                continue
            values = item.get("values")
            if (
                item.get("type") == "Select"
                and isinstance(values, list)
                and len(values) > 1
            ):
                for index in range(1, len(values)):
                    case(
                        f"09-search-select-{position}-{index}",
                        "source.search",
                        page=1,
                        query="",
                        filters=[{"position": position, "selectState": index}],
                    )
                break
            if (
                item.get("type") == "Sort"
                and isinstance(values, list)
                and len(values) > 1
            ):
                for index in range(len(values)):
                    case(
                        f"09-search-sort-{position}-{index}",
                        "source.search",
                        page=1,
                        query="",
                        filters=[
                            {
                                "position": position,
                                "sortState": {"index": index, "ascending": False},
                            }
                        ],
                    )
                break
    if not isinstance(popular, dict):
        return
    mangas = popular.get("mangas")
    if not isinstance(mangas, list) or not mangas:
        return
    manga = mangas[0]
    if not isinstance(manga, dict):
        return
    update = case(
        "10-manga-update",
        "source.mangaUpdate",
        manga=manga,
        chapters=[],
        fetchDetails=True,
        fetchChapters=True,
    )
    raw_chapters = update.get("chapters") if isinstance(update, dict) else None
    chapters = raw_chapters if isinstance(raw_chapters, list) else []
    case("11-urls", "source.urls", manga=manga, chapters=chapters[:3])
    if chapters:
        pages = case("12-page-list", "source.pageList", chapter=chapters[0])
        if (
            isinstance(pages, list)
            and pages
            and isinstance(pages[0], dict)
            and not bool(pages[0].get("imageUrl"))
        ):
            case("13-image-url", "source.imageUrl", page=pages[0])
    missing: JsonObject = {**manga, **conf["missing"]}
    url = manga.get("url")
    if missing.get("url") == "AUTO" and isinstance(url, str):
        head = url.rstrip("/").rpartition("/")[0]
        missing["url"] = head + "/zzzz-missing" + ("/" if url.endswith("/") else "")
    case(
        "14-details-missing",
        "source.mangaUpdate",
        manga=missing,
        chapters=[],
        fetchDetails=True,
        fetchChapters=False,
    )
    case(
        "15-chapters-missing",
        "source.mangaUpdate",
        manga=missing,
        chapters=[],
        fetchDetails=False,
        fetchChapters=True,
    )


def load(host: Host, conf: ExtConf) -> list[JsonObject]:
    loaded = host.call(
        "ext.load",
        {
            "jarPath": str(HERE / "ext" / conf["jar"]),
            "className": "keiyoushi.source.Generated",
        },
    )
    if "error" in loaded:
        raise RuntimeError(loaded["error"])
    result = loaded.get("result")
    if not isinstance(result, list):
        raise RuntimeError("invalid ext.load result")
    return [item for item in result if isinstance(item, dict)]


def main() -> None:
    mode = sys.argv[1]
    names = sys.argv[2:] or list(EXTS)
    failures: list[str] = []
    for name in names:
        conf = EXTS[name]
        base = HERE / name
        if mode == "record" and base.exists():
            shutil.rmtree(base)
        for lang in conf["langs"]:
            out = base / lang
            out.mkdir(parents=True, exist_ok=True)
            data_root = Path(tempfile.mkdtemp(prefix=f"ext-record-{name}-"))
            with open(HERE / f"{name}-{lang}-{mode}.log", "w", encoding="utf-8") as log:
                host = Host(out / "tape", mode, data_root, log)
                info = next(i for i in load(host, conf) if i.get("lang") == lang)
                scenario(
                    host,
                    out,
                    mode,
                    info["id"],
                    conf,
                    bool(info.get("supportsLatest", True)),
                    failures,
                )
                host.close()
            shutil.rmtree(data_root, ignore_errors=True)
    if failures:
        print(f"{len(failures)} failed")
        sys.exit(1)


main()
