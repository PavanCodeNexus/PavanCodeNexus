"""One-command local build: optional portrait + stats fetch + card rendering."""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent


def run(cmd: list[str]) -> int:
    print(f"> {' '.join(cmd)}")
    return subprocess.call(cmd)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sample", action="store_true", help="Skip API fetch and use stats.sample.json")
    args = parser.parse_args()

    if not args.sample:
        if os.environ.get("GH_STATS_TOKEN", "").strip():
            rc = run([sys.executable, str(SCRIPTS_DIR / "fetch_stats.py")])
            if rc != 0:
                return rc
        else:
            print("GH_STATS_TOKEN not set; run with --sample for offline preview.")
            return 1

    render_cmd = [sys.executable, str(SCRIPTS_DIR / "render_cards.py")]
    if args.sample:
        render_cmd.append("--sample")
    return run(render_cmd)


if __name__ == "__main__":
    sys.exit(main())
