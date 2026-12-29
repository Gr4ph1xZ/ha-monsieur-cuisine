FROM python:3.13-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir "yt-dlp[default,curl-cffi]"
COPY helper.py /app/helper.py
USER nobody
ENV PYTHONUNBUFFERED=1 XDG_CACHE_HOME=/tmp
EXPOSE 8787
CMD ["python", "/app/helper.py"]
