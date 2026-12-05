import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SERVER = Path(os.environ.get("SUWAYOMI_SERVER", "D:/Documents/Github/Suwayomi-Server"))
SERVER_JAR = SERVER / "server/build/Suwayomi-Server-v2.4.2512.jar"
HOST_JAR = SERVER / "rust/extension-host/build/extension-host.jar"
SEP = ";" if os.name == "nt" else ":"

EXTS = {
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
}


class Host:
    def __init__(self, tape, mode, data_root, log):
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

    def call(self, method, params):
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
            message = json.loads(text)
            if message.get("id") == self.next_id:
                return message

    def close(self):
        self.stdin.close()
        try:
            self.proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()


def same(expected, actual, shift):
    if isinstance(expected, dict) and isinstance(actual, dict):
        if expected.keys() != actual.keys():
            return False
        for key in expected:
            if (
                key == "date_upload"
                and isinstance(expected[key], int)
                and isinstance(actual[key], int)
            ):
                if (
                    expected[key] != actual[key]
                    and abs(actual[key] - expected[key] - shift) > 10000
                ):
                    return False
            elif not same(expected[key], actual[key], shift):
                return False
        return True
    if isinstance(expected, list) and isinstance(actual, list):
        return len(expected) == len(actual) and all(
            same(e, a, shift) for e, a in zip(expected, actual)
        )
    return expected == actual


def run_case(host, out, mode, name, method, params, failures):
    started = int(time.time() * 1000)
    reply = host.call(method, params)
    case = {"method": method, "params": params}
    if "error" in reply:
        case["error"] = {
            k: reply["error"][k] for k in ("code", "message") if k in reply["error"]
        }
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
        expected = json.loads(path.read_text(encoding="utf-8"))
        shift = started - expected.pop("recordedAt", started)
        if not same(expected, case, shift):
            failures.append(name)
            path.with_suffix(".actual").write_text(
                json.dumps(case, indent=1, ensure_ascii=False) + "\n", encoding="utf-8"
            )
            print(f"FAIL {path.parent.name}/{name}")
        else:
            print(f"PASS {path.parent.name}/{name}")
    return case.get("result")


def scenario(host, out, mode, sid, conf, supports_latest, failures):
    def case(name, method, **params):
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
    if filters:
        for position, item in enumerate(filters):
            if item.get("type") == "Select" and len(item.get("values", [])) > 1:
                for index in range(1, len(item["values"])):
                    case(
                        f"09-search-select-{position}-{index}",
                        "source.search",
                        page=1,
                        query="",
                        filters=[{"position": position, "selectState": index}],
                    )
                break
            if item.get("type") == "Sort" and len(item.get("values", [])) > 1:
                for index in range(len(item["values"])):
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
    if not popular or not popular.get("mangas"):
        return
    manga = popular["mangas"][0]
    update = case(
        "10-manga-update",
        "source.mangaUpdate",
        manga=manga,
        chapters=[],
        fetchDetails=True,
        fetchChapters=True,
    )
    chapters = (update or {}).get("chapters") or []
    case("11-urls", "source.urls", manga=manga, chapters=chapters[:3])
    if chapters:
        pages = case("12-page-list", "source.pageList", chapter=chapters[0])
        if pages and not pages[0].get("imageUrl"):
            case("13-image-url", "source.imageUrl", page=pages[0])
    missing = dict(manga, **conf["missing"])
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


def load(host, conf):
    loaded = host.call(
        "ext.load",
        {
            "jarPath": str(HERE / "ext" / conf["jar"]),
            "className": "keiyoushi.source.Generated",
        },
    )
    if "error" in loaded:
        raise RuntimeError(loaded["error"])
    return loaded["result"]


def main():
    mode = sys.argv[1]
    names = sys.argv[2:] or list(EXTS)
    failures = []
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
                info = next(i for i in load(host, conf) if i["lang"] == lang)
                scenario(
                    host,
                    out,
                    mode,
                    info["id"],
                    conf,
                    info.get("supportsLatest", True),
                    failures,
                )
                host.close()
            shutil.rmtree(data_root, ignore_errors=True)
    if failures:
        print(f"{len(failures)} failed")
        sys.exit(1)


main()
