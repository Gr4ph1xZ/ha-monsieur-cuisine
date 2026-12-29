FROM python:3.13-slim
COPY helper.py start.sh requirements.txt /app/
# Manche Systeme haben beim Bauen kein Netz. Dann holt start.sh die Pakete beim ersten Start.
RUN timeout 240 pip install --no-cache-dir --timeout 20 --retries 1 -r /app/requirements.txt \
  || echo "Pakete werden beim ersten Start geladen"
ENV PYTHONUNBUFFERED=1 XDG_CACHE_HOME=/tmp HOME=/tmp
EXPOSE 8787
CMD ["sh", "/app/start.sh"]
