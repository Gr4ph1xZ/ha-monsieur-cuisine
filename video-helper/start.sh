#!/bin/sh
# Plattformen ändern sich oft: beim Start die neueste Fassung holen. Alles
# liegt in /data und bleibt bei einem Neustart erhalten. Ohne Internet läuft
# die vorhandene weiter. Geladen wird im Hintergrund und einzeln, das Wichtigste
# zuerst: So antwortet der Dienst sofort, und eine langsame Leitung verliert nichts.
APP="${APP_DIR:-/app}"
LIB="${LIB_DIR:-/data/lib}"
mkdir -p "$LIB" 2>/dev/null && [ -w "$LIB" ] || { LIB=/tmp/lib; mkdir -p "$LIB"; }
export PYTHONPATH="$LIB" PATH="$LIB/bin:$PATH"

has() { python -c "import importlib.util as u, sys; sys.exit(u.find_spec('$1') is None)"; }
get() {
  timeout 3600 pip install --quiet --no-cache-dir --disable-pip-version-check --root-user-action=ignore \
    --retries 5 --upgrade --target "$LIB" "$1" 2>&1 | grep -v "^WARNING: Target directory" 
  if has "$2"; then echo "$2 ist bereit"; else echo "$2 konnte nicht geladen werden"; fi
}

if has yt_dlp && has imageio_ffmpeg; then
  get "yt-dlp[default,curl-cffi]" yt_dlp &
else
  echo "Erster Start: Pakete werden geladen. Das dauert je nach Leitung einige Minuten."
  { has yt_dlp || get "yt-dlp[default,curl-cffi]" yt_dlp
    has imageio_ffmpeg || get imageio-ffmpeg imageio_ffmpeg
    has deno || get deno deno
  } &
fi
exec python "$APP/helper.py"
