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
