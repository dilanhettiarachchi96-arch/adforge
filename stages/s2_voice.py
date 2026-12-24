from __future__ import annotations

import json
import os
import shutil
import wave
from pathlib import Path

from core.cache import cache_path, stable_hash
from core.cost import CostTracker
from core.errors import AdForgeError
from core.llm import is_stub_mode
from core.manifest import write_manifest

SAMPLE_RATE = 16000
CHANNELS = 1
SAMPLE_WIDTH = 2

STUB_VOICES = {
    "en": {
        "provider": "local_silence_stub",
        "future_azure_voice": "en-US-JennyNeural",
    },
    "si": {
        "provider": "local_silence_stub",
        "future_azure_voice": "si-LK-ThiliniNeural",
    },
}

def selected_languages(storyboard: dict) -> list[str]:
    language = storyboard.get("language", "both")

    if language == "both":
        return ["en", "si"]

    if language in ("en", "si"):
        return [language]

    raise AdForgeError(
        f"Unsupported storyboard language: {language}",
        "Use en, si, or both in brand.yaml, then regenerate the script."
    )

def write_silent_wav(path: Path, duration_s: float):
    duration_s = max(0.001, float(duration_s))
    total_frames = round(duration_s * SAMPLE_RATE)

    path.parent.mkdir(parents=True, exist_ok=True)

    frames_per_chunk = SAMPLE_RATE
    full_chunk = b"\x00\x00" * frames_per_chunk

    with wave.open(str(path), "wb") as output:
        output.setnchannels(CHANNELS)
        output.setsampwidth(SAMPLE_WIDTH)
        output.setframerate(SAMPLE_RATE)

        remaining = total_frames
        while remaining > 0:
            frames = min(frames_per_chunk, remaining)

            if frames == frames_per_chunk:
                output.writeframesraw(full_chunk)
            else:
                output.writeframesraw(b"\x00\x00" * frames)

            remaining -= frames

def proportional_word_timings(
    text: str,
    duration_s: float,
    timeline_start_s: float,
) -> list[dict]:
    """
    Character-weighted placeholder timing.

    Times are absolute on the ad timeline, not scene-relative.
    Azure word boundaries will replace these in real TTS mode.
    """
    words = text.split()
    if not words:
        return []

    weights = [max(1, len(word)) for word in words]
    total_weight = sum(weights)

    scene_end = timeline_start_s + duration_s
    cursor = timeline_start_s
    timings: list[dict] = []

    for index, (word, weight) in enumerate(zip(words, weights)):
        if index == len(words) - 1:
            end = scene_end
        else:
            end = cursor + duration_s * weight / total_weight

        timings.append({
            "word": word,
            "start_s": round(cursor, 4),
            "end_s": round(end, 4),
        })
        cursor = end

    return timings

def place_cached_audio(
    client_dir: Path,
    language: str,
    duration_s: float,
    destination: Path,
) -> bool:
    payload = {
        "backend": "silent_pcm16_mono_v1",
        "language": language,
        "duration_s": round(float(duration_s), 4),
        "sample_rate": SAMPLE_RATE,
        "channels": CHANNELS,
        "sample_width": SAMPLE_WIDTH,
    }

    cached = cache_path(client_dir, "voice", payload, "wav")
    cache_hit = cached.exists()

    if not cache_hit:
        write_silent_wav(cached, duration_s)

    destination.parent.mkdir(parents=True, exist_ok=True)

    if destination.exists() or destination.is_symlink():
        destination.unlink()

    try:
        # APFS hard link: cache and run artifact share the same disk blocks.
        os.link(cached, destination)
    except OSError:
        shutil.copy2(cached, destination)

    return cache_hit

def load_existing_cost(version_dir: Path) -> CostTracker:
    tracker = CostTracker()
    cost_path = version_dir / "cost.json"

    if not cost_path.exists():
        return tracker

    try:
        existing = json.loads(cost_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return tracker

    # Preserve earlier stages while making voice reruns idempotent.
    tracker.items.extend(
        item
        for item in existing.get("items", [])
        if not (
            item.get("stage") == "voice"
            and item.get("provider") == "local_silence_stub"
        )
    )

    return tracker

def update_run_manifest(
    version_dir: Path,
    client_name: str,
    storyboard: dict,
    voice_path: Path,
    report: dict,
):
    manifest_path = version_dir / "manifest.json"
    existing: dict = {}

    if manifest_path.exists():
        try:
            existing = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            existing = {}

    original_created_at = existing.pop("created_at", None)

    outputs = dict(existing.get("outputs", {}))
    outputs.update({
        "storyboard": str(version_dir / "work" / "storyboard.json"),
        "voice": str(voice_path),
        "voice_dir": str(version_dir / "work" / "voice"),
        "cost": str(version_dir / "cost.json"),
        "manifest": str(manifest_path),
    })

    history = list(existing.get("stage_history", []))

    if not history and existing.get("stage"):
        history.append(existing["stage"])

    if "step2_voice_stub" not in history:
        history.append("step2_voice_stub")

    updated = {
        **existing,
        "client": client_name,
        "run": version_dir.name,
        "length_seconds": storyboard["length_seconds"],
        "language": storyboard["language"],
        "stage": "step2_voice_stub",
        "status": "voice_stub_ready",
        "stage_history": history,
        "voice_audio_cache_hits": report["audio_cache_hits"],
        "voice_audio_cache_misses": report["audio_cache_misses"],
        "outputs": outputs,
    }

    if original_created_at:
        updated["run_created_at"] = original_created_at

    write_manifest(manifest_path, updated)

def run_voice_stage(
    brand,
    client_name: str,
    version_dir: Path,
    storyboard: dict,
) -> Path:
    if not is_stub_mode():
        raise AdForgeError(
            "Real Azure TTS is not wired yet.",
            "Set ADFORGE_STUB_MODE=true in .env for Step 2 stub mode."
        )

    work_dir = version_dir / "work"
    work_dir.mkdir(parents=True, exist_ok=True)

    client_dir = version_dir.parent.parent
    languages = selected_languages(storyboard)

    timeline_start = 0.0
    output_scenes: list[dict] = []
    cache_hits = 0
    cache_misses = 0

    for index, scene in enumerate(storyboard["scenes"], start=1):
        try:
            duration_s = float(scene["duration_s"])
            scene_name = str(scene["scene"])
            texts = scene["text"]
        except (KeyError, TypeError, ValueError) as error:
            raise AdForgeError(
                f"Invalid scene {index} in storyboard: {error}",
                "Regenerate this run with --stage script."
            )

        if duration_s <= 0:
            raise AdForgeError(
                f"Scene '{scene_name}' has invalid duration {duration_s}.",
                "Set a positive scene duration or regenerate the script."
            )

        tracks: dict[str, dict] = {}

        for language in languages:
            text = texts.get(language)
            if not isinstance(text, str) or not text.strip():
                raise AdForgeError(
                    f"Scene '{scene_name}' has no usable {language} text.",
                    "Regenerate the script with all required language fields."
                )

            relative_audio = (
                Path("voice")
                / language
                / f"{index:02d}_{scene_name}.wav"
            )
            destination = work_dir / relative_audio

            hit = place_cached_audio(
                client_dir=client_dir,
                language=language,
                duration_s=duration_s,
                destination=destination,
            )

            if hit:
                cache_hits += 1
            else:
                cache_misses += 1

            tracks[language] = {
                "text": text,
                "audio": relative_audio.as_posix(),
                "audio_format": "wav_pcm_s16le_mono_16000hz",
                "duration_s": round(duration_s, 4),
                "contains_speech": False,
                "timing_mode": "proportional_stub",
                "future_tts": STUB_VOICES[language],
                "word_timings": proportional_word_timings(
                    text=text,
                    duration_s=duration_s,
                    timeline_start_s=timeline_start,
                ),
            }

        scene_end = timeline_start + duration_s

        output_scenes.append({
            "scene": scene_name,
            "start_s": round(timeline_start, 4),
            "end_s": round(scene_end, 4),
            "duration_s": round(duration_s, 4),
            "tracks": tracks,
        })

        timeline_start = scene_end

    expected_length = float(storyboard["length_seconds"])
    duration_delta = round(timeline_start - expected_length, 4)

    report = {
        "schema_version": 1,
        "client": client_name,
        "run": version_dir.name,
        "mode": "stub_silence",
        "generated_by": "s2_voice_stub_v1",
        "storyboard_hash": stable_hash(storyboard),
        "length_seconds_requested": expected_length,
        "total_timeline_duration_s": round(timeline_start, 4),
        "duration_delta_s": duration_delta,
        "languages": languages,
        "audio_cache_hits": cache_hits,
        "audio_cache_misses": cache_misses,
        "azure_api_called": False,
        "warning": (
            "WAV files contain silence, not speech. Word timings are "
            "proportional estimates and must be replaced by real TTS "
            "word boundaries."
        ),
        "scenes": output_scenes,
    }

    voice_path = work_dir / "voice.json"
    voice_path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    cost = load_existing_cost(version_dir)
    cost.add(
        stage="voice",
        provider="local_silence_stub",
        units=len(output_scenes) * len(languages),
        unit_name="scene_audio_files",
        unit_cost_usd=0.0,
        note="Silent WAV test files; no TTS API usage.",
    )
    cost.write(version_dir / "cost.json")

    update_run_manifest(
        version_dir=version_dir,
        client_name=client_name,
        storyboard=storyboard,
        voice_path=voice_path,
        report=report,
    )

    print(
        f"Voice audio cache: {cache_hits} hits, "
        f"{cache_misses} misses"
    )

    return voice_path
