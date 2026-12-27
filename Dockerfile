FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PIP_NO_CACHE_DIR=1

WORKDIR /srv

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt \
    && useradd -r -u 10001 -U travelmultiagent_user

COPY app ./app
COPY guardrails ./guardrails
COPY main.py ./main.py

RUN chown -R travelmultiagent_user:travelmultiagent_user /srv

USER travelmultiagent_user

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]