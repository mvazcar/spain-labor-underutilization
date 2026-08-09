"""Download, build, and validate the repository from pinned INE microdata."""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import re
import subprocess
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parent
LOCK_PATH = ROOT / "sources.lock.json"
INE_PAGE = (
    "https://www.ine.es/dyngs/INEbase/es/operacion.htm?"
    "c=Estadistica_C&cid=1254736176918&idp=1254735976595&"
    "menu=resultados&secc=1254736030639"
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def period_from_url(url: str) -> str:
    match = re.search(r"datos_([1-4])t(\d{2})(?:_a)?\.zip$", url)
    if not match:
        raise ValueError(f"Cannot infer period from {url}")
    return f"20{match.group(2)}-Q{match.group(1)}"


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "epa-u1-u6/1.0"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def download(entry: dict[str, object], data_dir: Path) -> str:
    folder = "weights" if entry["kind"] == "weight_annex" else "microdata"
    target = data_dir / folder / str(entry["filename"])
    target.parent.mkdir(parents=True, exist_ok=True)

    if target.exists() and target.stat().st_size == entry["size"]:
        if sha256(target) == entry["sha256"]:
            return f"verified {entry['period']}"

    temporary = target.with_suffix(".zip.part")
    for attempt in range(3):
        try:
            temporary.write_bytes(fetch(str(entry["url"])))
            if temporary.stat().st_size != entry["size"]:
                raise ValueError(f"Unexpected size for {entry['url']}")
            if sha256(temporary) != entry["sha256"]:
                raise ValueError(f"SHA-256 mismatch for {entry['url']}")
            temporary.replace(target)
            return f"downloaded {entry['period']}"
        except Exception:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)
    raise RuntimeError("Unreachable")


def download_locked(data_dir: Path) -> None:
    lock = json.loads(LOCK_PATH.read_text(encoding="utf-8"))
    with ThreadPoolExecutor(max_workers=6) as pool:
        for result in pool.map(lambda entry: download(entry, data_dir), lock["sources"]):
            print(result)


def refresh_lock(data_dir: Path, through: str) -> None:
    html = fetch(INE_PAGE).decode("utf-8", errors="replace")
    regular = set(re.findall(r"/ftp/microdatos/epa/datos_[1-4]t\d{2}\.zip", html))
    annexes = set(re.findall(r"/ftp/microdatos/epa/datos_[1-4]t(?:21|22|23)_a\.zip", html))
    urls = [
        ("microdata", "https://www.ine.es" + path) for path in regular
        if "2005-Q1" <= period_from_url(path) <= through
    ]
    urls.extend(
        ("weight_annex", "https://www.ine.es" + path)
        for path in annexes
        if period_from_url(path) <= through
    )
    urls.sort(key=lambda item: (period_from_url(item[1]), item[0]))

    entries = []
    for kind, url in urls:
        filename = url.rsplit("/", 1)[-1]
        target = data_dir / ("weights" if kind == "weight_annex" else "microdata") / filename
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_suffix(".zip.part")
        temporary.write_bytes(fetch(url))
        temporary.replace(target)
        entries.append({
            "kind": kind,
            "period": period_from_url(url),
            "filename": filename,
            "url": url,
            "size": target.stat().st_size,
            "sha256": sha256(target),
        })

    lock = {
        "schema_version": 1,
        "source_page": INE_PAGE,
        "locked_through": through,
        "sources": entries,
    }
    LOCK_PATH.write_text(json.dumps(lock, indent=2) + "\n", encoding="utf-8")
    print(f"Locked {len(entries)} files through {through}")


def run(*arguments: str, quiet: bool = False) -> None:
    print(f"Running: python {' '.join(arguments)}", flush=True)
    subprocess.run(
        [sys.executable, *arguments],
        cwd=ROOT,
        check=True,
        stdout=subprocess.DEVNULL if quiet else None,
    )


def build(data_dir: Path) -> None:
    microdata = str(data_dir / "microdata")
    weights = str(data_dir / "weights")

    run(
        "epa_u1_u6.py", microdata,
        "--weights", weights,
        "--output", "data/derived/bls_quarterly.csv",
        quiet=True,
    )
    run(
        "felgueroso_u3_u6.py", microdata,
        "--weights", weights,
        "--weight-vintage", "current",
        "--output", "data/derived/felgueroso_quarterly.csv",
        quiet=True,
    )
    run(
        "felgueroso_u3_u6.py", microdata,
        "--weight-vintage", "published",
        "--end", "2022-Q4",
        "--output", "data/derived/felgueroso_as_published_quarterly.csv",
        quiet=True,
    )
    run(
        "annualize.py", "data/derived/bls_quarterly.csv",
        "--family", "bls",
        "--output", "data/derived/bls_annual.csv",
        quiet=True,
    )
    run(
        "annualize.py", "data/derived/felgueroso_quarterly.csv",
        "--family", "felgueroso",
        "--output", "data/derived/felgueroso_annual.csv",
        quiet=True,
    )
    run(
        "annualize.py", "data/derived/felgueroso_as_published_quarterly.csv",
        "--family", "felgueroso",
        "--output", "data/derived/felgueroso_as_published_annual.csv",
        quiet=True,
    )
    for family in ["bls", "felgueroso"]:
        for frequency in ["quarterly", "annual"]:
            run(
                "plot_series.py",
                f"data/derived/{family}_{frequency}.csv",
                "--family", family,
                "--output", f"figures/{family}_{frequency}.png",
                quiet=True,
            )
    write_build_manifest()


def write_build_manifest() -> None:
    import matplotlib
    import pandas

    outputs = [
        "data/derived/bls_quarterly.csv",
        "data/derived/bls_annual.csv",
        "data/derived/felgueroso_quarterly.csv",
        "data/derived/felgueroso_annual.csv",
        "data/derived/felgueroso_as_published_quarterly.csv",
        "data/derived/felgueroso_as_published_annual.csv",
        "figures/bls_quarterly.png",
        "figures/bls_annual.png",
        "figures/felgueroso_quarterly.png",
        "figures/felgueroso_annual.png",
    ]
    manifest = {
        "built_at_utc": datetime.now(timezone.utc).isoformat(),
        "python": platform.python_version(),
        "pandas": pandas.__version__,
        "matplotlib": matplotlib.__version__,
        "source_lock_sha256": sha256(LOCK_PATH),
        "outputs": {
            name: {"size": (ROOT / name).stat().st_size, "sha256": sha256(ROOT / name)}
            for name in outputs
        },
    }
    (ROOT / "build_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n",
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action",
        nargs="?",
        choices=["all", "download", "build", "validate", "refresh-lock"],
        default="all",
    )
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data" / "raw")
    parser.add_argument("--through", default="2026-Q2")
    parser.add_argument("--offline", action="store_true", help="Skip the INE API check")
    args = parser.parse_args()
    data_dir = args.data_dir.resolve()

    if args.action == "refresh-lock":
        refresh_lock(data_dir, args.through)
        return
    if args.action in ["all", "download"]:
        download_locked(data_dir)
    if args.action in ["all", "build"]:
        build(data_dir)
    if args.action in ["all", "validate"]:
        command = ["validate.py"]
        if args.offline:
            command.append("--offline")
        run(*command)


if __name__ == "__main__":
    main()
