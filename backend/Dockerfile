FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install runtime dependencies only (exclude test-only packages for smaller images).
COPY requirements.runtime.txt ./requirements.runtime.txt
RUN pip install --upgrade pip && \
    pip install --no-cache-dir -r requirements.runtime.txt

# Copy only runtime sources and startup script.
COPY app ./app
COPY scripts/docker-entrypoint.sh ./scripts/docker-entrypoint.sh

# Prepare writable paths for settings + token refresh persistence and run as non-root.
RUN mkdir -p /app/data /run/secrets/google /var/lib/yt-automation && \
    addgroup --system app && \
    adduser --system --ingroup app app && \
    chown -R app:app /app /run/secrets/google /var/lib/yt-automation && \
    chmod +x /app/scripts/docker-entrypoint.sh

USER app
EXPOSE 8000

ENTRYPOINT ["/app/scripts/docker-entrypoint.sh"]

# Default process is API server. Worker deployments override this command.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
