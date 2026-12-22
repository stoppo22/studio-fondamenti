#!/bin/zsh
# Uso: ./scatta.sh   scrive bozze/scatti/<direzione>-<schermata>-<tema>.png
cd "${0:A:h}"; mkdir -p scatti; P=$(mktemp -d)
n=0
for f in a-regolo b-foglio c-griglia; do for s in esame report; do for t in chiaro scuro; do
 "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --user-data-dir="$P/$f$s$t" --no-first-run --disable-sync --allow-file-access-from-files --hide-scrollbars --window-size=1440,900 --force-device-scale-factor=1.5 --virtual-time-budget=1500 --screenshot="$PWD/scatti/$f-$s-$t.png" "file://$PWD/$f.html?s=$s&t=$t" >/dev/null 2>&1 &
 (( ++n % 4 == 0 )) && wait
done; done; done; wait; ls scatti
