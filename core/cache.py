from pathlib import Path
import hashlib
import json

def stable_hash(data) -> str:
    raw = json.dumps(data, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()

def cache_key(stage: str, payload: dict) -> str:
    return f"{stage}_{stable_hash(payload)[:16]}"

def cache_path(client_dir: Path, stage: str, payload: dict, suffix: str) -> Path:
    key = cache_key(stage, payload)
    out = client_dir / "outputs" / "_cache" / stage
    out.mkdir(parents=True, exist_ok=True)
    return out / f"{key}.{suffix}"
