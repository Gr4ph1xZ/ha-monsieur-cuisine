FROM python:3.13-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
# deno: JavaScript-Laufzeit, ohne die YouTube nicht mehr zuverlässig geht
RUN pip install --no-cache-dir "yt-dlp[default,curl-cffi]" deno
COPY helper.py start.sh /app/
ENV PYTHONUNBUFFERED=1 XDG_CACHE_HOME=/tmp HOME=/tmp
EXPOSE 8787
CMD ["sh", "/app/start.sh"]
