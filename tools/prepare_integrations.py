"""Install locked component-local environments for actual cross-component CLI checks."""

import argparse
import concurrent.futures
import json
import shutil
import subprocess
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--python", choices=["3.12", "3.13"], default="3.12")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    catalog = json.loads((root / "components.json").read_text())
    uv = shutil.which("uv")
    if uv is None:
        raise SystemExit("uv must be installed")

    def install(row):
        path = root / row["path"]
        subprocess.run(  # noqa: S603 — fixed trusted package tool, no shell
            [uv, "sync", "--locked", "--python", args.python],
            cwd=path,
            check=True,
            capture_output=True,
            text=True,
            timeout=180,
        )
        return row["id"]

    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        for identity in pool.map(install, [r for r in catalog if r.get("status") != "not_started"]):
            print("Installed", identity, flush=True)


if __name__ == "__main__":
    main()
