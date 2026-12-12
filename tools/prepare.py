#!/usr/bin/env python3
"""Make a checkout ready to run the desktop app, from a bare clone up.

    python3 tools/prepare.py
    uv run flet run

Run it again after a pull, or whenever in doubt: a step whose output is
already current does nothing.

1. **git-lfs**, before the submodules: the router's state caches are LFS
   objects, and without the filter a checkout holds 132-byte pointers that
   every warm quietly treats as an empty cache.  A submodule that was checked
   out before the filter existed gets its objects pulled.
2. **The submodules**: curve-assets and electric-router.
3. **`uv sync`**: the venv, and the router's two CPython extensions, which
   uv builds from the submodule's crates (the `desktop` group).  After this,
   `uv run` rebuilds them by itself whenever their sources move.
4. **The coin icons**: `tools/build_assets.py`, which takes about a minute,
   so only when curve-assets or the code that compiles it has changed since
   the last time this script ran it.

The browser bundle needs more than this -- `tools/build_router.py` and a
rustup toolchain -- and is not prepared here.

Standard library only, and nothing newer than Python 3.8: this runs before
`.venv` exists, under whatever `python3` the machine has.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ICONS = ROOT / "src" / "assets" / "curve"
ICON_SOURCE = ROOT / "vendor" / "curve-assets"
#: What the compiled icons depend on besides curve-assets itself: the
#: compiler, and the sizes and names it reads from the app.
ICON_CODE = ("tools/build_assets.py", "src/ui/assets.py")
#: Where the last icon build is recorded.  In git's own directory for this
#: checkout, because everything under `src/assets` is published.
ICON_STAMP = "flet-curve-icons.json"


def run(*command: str, cwd: Path = ROOT) -> None:
    print("$", " ".join(command), flush=True)
    subprocess.run(command, cwd=cwd, check=True)


def output(*command: str, cwd: Path = ROOT) -> str:
    done = subprocess.run(command, cwd=cwd, check=False, capture_output=True, text=True)
    return done.stdout.strip() if done.returncode == 0 else ""


def submodules() -> list[Path]:
    """Every submodule path `.gitmodules` declares."""
    lines = output("git", "config", "-f", ".gitmodules", "--get-regexp", r"\.path$")
    return [ROOT / line.split(" ", 1)[1] for line in lines.splitlines() if " " in line]


def prepare_lfs() -> None:
    if not output("git", "lfs", "version"):
        sys.exit(
            "git-lfs is not installed, and the router's state caches are LFS "
            "objects.\nInstall it (Debian/Ubuntu: `sudo apt install git-lfs`, "
            "macOS: `brew install git-lfs`) and run this again."
        )
    if not output("git", "config", "--get", "filter.lfs.process"):
        # Once per user: it adds the filter to ~/.gitconfig.
        run("git", "lfs", "install")


def pull_lfs_pointers() -> None:
    """Fetch the objects of a submodule checked out before the filter was there."""
    for path in submodules():
        listed = output("git", "lfs", "ls-files", cwd=path)
        # `<oid> * <path>` for an object on disk, `<oid> - <path>` for a pointer.
        if any(line.split()[1:2] == ["-"] for line in listed.splitlines()):
            run("git", "lfs", "pull", cwd=path)


def icon_key() -> dict[str, str]:
    """What a set of compiled icons was built from."""
    key = {"curve-assets": output("git", "rev-parse", "HEAD", cwd=ICON_SOURCE)}
    for name in ICON_CODE:
        key[name] = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
    return key


def icon_stamp() -> Path:
    return ROOT / output("git", "rev-parse", "--git-path", ICON_STAMP)


def icons_are_current(key: dict[str, str], stamp: Path, icons: Path = ICONS) -> bool:
    if not icons.is_dir() or not stamp.is_file():
        return False
    try:
        return json.loads(stamp.read_text()) == key
    except ValueError:
        return False


def prepare_icons(force: bool) -> None:
    key, stamp = icon_key(), icon_stamp()
    if not force and icons_are_current(key, stamp):
        print("  icons: current")
        return
    # `--no-sync`: the step before this one has just synced.
    run("uv", "run", "--no-sync", "python", "tools/build_assets.py")
    stamp.write_text(json.dumps(key, indent=1) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--force-icons", action="store_true",
                        help="compile the coin icons even if they look current")
    options = parser.parse_args()

    if shutil.which("uv") is None:
        sys.exit("uv is not installed: https://docs.astral.sh/uv/getting-started/installation/")
    try:
        prepare_lfs()
        run("git", "submodule", "update", "--init")
        pull_lfs_pointers()
        run("uv", "sync")
        prepare_icons(options.force_icons)
    except subprocess.CalledProcessError as exc:
        sys.exit(f"failed: {' '.join(exc.cmd)}")
    print("\nReady. Start the desktop app with: uv run flet run")


if __name__ == "__main__":
    main()
