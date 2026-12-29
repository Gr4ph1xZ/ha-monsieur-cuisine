#!/bin/sh
# Plattformen ändern sich oft: beim Start die neueste Fassung holen. Sie liegt
# in /data und bleibt bei einem Neustart erhalten. Ohne Internet läuft die
# vorhandene weiter.
APP="${APP_DIR:-/app}"
LIB="${LIB_DIR:-/data/lib}"
mkdir -p "$LIB" 2>/dev/null && [ -w "$LIB" ] || { LIB=/tmp/lib; mkdir -p "$LIB"; }
export PYTHONPATH="$LIB" PATH="$LIB/bin:$PATH"

if python -c "import yt_dlp, imageio_ffmpeg" 2>/dev/null; then
  WANT="yt-dlp[default,curl-cffi]"; LIMIT=120
else
  echo "Erster Start: Pakete werden geladen, das dauert ein bis zwei Minuten"
  WANT="-r $APP/requirements.txt"; LIMIT=900
fi
# shellcheck disable=SC2086
if timeout "$LIMIT" pip install --quiet --no-cache-dir --disable-pip-version-check --root-user-action=ignore \
    --upgrade --target "$LIB" $WANT; then
  echo "yt-dlp ist aktuell"
else
  echo "yt-dlp nicht aktualisiert, nutze die vorhandene Fassung"
fi
exec python "$APP/helper.py"
