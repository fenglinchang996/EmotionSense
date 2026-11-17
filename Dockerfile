FROM ghcr.io/astral-sh/uv:0.13.7-python3.12-trixie-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1

COPY pyproject.toml uv.lock ./

RUN uv sync --locked --no-dev --no-cache

COPY api/ ./api/
COPY utils/ ./utils/
COPY taxonomy/encoding.py ./taxonomy/encoding.py
COPY tasks/ ./tasks/

COPY artifacts/embeddinggemma-2-text/ ./artifacts/embeddinggemma-2-text/
COPY artifacts/short_text_go_compact_weighted.pt \
  artifacts/long_text_go_compact.pt \
  ./artifacts/

COPY web/dist/ ./web/dist/

CMD ["uv", "run", "--no-sync", "uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8080"]
