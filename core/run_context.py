from __future__ import annotations

import json
import re
from pathlib import Path

from core.config import CLIENTS_DIR
from core.errors import AdForgeError

RUN_PATTERN = re.compile(r"v([1-9][0-9]*)")

def output_dir(client_name: str) -> Path:
    path = CLIENTS_DIR / client_name / "outputs"
    path.mkdir(parents=True, exist_ok=True)
    return path

def version_numbers(client_name: str) -> list[int]:
    numbers: list[int] = []

    for path in output_dir(client_name).iterdir():
        if not path.is_dir():
            continue

        match = RUN_PATTERN.fullmatch(path.name)
        if match:
            numbers.append(int(match.group(1)))

    return numbers

def create_run_dir(client_name: str) -> Path:
    """
    Create a new isolated run directory.

    Every script invocation gets a fresh vN folder, preventing different
    lengths or hook batches from overwriting each other.
    """
    number = max(version_numbers(client_name), default=0) + 1
    run_dir = output_dir(client_name) / f"v{number}"
    run_dir.mkdir(parents=False, exist_ok=False)
    return run_dir

def resolve_run_dir(client_name: str, run_name: str) -> Path:
    if not RUN_PATTERN.fullmatch(run_name):
        raise AdForgeError(
            f"Invalid --run value: {run_name}",
            "Use a run folder name such as --run v12."
        )

    run_dir = output_dir(client_name) / run_name
    if not run_dir.is_dir():
        raise AdForgeError(
            f"Run folder does not exist: {run_dir}",
            f"List available runs with: ls clients/{client_name}/outputs"
        )

    return run_dir

def read_storyboard(run_dir: Path) -> tuple[Path, dict]:
    storyboard_path = run_dir / "work" / "storyboard.json"

    if not storyboard_path.exists():
        raise AdForgeError(
            f"Storyboard not found: {storyboard_path}",
            "Generate the run with --stage script first."
        )

    try:
        storyboard = json.loads(storyboard_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise AdForgeError(
            f"Storyboard is invalid JSON: {storyboard_path}",
            f"Regenerate this run. JSON parser error: {error}"
        )

    if not isinstance(storyboard.get("scenes"), list):
        raise AdForgeError(
            f"Storyboard has no valid scenes array: {storyboard_path}",
            "Regenerate this run with --stage script."
        )

    return storyboard_path, storyboard

def find_latest_storyboard_run(
    client_name: str,
    length: int,
) -> tuple[Path, Path, dict]:
    """
    Find the newest valid storyboard whose requested length matches.

    Explicit --run remains safer for batch processing, but this prevents
    voice from accidentally choosing a storyboard of another length.
    """
    root = output_dir(client_name)

    for number in sorted(version_numbers(client_name), reverse=True):
        run_dir = root / f"v{number}"

        try:
            storyboard_path, storyboard = read_storyboard(run_dir)
        except AdForgeError:
            continue

        if storyboard.get("length_seconds") == length:
            return run_dir, storyboard_path, storyboard

    raise AdForgeError(
        f"No {length}s storyboard exists for client '{client_name}'.",
        f"Run: python make_ad.py --client {client_name} "
        f"--length {length} --stage script"
    )
