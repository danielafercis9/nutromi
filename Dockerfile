# Nutromi recommendation API. Built by Render (render.yaml) or any Docker host from this repo.
# Fits a 512 MB free instance: ~385 MB after startup, ~430 MB peak (measured).
FROM python:3.12-slim

# xgboost needs the OpenMP runtime
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*

RUN useradd -m -u 1000 user
WORKDIR /app

COPY requirements-api.txt .
RUN pip install --no-cache-dir -r requirements-api.txt

# code + the files the API reads at startup (nothing else from the pipeline is needed)
COPY --chown=user src/ src/
COPY --chown=user models/ models/
COPY --chown=user data/reference/ data/reference/
COPY --chown=user data/processed/catalog.parquet data/processed/recipe_ingredients.parquet data/processed/recipe_popularity.parquet data/processed/

USER user
# MALLOC_ARENA_MAX / ARROW_DEFAULT_MEMORY_POOL keep memory low on small instances
ENV PYTHONPATH=/app/src \
    NUTROMI_INTERACTIONS_PATH=/tmp/nutromi/interactions.jsonl \
    MALLOC_ARENA_MAX=2 \
    ARROW_DEFAULT_MEMORY_POOL=system \
    PYTHONUNBUFFERED=1

# Render sets $PORT (default 10000); 7860 elsewhere
EXPOSE 10000
CMD ["sh", "-c", "uvicorn nutromi.api:app --host 0.0.0.0 --port ${PORT:-7860}"]
