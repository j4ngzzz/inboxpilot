# Stage 1: Build — install dependencies into a clean venv layer
FROM python:3.12-slim AS builder

WORKDIR /build

RUN pip install --no-cache-dir --upgrade pip hatchling

# Copy only the package manifest first so Docker can cache this layer
COPY pyproject.toml .

# Stub the package so pip install . resolves without the actual source
RUN mkdir -p app && touch app/__init__.py

RUN pip install --no-cache-dir .

# Stage 2: Runtime — lean image with only what's needed to run
FROM python:3.12-slim

WORKDIR /app

# Copy installed site-packages and entry-point scripts from builder
COPY --from=builder /usr/local/lib/python3.12/site-packages/ /usr/local/lib/python3.12/site-packages/
COPY --from=builder /usr/local/bin/ /usr/local/bin/

# Copy application source
COPY app/ ./app/

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
