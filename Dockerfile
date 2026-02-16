FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV AGENTO_MEMENTO_DB=/data/agento_memento.sqlite3

WORKDIR /app

COPY pyproject.toml README.md /app/
COPY src /app/src

RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir '.[api]'

VOLUME ["/data"]
EXPOSE 8080

CMD ["agento-memento", "serve", "--host", "0.0.0.0", "--port", "8080", "--db", "/data/agento_memento.sqlite3"]
