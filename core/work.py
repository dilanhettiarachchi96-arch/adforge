from __future__ import annotations

import shutil
from pathlib import Path

DISPOSABLE_DIRECTORIES = {
    "tmp",
    "temp",
    "frames",
    "render_frames",
    "preview_frames",
    "chromium_cache",
}

DISPOSABLE_SUFFIXES = {
    ".tmp",
    ".part",
    ".partial",
}

def path_size(path: Path) -> int:
    if path.is_file() and not path.is_symlink():
        try:
            return path.stat().st_size
        except OSError:
            return 0

    if not path.is_dir():
        return 0

    total = 0
    for child in path.rglob("*"):
        if child.is_file() and not child.is_symlink():
            try:
                total += child.stat().st_size
            except OSError:
                pass

    return total

def clean_work(run_dir: Path) -> int:
    """
    Remove disposable intermediates only.

    Required artifacts intentionally preserved:
    - storyboard.json
    - voice.json
    - WAV files
    - timings and manifests
    """
    work_dir = run_dir / "work"
    if not work_dir.exists():
        return 0

    freed = 0

    for child in list(work_dir.iterdir()):
        if child.is_dir() and child.name in DISPOSABLE_DIRECTORIES:
            freed += path_size(child)
            shutil.rmtree(child)

    for path in list(work_dir.rglob("*")):
        if not path.is_file():
            continue

        disposable = (
            path.suffix.lower() in DISPOSABLE_SUFFIXES
            or path.name == ".DS_Store"
        )

        if disposable:
            try:
                freed += path.stat().st_size
                path.unlink()
            except OSError:
                pass

    return freed
