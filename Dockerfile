FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/opt/hf

WORKDIR /srv

# CPU-only PyTorch: avoids several GB of CUDA libraries on a CPU server
RUN pip install torch --index-url https://download.pytorch.org/whl/cpu

COPY requirements.txt .
RUN pip install -r requirements.txt

# Download the embedding model at build time, so startup does not depend on it
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')"

RUN useradd -r -m -u 10001 -U appuser

COPY app ./app
COPY guardrails ./guardrails

RUN chown -R appuser:appuser /srv /opt/hf

USER appuser

EXPOSE 8000

# One worker only: sessions and approvals are held in memory
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]