#!/usr/bin/env bash
set -euo pipefail
shopt -s inherit_errexit

for v in UV_VERSION UV_SHA256 PYTHON_VERSION; do
  [ -n "${!v:-}" ] || { echo "$v is required" >&2; exit 1; }
done
for t in curl sha256sum tar; do
  command -v "$t" >/dev/null || { echo "$t is required" >&2; exit 1; }
done

here="$(cd "$(dirname "$0")" && pwd)"
tools="${FBX_CI_TOOLS:-$HOME/.cache/fbx-workbench-ci}"
run="${RUNNER_TEMP:-$(mktemp -d)}/fbx-workbench-ci"
rm -rf "$run"
mkdir -p "$tools/downloads" "$run"

url="https://github.com/astral-sh/uv/releases/download/$UV_VERSION/uv-x86_64-unknown-linux-gnu.tar.gz"
uv_tar="$tools/downloads/uv-$UV_VERSION.tar.gz"
if [ ! -f "$uv_tar" ]; then
  curl -sSfL --retry 40 --retry-all-errors --retry-delay 20 --retry-max-time 900 -o "$uv_tar.part" "$url" \
    || { rm -f "$uv_tar.part"; echo "could not download $url" >&2; exit 1; }
  mv "$uv_tar.part" "$uv_tar"
fi
echo "$UV_SHA256  $uv_tar" | sha256sum -c --quiet - \
  || { rm -f "$uv_tar"; echo "$url does not have the pinned SHA-256" >&2; exit 1; }
tar -xzf "$uv_tar" -C "$run"
uv="$run/uv-x86_64-unknown-linux-gnu/uv"
"$uv" --version | grep -qF "uv $UV_VERSION " || { echo "$uv is not uv $UV_VERSION" >&2; exit 1; }

export UV_PYTHON_INSTALL_DIR="$tools/python" UV_CACHE_DIR="$tools/uv-cache" UV_HTTP_RETRIES=20
"$uv" python install --quiet "$PYTHON_VERSION"
venv="$run/venv"
"$uv" venv --quiet --python "$PYTHON_VERSION" --python-preference only-managed "$venv"
"$uv" pip install --quiet --require-hashes --python "$venv/bin/python" -r "$here/ci-requirements.txt"
"$venv/bin/python3" --version | grep -qxF "Python $PYTHON_VERSION" \
  || { echo "$venv/bin/python3 is not Python $PYTHON_VERSION" >&2; exit 1; }

if [ -n "${GITHUB_PATH:-}" ]; then
  echo "$venv/bin" >> "$GITHUB_PATH"
fi
echo "PASS: uv $UV_VERSION from its checked tarball, Python $PYTHON_VERSION with hash-checked cogapp, markdown-it-py and PyYAML"
