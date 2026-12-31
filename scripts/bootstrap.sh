#!/usr/bin/env bash
# Scenario Factory bootstrap (idempotent): sandbox setup, CI and local.
#   scripts/bootstrap.sh [--venv PATH]
# - --venv PATH: create a Python 3.12 venv at PATH (if absent) and install requirements.txt into it;
#   without it, requirements.txt goes into ${PYTHON:-python3}.
# - Linux: esmini v3.13.0 (esmini-bin_Linux.zip, sha256-pinned) into .esmini/bin (skipped if present).
#   macOS/local: set ESMINI_BIN to an existing esmini bin directory instead.
# - XSDs listed in scripts/schemas.sha256 into .cache/schemas/, verified against the pins.
# Prints ESMINI_BIN=<path> last; appends it to $GITHUB_ENV when running in GitHub Actions.
set -euo pipefail

ESMINI_TAG="v3.13.0"
ESMINI_ZIP_URL="https://github.com/esmini/esmini/releases/download/${ESMINI_TAG}/esmini-bin_Linux.zip"
ESMINI_ZIP_SHA256="6c7688ca939ccdb0cf33f67f246e902834d235b473476180b31a2bc5a954c771"
SCHEMA_BASE_URL="https://raw.githubusercontent.com/esmini/esmini/${ESMINI_TAG}/resources/schema"

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

VENV=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --venv) VENV="${2:?--venv needs a path}"; shift 2 ;;
    *) echo "usage: scripts/bootstrap.sh [--venv PATH]" >&2; exit 3 ;;
  esac
done

sha256_of() {
  if command -v sha256sum >/dev/null; then sha256sum "$1" | cut -d' ' -f1; else shasum -a 256 "$1" | cut -d' ' -f1; fi
}

# --- Python dependencies ---------------------------------------------------------------------
if [[ -n "$VENV" ]]; then
  [[ -x "$VENV/bin/python" ]] || python3.12 -m venv "$VENV"
  PY="$VENV/bin/python"
else
  PY="${PYTHON:-python3}"
fi
if command -v uv >/dev/null; then
  uv pip install --quiet --python "$PY" -r requirements.txt
else
  "$PY" -m pip install --quiet --disable-pip-version-check -r requirements.txt
fi

# --- esmini ----------------------------------------------------------------------------------
if [[ "$(uname -s)" == "Linux" ]]; then
  ESMINI_BIN="$ROOT/.esmini/bin"
  if [[ ! -x "$ESMINI_BIN/esmini" ]]; then
    tmp="$(mktemp -d)"
    trap 'rm -rf "$tmp"' EXIT
    curl -sSfL --retry 3 -o "$tmp/esmini.zip" "$ESMINI_ZIP_URL"
    got="$(sha256_of "$tmp/esmini.zip")"
    if [[ "$got" != "$ESMINI_ZIP_SHA256" ]]; then
      echo "esmini zip sha256 mismatch: got $got, pinned $ESMINI_ZIP_SHA256" >&2
      exit 1
    fi
    unzip -q "$tmp/esmini.zip" 'esmini/bin/*' -d "$tmp"
    mkdir -p "$ROOT/.esmini"
    rm -rf "$ESMINI_BIN"
    mv "$tmp/esmini/bin" "$ESMINI_BIN"
  fi
  # A missing shared library makes some runs fail as F11 later; fail here with the fix instead.
  missing="$(ldd "$ESMINI_BIN/esmini" | awk '/not found/ {print $1}' | tr '\n' ' ')"
  if [[ -n "$missing" ]]; then
    echo "esmini needs missing shared libraries: $missing (Debian/Ubuntu: apt-get install -y libgl1)" >&2
    exit 1
  fi
else
  ESMINI_BIN="${ESMINI_BIN:-$ROOT/.esmini/bin}"
  [[ -x "$ESMINI_BIN/esmini" ]] || echo "warning: no esmini at $ESMINI_BIN (set ESMINI_BIN on non-Linux hosts)" >&2
fi

# --- XSDs (pinned) ---------------------------------------------------------------------------
SCHEMAS="$ROOT/.cache/schemas"
mkdir -p "$SCHEMAS"
while read -r pin path; do
  [[ -z "$pin" ]] && continue
  dest="$SCHEMAS/$path"
  if [[ ! -f "$dest" || "$(sha256_of "$dest")" != "$pin" ]]; then
    mkdir -p "$(dirname "$dest")"
    curl -sSfL --retry 3 -o "$dest" "$SCHEMA_BASE_URL/$path"
  fi
  got="$(sha256_of "$dest")"
  if [[ "$got" != "$pin" ]]; then
    echo "schema sha256 mismatch for $path: got $got, pinned $pin" >&2
    rm -f "$dest"
    exit 1
  fi
done < "$ROOT/scripts/schemas.sha256"

if [[ -n "${GITHUB_ENV:-}" ]]; then
  echo "ESMINI_BIN=$ESMINI_BIN" >> "$GITHUB_ENV"
fi
echo "ESMINI_BIN=$ESMINI_BIN"
