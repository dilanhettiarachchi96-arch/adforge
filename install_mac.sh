#!/usr/bin/env bash
set -euo pipefail

echo "[AdForge] Step 0 installer"
echo "--------------------------"

if ! command -v python3 >/dev/null 2>&1; then
  echo "ERROR: Python 3 not found."
  echo "ACTION: Install Python 3.11+ from python.org or Homebrew, then rerun: bash install_mac.sh"
  exit 1
fi

python3 -m venv .venv
source .venv/bin/activate

python -m pip install --upgrade pip
pip install -r requirements.txt

mkdir -p library/fonts

if [ ! -f library/fonts/NotoSansSinhala-Regular.ttf ]; then
  echo "[AdForge] Downloading Noto Sans Sinhala..."
  curl -fsSL -o library/fonts/NotoSansSinhala-Regular.ttf \
    "https://github.com/google/fonts/raw/main/ofl/notosanssinhala/NotoSansSinhala%5Bwdth%2Cwght%5D.ttf" || {
      echo "ERROR: Could not download Noto Sans Sinhala."
      echo "ACTION: Check internet connection, then rerun: bash install_mac.sh"
      exit 1
    }
fi

if [ ! -f library/fonts/Inter.ttf ]; then
  echo "[AdForge] Downloading Inter..."
  curl -fsSL -o library/fonts/Inter.ttf \
    "https://github.com/google/fonts/raw/main/ofl/inter/Inter%5Bopsz%2Cwght%5D.ttf" || {
      echo "ERROR: Could not download Inter font."
      echo "ACTION: Check internet connection, then rerun: bash install_mac.sh"
      exit 1
    }
fi

if [ ! -f .env ]; then
  cp .env.example .env
fi

if ! command -v node >/dev/null 2>&1; then
  echo "WARNING: Node.js not found. OK for Step 0. Required before Remotion render stages."
  echo "ACTION LATER: Install Node 18+."
else
  echo "[AdForge] Node found: $(node --version)"
fi

if ! command -v ffmpeg >/dev/null 2>&1; then
  echo "WARNING: FFmpeg not found. OK for Step 0. Required before audio/render stages."
  echo "ACTION LATER: Install FFmpeg. Recommended with Homebrew: brew install ffmpeg"
else
  echo "[AdForge] FFmpeg found: $(ffmpeg -version | head -n 1)"
fi

echo "[AdForge] Done."
echo "ACTION: Run: source .venv/bin/activate"
