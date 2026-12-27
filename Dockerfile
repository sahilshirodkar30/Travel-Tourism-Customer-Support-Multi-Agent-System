
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PIP_NO_CACHE_DIR=1

WORKDIR /srv

# Install dependencies
COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt \
    && useradd -r -u 10001 travelmultiagent_user

# Copy application
COPY app ./app
COPY guardrails ./guardrails
COPY main.py ./main.py

# Set permissions
RUN chown -R travelmultiagent_user:travelmultiagent_user /srv

# Run as non-root user
USER travelmultiagent_user

# Application port
EXPOSE 8000

# Start FastAPI application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
