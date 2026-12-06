FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# System deps for WeasyPrint (HTML->PDF)
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        libcairo2 \
        libpango-1.0-0 \
        libpangoft2-1.0-0 \
        libpangocairo-1.0-0 \
        libgdk-pixbuf-2.0-0 \
        shared-mime-info \
        fonts-dejavu-core \
        fonts-noto-core \
        fonts-noto-extra \
        fonts-noto-color-emoji \
        fontconfig \
        fonts-liberation \
    && rm -rf /var/lib/apt/lists/* \
    && fc-cache -f \
    && fc-match -f '%{family}\n' 'Noto Sans' | grep -qi 'Noto Sans' \
    && fc-list :charset=20be | head -n 1 | grep -q .

# Install deps first (better layer caching)
COPY apps/api/requirements.txt /app/requirements.txt
RUN python -m pip install --upgrade pip \
    && pip install --no-cache-dir -r /app/requirements.txt

# Copy only docker helper scripts; app code is mounted in compose for dev.
COPY apps/api/docker /app/docker

RUN chmod +x /app/docker/entrypoint.sh

EXPOSE 8000

ENTRYPOINT ["/app/docker/entrypoint.sh"]

CMD ["gunicorn", "gifts_api.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", "--access-logfile", "-", "--error-logfile", "-"]
