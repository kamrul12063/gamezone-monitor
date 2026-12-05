# Game Zone Monitor API in a container
#   docker build -t gamezone-monitor .
#   docker run -d --name gamezone -p 8000:8000 -e SEED_DEMO=1 -v gamezone-data:/data gamezone-monitor
#   open http://127.0.0.1:8000/docs
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    GAMEZONE_DB=/data/gamezone.db

WORKDIR /app

# Install only what the API needs at runtime (tests stay out of the image)
RUN pip install --no-cache-dir "fastapi>=0.110" "uvicorn>=0.29"

COPY gamezone/ ./gamezone/

# Run as a normal user, keep the SQLite database in a volume
RUN useradd --create-home appuser && mkdir -p /data && chown appuser /data
USER appuser
VOLUME ["/data"]

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/status')" || exit 1

# SEED_DEMO=1 fills the database with one simulated day before the API starts
CMD ["sh", "-c", "if [ \"$SEED_DEMO\" = \"1\" ]; then python -m gamezone.simulate --db \"$GAMEZONE_DB\"; fi; exec uvicorn gamezone.app:app --host 0.0.0.0 --port 8000"]
