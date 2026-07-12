FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080

RUN apt-get update \
    && apt-get install -y --no-install-recommends fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /srv

COPY app/backend/requirements.txt /srv/requirements.txt
RUN pip install --no-cache-dir -r /srv/requirements.txt

COPY formatter.py models.py parser.py schema_registry.py itr1_parser.py itr2_parser.py itr3_parser.py itr4_parser.py pdf_generator.py /srv/
COPY schemas /srv/schemas
COPY app/__init__.py /srv/app/__init__.py
COPY app/backend /srv/app/backend

RUN adduser --disabled-password --gecos "" --uid 10001 appuser \
    && chown -R appuser:appuser /srv
USER appuser

EXPOSE 8080
CMD ["sh", "-c", "uvicorn app.backend.api:app --host 0.0.0.0 --port ${PORT} --no-access-log"]
