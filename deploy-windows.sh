#!/usr/bin/env bash
set -euo pipefail

WIN_USER="willi"
WIN_PROJECT="/mnt/c/Users/$WIN_USER/projects/faustus"
WSL_PROJECT="$(cd "$(dirname "$0")" && pwd)"

UV_WSL="/mnt/c/Users/$WIN_USER/.local/bin/uv.exe"
UV_WIN="C:\\Users\\$WIN_USER\\.local\\bin\\uv.exe"

PS="powershell.exe -ExecutionPolicy ByPass -Command"

# Step 1: Ensure uv is installed on Windows
if [[ ! -f "$UV_WSL" ]]; then
    echo "Installing uv on Windows..."
    $PS "irm https://astral.sh/uv/install.ps1 | iex"
    if [[ ! -f "$UV_WSL" ]]; then
        echo "ERROR: uv install failed. Expected at $UV_WSL"
        exit 1
    fi
fi
echo "uv: $("$UV_WSL" --version 2>/dev/null | tr -d '\r')"

# Step 2: Ensure Python is installed via uv
echo "Ensuring Python is available on Windows..."
"$UV_WSL" python install

# Step 3: Sync project files to Windows filesystem
echo "Syncing project to $WIN_PROJECT..."
mkdir -p "$WIN_PROJECT"
rsync -a --delete \
    --exclude '.venv/' \
    --exclude '__pycache__/' \
    --exclude '.git/' \
    --exclude '.pytest_cache/' \
    --exclude '.mypy_cache/' \
    --exclude '.ruff_cache/' \
    --exclude 'tests/' \
    "$WSL_PROJECT/" "$WIN_PROJECT/"

# Step 4: Install dependencies on Windows
WIN_PATH=$(wslpath -w "$WIN_PROJECT")
echo "Installing dependencies at $WIN_PATH..."
$PS "cd '$WIN_PATH'; & '$UV_WIN' sync --no-dev"

# Step 5: Create launcher batch file
cat > "$WIN_PROJECT/faustus.bat" << 'BATCH'
@echo off
cd /d "%~dp0"
uv run faustus %*
BATCH

echo ""
echo "Deployed to $WIN_PATH"
echo "Run from Windows: double-click faustus.bat or run 'uv run faustus' in the project dir"
