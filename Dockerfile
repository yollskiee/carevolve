# syntax=docker/dockerfile:1
FROM python:3.12-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76 AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /srv/carevolve
# libgomp: the OpenMP runtime XGBoost loads
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/* \
    && useradd --system --uid 10001 carevolve
COPY requirements-app.lock .
RUN pip install --require-hashes -r requirements-app.lock
COPY carevolve carevolve
COPY db db

# one-shot job: creates the tables and publishes the data files into Postgres
FROM base AS seed
COPY data data
COPY models models
COPY reports/tables reports/tables
USER carevolve
CMD ["python", "-m", "carevolve.data.seed"]

# the web app: it holds the model artefacts, but no data files, so every result comes from the database
FROM base AS app
COPY models/07_role_model.json models/07_specialisations.joblib models/
COPY app app
COPY .streamlit .streamlit
USER carevolve
EXPOSE 8501
HEALTHCHECK --interval=10s --timeout=3s --start-period=30s --retries=5 \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8501/_stcore/health', timeout=2)"]
# inside the container the server must listen on all interfaces; compose publishes it to this computer only.
# browser.serverAddress: without it Streamlit asks an outside service for this network's public address at start
CMD ["streamlit", "run", "app/Home.py", "--server.address=0.0.0.0", "--server.headless=true", "--browser.serverAddress=localhost", \
     "--client.showErrorDetails=none"]
