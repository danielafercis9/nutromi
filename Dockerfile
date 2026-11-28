# Nutromi recommendation API. Built by Hugging Face Spaces (or any Docker host) from this repo.
FROM python:3.12-slim

# xgboost needs the OpenMP runtime
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*

# Spaces run the container as user 1000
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
ENV PYTHONPATH=/app/src \
    NUTROMI_INTERACTIONS_PATH=/tmp/nutromi/interactions.jsonl

EXPOSE 7860
CMD ["uvicorn", "nutromi.api:app", "--host", "0.0.0.0", "--port", "7860"]
