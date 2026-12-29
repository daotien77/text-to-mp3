"""Download open-source US and UK IPA dictionaries from open-dict-data/ipa-dict."""

from pathlib import Path
import sys
import httpx

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"

SOURCES = {
    "en_US.txt": "https://raw.githubusercontent.com/open-dict-data/ipa-dict/master/data/en_US.txt",
    "en_UK.txt": "https://raw.githubusercontent.com/open-dict-data/ipa-dict/master/data/en_UK.txt",
}


def download_dicts(force: bool = False) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with httpx.Client(timeout=30.0, follow_redirects=True) as client:
        for filename, url in SOURCES.items():
            dest = DATA_DIR / filename
            if dest.exists() and dest.stat().st_size > 100_000 and not force:
                line_count = sum(1 for _ in dest.open("r", encoding="utf-8"))
                print(f"[SKIP] {filename} already exists ({line_count:,} entries).")
                continue

            print(f"[DOWNLOADING] {filename} from {url} ...")
            resp = client.get(url)
            resp.raise_for_status()
            dest.write_text(resp.text, encoding="utf-8")
            line_count = len(resp.text.splitlines())
            print(f"[OK] Saved {dest} ({line_count:,} entries).")


if __name__ == "__main__":
    force_flag = "--force" in sys.argv
    download_dicts(force=force_flag)
