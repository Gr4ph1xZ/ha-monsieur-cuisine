#!/bin/sh
# Plattformen ändern sich oft: beim Start die neueste Fassung holen.
# Ohne Internet oder Schreibrecht läuft die mitgelieferte weiter.
timeout 120 pip install --quiet --no-cache-dir --upgrade "yt-dlp[default,curl-cffi]" 2>/dev/null \
  || echo "yt-dlp nicht aktualisiert, nutze die vorhandene Fassung"
exec python /app/helper.py
