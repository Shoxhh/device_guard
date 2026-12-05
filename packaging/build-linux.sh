#!/bin/sh
# Linux agenti arxivi: dist/deviceguard-<versiya>-linux.tar.gz
#   tar xzf deviceguard-*-linux.tar.gz && sudo ./deviceguard/install.sh --code XXXX-XXXX
set -eu
cd "$(dirname "$0")/.."
VER=$(sed -n 's/^__version__ = "\(.*\)"/\1/p' src/deviceguard/__init__.py)
OUT=dist/deviceguard-$VER-linux.tar.gz
TMP=$(mktemp -d)
mkdir -p "$TMP/deviceguard" dist
cp -r src pyproject.toml README.md LICENSE "$TMP/deviceguard/"
cp installer/linux/install.sh installer/linux/uninstall.sh installer/linux/deviceguard.service "$TMP/deviceguard/"
find "$TMP" -name __pycache__ -type d -prune -exec rm -rf {} +
tar -C "$TMP" -czf "$OUT" --owner=0 --group=0 deviceguard
rm -rf "$TMP"
sha256sum "$OUT"
