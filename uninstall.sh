#!/usr/bin/env bash
set -euo pipefail

PREFIX="/usr/local"

for arg in "$@"; do
  case "$arg" in
    --prefix=*)
      PREFIX="${arg#*=}"
      ;;
    -h|--help)
      cat <<EOF
Usage: ./uninstall.sh [OPTIONS]

Uninstall GDM Settings Custom installed under PREFIX.

Options:
  --prefix=DIR    Installation prefix used during install (default: /usr/local)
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

APP_ID="io.github.heyshiivam556.GdmSettingsCustom"
PROJECT="gdm-settings-custom"

echo "Removing GDM Settings Custom from $PREFIX (requires sudo)..."
sudo rm -f \
  "$PREFIX/bin/$PROJECT" \
  "$PREFIX/share/applications/${APP_ID}.desktop" \
  "$PREFIX/share/dbus-1/services/${APP_ID}.service" \
  "$PREFIX/share/metainfo/${APP_ID}.metainfo.xml" \
  "$PREFIX/share/icons/hicolor/scalable/apps/${APP_ID}.svg" \
  "$PREFIX/share/icons/hicolor/symbolic/apps/${APP_ID}-symbolic.svg" \
  "$PREFIX/share/glib-2.0/schemas/${APP_ID}"*.gschema.xml

sudo rm -rf "$PREFIX/share/$PROJECT"

for py_dir in $(python3 -c 'import sysconfig; p={"base": "'"$PREFIX"'", "platbase": "'"$PREFIX"'"}; print(sysconfig.get_path("purelib", vars=p)); print(sysconfig.get_path("platlib", vars=p))' | sort -u); do
  if [[ -d "$py_dir/gdms" ]]; then
    sudo rm -rf "$py_dir/gdms"
  fi
done

if command -v glib-compile-schemas >/dev/null 2>&1 && [[ -d "$PREFIX/share/glib-2.0/schemas" ]]; then
  sudo glib-compile-schemas "$PREFIX/share/glib-2.0/schemas"
fi
if command -v gtk4-update-icon-cache >/dev/null 2>&1 && [[ -d "$PREFIX/share/icons/hicolor" ]]; then
  sudo gtk4-update-icon-cache -q -t -f "$PREFIX/share/icons/hicolor" || true
fi
if command -v update-desktop-database >/dev/null 2>&1 && [[ -d "$PREFIX/share/applications" ]]; then
  sudo update-desktop-database -q "$PREFIX/share/applications" || true
fi

echo "GDM Settings Custom uninstalled."
