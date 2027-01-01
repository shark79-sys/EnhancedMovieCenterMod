#!/bin/sh
# Builds dist/enigma2-plugin-extensions-emcmod_<version>_all.ipk
# Needs: ar, tar, python3 with polib (pip install polib)
set -e
cd "$(dirname "$0")"
VERSION=${1:-5.2.1}
PKG=enigma2-plugin-extensions-emcmod
PY=build/data/usr/lib/enigma2/python
DEST=$PY/Plugins/Extensions/EMCMod
rm -rf build && mkdir -p "$DEST/defaults" build/control dist
for d in Converter Renderer Sources; do mkdir -p $PY/Components/$d; cp Components/$d/*.py $PY/Components/$d/; done
cp -r src/. "$DEST/"
cp LICENSE NOTICE CHANGELOG.md "$DEST/"
cp etc/*.cfg "$DEST/defaults/"
find build/data \( -name __pycache__ -o -name 'Makefile*' \) -prune -exec rm -rf {} +
python3 - "$DEST" <<'P'
import glob, os, sys, polib
for f in glob.glob("po/*.po"):
    d = f"{sys.argv[1]}/locale/{os.path.basename(f)[:-3]}/LC_MESSAGES"
    os.makedirs(d, exist_ok=True)
    polib.pofile(f).save_as_mofile(d + "/EMCMod.mo")
P
cat > build/control/control <<C
Package: $PKG
Version: $VERSION
Description: EMC Mod Standalone - movie list and player based on the Enhanced Movie Center, can be installed next to it. Mod by shark79
Section: extra
Priority: optional
Maintainer: shark79
Architecture: all
Depends: enigma2
Recommends: python3-requests, python3-mutagen
License: GPL-3.0-or-later
C
cp packaging/postinst packaging/postrm build/control/
find build/data -type d -exec chmod 755 {} +; find build/data -type f -exec chmod 644 {} +
chmod 755 build/control/postinst build/control/postrm "$DEST"/script/*.sh
echo "2.0" > build/debian-binary
( cd build/data && tar --owner=0 --group=0 --numeric-owner -czf ../data.tar.gz ./usr )
( cd build/control && tar --owner=0 --group=0 --numeric-owner -czf ../control.tar.gz ./control ./postinst ./postrm )
OUT=dist/${PKG}_${VERSION}_all.ipk
rm -f "$OUT"
( cd build && ar r "../$OUT" debian-binary control.tar.gz data.tar.gz 2>/dev/null )
echo "built $OUT"
