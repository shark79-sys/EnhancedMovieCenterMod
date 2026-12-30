#!/bin/sh
# Builds dist/enigma2-plugin-extensions-enhancedmoviecenter_<version>_all.ipk
# Needs: ar, tar, python3 with polib (pip install polib)
set -e
cd "$(dirname "$0")"
VERSION=${1:-4.2.3}
PKG=enigma2-plugin-extensions-enhancedmoviecenter
PY=build/data/usr/lib/enigma2/python
DEST=$PY/Plugins/Extensions/EnhancedMovieCenter
rm -rf build && mkdir -p "$DEST" build/control build/data/etc/enigma2 dist
for d in Converter Renderer Sources; do mkdir -p $PY/Components/$d; cp Components/$d/*.py $PY/Components/$d/; done
cp -r src/. "$DEST/"
cp LICENSE NOTICE "$DEST/"
cp etc/*.cfg build/data/etc/enigma2/
find build/data \( -name __pycache__ -o -name 'Makefile*' \) -prune -exec rm -rf {} +
python3 - "$DEST" <<'P'
import glob, os, sys, polib
for f in glob.glob("po/*.po"):
    d = f"{sys.argv[1]}/locale/{os.path.basename(f)[:-3]}/LC_MESSAGES"
    os.makedirs(d, exist_ok=True)
    polib.pofile(f).save_as_mofile(d + "/EnhancedMovieCenter.mo")
P
cat > build/control/control <<C
Package: $PKG
Version: $VERSION
Description: Enhanced Movie Center with two-line movie list and automatic cover download. Mod by shark79
Section: extra
Priority: optional
Maintainer: shark79
Architecture: all
Depends: enigma2
Recommends: python3-requests, python3-mutagen
License: GPL-3.0-or-later
C
for f in etc/*.cfg; do echo "/etc/enigma2/$(basename $f)"; done > build/control/conffiles
printf '#!/bin/sh\nrm -rf /usr/lib/enigma2/python/Plugins/Extensions/EnhancedMovieCenter/__pycache__\necho "Enhanced Movie Center installed. Restart the GUI."\nexit 0\n' > build/control/postinst
printf '#!/bin/sh\n[ "$1" = upgrade ] && exit 0\nrm -rf /usr/lib/enigma2/python/Plugins/Extensions/EnhancedMovieCenter\nexit 0\n' > build/control/postrm
find build/data -type d -exec chmod 755 {} +; find build/data -type f -exec chmod 644 {} +
chmod 755 build/control/postinst build/control/postrm "$DEST"/script/*.sh
echo "2.0" > build/debian-binary
( cd build/data && tar --owner=0 --group=0 --numeric-owner -czf ../data.tar.gz ./etc ./usr )
( cd build/control && tar --owner=0 --group=0 --numeric-owner -czf ../control.tar.gz ./control ./conffiles ./postinst ./postrm )
OUT=dist/${PKG}_${VERSION}_all.ipk
rm -f "$OUT"
( cd build && ar r "../$OUT" debian-binary control.tar.gz data.tar.gz 2>/dev/null )
echo "built $OUT"
