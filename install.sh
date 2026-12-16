#!/usr/bin/env bash
set -euo pipefail

PREFIX="/usr/local"
SKIP_DEPS=0

for arg in "$@"; do
  case "$arg" in
    --prefix=*)
      PREFIX="${arg#*=}"
      ;;
    --skip-deps|--no-deps)
      SKIP_DEPS=1
      ;;
    -h|--help)
      cat <<EOF
Usage: ./install.sh [OPTIONS]

Install GDM Settings Custom system-wide from source.

Options:
  --prefix=DIR    Installation prefix (default: /usr/local)
  --skip-deps     Skip installing distro build dependencies
  -h, --help      Show this help message
EOF
      exit 0
      ;;
    *)
      echo "Unknown option: $arg" >&2
      exit 1
      ;;
  esac
done

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

install_deps() {
  if command -v dnf >/dev/null 2>&1; then
    echo "Installing dependencies via dnf..."
    sudo dnf install -y \
      meson ninja-build blueprint-compiler gettext \
      python3-gobject python3-gobject-devel python3-cairo python3-pillow \
      gtk4-devel libadwaita-devel desktop-file-utils libappstream-glib
  elif command -v apt-get >/dev/null 2>&1; then
    echo "Installing dependencies via apt..."
    sudo apt-get update
    sudo apt-get install -y \
      meson ninja-build blueprint-compiler gettext \
      python3-gi python3-gi-cairo python-gi-dev python3-pil python3-dev \
      libgtk-4-dev libadwaita-1-dev libgirepository1.0-dev \
      desktop-file-utils appstream
  elif command -v pacman >/dev/null 2>&1; then
    echo "Installing dependencies via pacman..."
    sudo pacman -S --needed --noconfirm \
      meson ninja blueprint-compiler gettext \
      python-gobject python-cairo python-pillow \
      gtk4 libadwaita desktop-file-utils appstream
  elif command -v zypper >/dev/null 2>&1; then
    echo "Installing dependencies via zypper..."
    sudo zypper install -y \
      meson ninja blueprint-compiler gettext-tools \
      python3-gobject python3-gobject-devel python3-cairo python3-Pillow \
      gtk4-devel libadwaita-devel desktop-file-utils AppStream
  else
    echo "Could not detect supported package manager (dnf/apt/pacman/zypper)." >&2
    echo "Please install meson, blueprint-compiler, gtk4-devel, libadwaita-devel, pygobject-devel, and gettext manually, then re-run with --skip-deps." >&2
    exit 1
  fi
}

if [[ "$SKIP_DEPS" -eq 0 ]]; then
  install_deps
fi

BUILD_DIR="$(mktemp -d)"
cleanup() {
  rm -rf "$BUILD_DIR"
}
trap cleanup EXIT

echo "Configuring build (prefix=$PREFIX)..."
meson setup "$BUILD_DIR" "$REPO_DIR" --prefix="$PREFIX"

echo "Building..."
meson compile -C "$BUILD_DIR"

echo "Validating schemas and metadata..."
meson test -C "$BUILD_DIR" --print-errorlogs

echo "Installing (requires sudo)..."
sudo meson install -C "$BUILD_DIR"

echo ""
echo "GDM Settings Custom installed successfully!"
echo "Launch from your app menu or run: gdm-settings-custom"
