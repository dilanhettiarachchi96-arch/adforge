#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent

# Must happen before importing core.llm or any stage that reads environment.
load_dotenv(PROJECT_ROOT / ".env", override=False)

from fontTools.ttLib import TTFont

from core.config import API_KEYS, LIBRARY_DIR
from core.cost import CostTracker
from core.errors import AdForgeError
from core.manifest import write_manifest
from core.run_context import (
    create_run_dir,
    find_latest_storyboard_run,
    read_storyboard,
    resolve_run_dir,
)
from core.schema import validate_client
from core.work import clean_work
from stages.s1_script import run_script_stage
from stages.s2_voice import run_voice_stage

def cmd_keys(args) -> None:
    print(json.dumps(API_KEYS, indent=2, ensure_ascii=False))
    return None

def cmd_validate(args) -> None:
    brand = validate_client(args.client)

    print("VALIDATION PASSED")
    print(f"Client:   {args.client}")
    print(f"Business: {brand.business_name}")
    print(f"Industry: {brand.industry}")
    print(f"Template: {brand.template}")
    print(f"Language: {brand.language}")
    print(f"Duration: {brand.duration}s default")

    return None

def cmd_glyphcheck(args) -> None:
    font_path = LIBRARY_DIR / "fonts" / "NotoSansSinhala-Regular.ttf"

    if not font_path.exists():
        raise AdForgeError(
            f"Sinhala font not found: {font_path}",
            "Run: bash install_mac.sh"
        )

    test_text = "සුභ දිනක් මෙය පරීක්ෂණ දත්තයකි Sinhala subtitles test"
    font = TTFont(str(font_path))

    cmap: dict = {}
    for table in font["cmap"].tables:
        cmap.update(table.cmap)

    missing = sorted({
        char
        for char in test_text
        if char.strip() and ord(char) not in cmap
    })

    if missing:
        raise AdForgeError(
            f"Sinhala font missing glyphs: {missing}",
            "Re-download the font with: bash install_mac.sh"
        )

    print("SINHALA FONT COVERAGE PASSED")
    print(f"Font: {font_path}")
    print("Full shaping remains subject to Remotion/Chromium testing.")

    return None

def cmd_init(args) -> Path:
    brand = validate_client(args.client)
    length = args.length or brand.duration

    run_dir = create_run_dir(args.client)
    work_dir = run_dir / "work"
    work_dir.mkdir(parents=True, exist_ok=True)

    cost = CostTracker()
    cost.add(
        "step0",
        "local_stub",
        1,
        "scaffold_validation",
        0.0,
        "No paid APIs used.",
    )
    cost.write(run_dir / "cost.json")

    write_manifest(run_dir / "manifest.json", {
        "client": args.client,
        "run": run_dir.name,
        "business_name": brand.business_name,
        "length_seconds": length,
        "language": brand.language,
        "industry": brand.industry,
        "template": brand.template,
        "mock": brand.mock,
        "stage": "step0_init",
        "status": "initialized",
        "stage_history": ["step0_init"],
        "outputs": {
            "work_dir": str(work_dir),
            "cost": str(run_dir / "cost.json"),
            "manifest": str(run_dir / "manifest.json"),
        },
    })

    print("STEP 0 RUN INITIALIZED")
    print(f"Run:            {run_dir.name}")
    print(f"Version folder: {run_dir}")

    return run_dir

def cmd_script(args) -> Path:
    brand = validate_client(args.client)
    length = args.length or brand.duration

    # Every invocation creates a fresh run. Different lengths cannot collide.
    run_dir = create_run_dir(args.client)

    try:
        storyboard_path, cache_hit = run_script_stage(
            brand=brand,
            client_name=args.client,
            length=length,
            version_dir=run_dir,
        )
    except Exception:
        (run_dir / "INCOMPLETE").write_text(
            "Script stage failed. See terminal output.\n",
            encoding="utf-8",
        )
        raise

    print("STEP 1 SCRIPT READY")
    print(f"Client:     {args.client}")
    print(f"Run:        {run_dir.name}")
    print(f"Length:     {length}s")
    print(f"Cache hit:  {cache_hit}")
    print(f"Storyboard: {storyboard_path}")
    print(
        "Next: "
        f"python make_ad.py --client {args.client} "
        f"--length {length} --stage voice --run {run_dir.name}"
    )

    return run_dir

def cmd_voice(args) -> Path:
    brand = validate_client(args.client)
    length = args.length or brand.duration

    if args.run:
        run_dir = resolve_run_dir(args.client, args.run)
        storyboard_path, storyboard = read_storyboard(run_dir)
    else:
        run_dir, storyboard_path, storyboard = find_latest_storyboard_run(
            args.client,
            length,
        )

    storyboard_length = storyboard.get("length_seconds")

    if storyboard_length != length:
        raise AdForgeError(
            f"{run_dir.name} contains a {storyboard_length}s storyboard, "
            f"but the command requested {length}s.",
            f"Use --length {storyboard_length}, choose another --run, "
            f"or generate a new {length}s script."
        )

    voice_path = run_voice_stage(
        brand=brand,
        client_name=args.client,
        version_dir=run_dir,
        storyboard=storyboard,
    )

    print("STEP 2 VOICE STUB READY")
    print(f"Client:     {args.client}")
    print(f"Run:        {run_dir.name}")
    print(f"Length:     {length}s")
    print(f"Storyboard: {storyboard_path}")
    print(f"Voice:      {voice_path}")
    print("WAV files contain silence; durations and placeholder timings are usable.")
    print("No Azure credentials or paid APIs were used.")

    return run_dir

STAGES = {
    "init": cmd_init,
    "validate": cmd_validate,
    "glyphcheck": cmd_glyphcheck,
    "keys": cmd_keys,
    "script": cmd_script,
    "voice": cmd_voice,
}

def main():
    parser = argparse.ArgumentParser(
        description="AdForge multi-client ad pipeline"
    )
    parser.add_argument(
        "--client",
        help="Client folder name, for example clothing_demo",
    )
    parser.add_argument(
        "--length",
        type=int,
        choices=[15, 30, 45],
    )
    parser.add_argument(
        "--stage",
        default="init",
        choices=list(STAGES.keys()),
    )
    parser.add_argument(
        "--run",
        help="Existing run for a consuming stage, for example v12",
    )
    parser.add_argument(
        "--clean-work",
        action="store_true",
        help=(
            "After a successful stage, remove disposable temporary and frame "
            "files from the exact run processed. Required artifacts are kept."
        ),
    )

    args = parser.parse_args()

    try:
        if args.stage in ("keys", "glyphcheck"):
            STAGES[args.stage](args)
            return

        if not args.client:
            raise AdForgeError(
                "Missing --client.",
                "Example: python make_ad.py --client clothing_demo "
                "--length 30 --stage script"
            )

        if args.run and args.stage != "voice":
            raise AdForgeError(
                "--run is only accepted by stages that consume an existing run.",
                "Remove --run for init/script, or use it with --stage voice."
            )

        if args.clean_work and args.stage not in ("init", "script", "voice"):
            raise AdForgeError(
                f"--clean-work is not applicable to stage '{args.stage}'.",
                "Use it with init, script, voice, or a later render stage."
            )

        processed_run = STAGES[args.stage](args)

        if args.clean_work and processed_run is not None:
            freed = clean_work(processed_run)
            print(f"CLEAN WORK: removed {freed} bytes.")
            print(
                "Preserved storyboards, voice JSON, WAVs, manifests, "
                "cost reports, and caches."
            )

    except AdForgeError as error:
        print("ERROR")
        print(error)
        sys.exit(1)

    except Exception as error:
        print("UNEXPECTED ERROR")
        print(str(error))
        print("ACTION: Paste the full traceback into the chat.")
        sys.exit(1)

if __name__ == "__main__":
    main()
