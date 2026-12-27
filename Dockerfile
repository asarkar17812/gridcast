# The daily forecast's code with exactly the frozen Python and packages, on a Debian that still gets security fixes.
# How to use it: docs/container.md. It holds no source data: that is mounted when it runs, read-only.
FROM ghcr.io/astral-sh/uv:0.14.0@sha256:63f073253f2826c7776cfd6072c08003422c4ada0ed87c7edc734ad2358f2c7f AS uv

FROM debian:trixie-slim@sha256:faa19aad47c2bab02ff384beff2e98af8a452d6a089015a639b502e123d48979
# libgomp1: LightGBM's threads; git: the tests of the ledger upload
RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates git libgomp1 \
 && rm -rf /var/lib/apt/lists/*

# Debian has a newer Python, and the official image of 3.10.11 sits on a Debian without updates, so uv installs it
COPY --from=uv /uv /usr/local/bin/uv
ENV UV_PYTHON_INSTALL_DIR=/opt/python UV_LINK_MODE=copy UV_NO_CACHE=1
RUN uv python install 3.10.11 && uv venv --python 3.10.11 /opt/venv
ENV PATH=/opt/venv/bin:$PATH PYTHONPATH=/app/src PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
# One thread for matrix products, and waiting threads that sleep: measured in docs/container.md
ENV OPENBLAS_NUM_THREADS=1 OMP_WAIT_POLICY=PASSIVE

WORKDIR /app
COPY requirements-lock.txt .
RUN uv pip install --python /opt/venv --no-deps --only-binary :all: -r requirements-lock.txt

COPY . .
# where the data folders are mounted, and /shadow, where a shadow run writes
RUN useradd --uid 1000 --create-home gridcast && mkdir -p data/bronze data/silver data/live /shadow && chown gridcast data data/* /shadow
USER gridcast
CMD ["python", "scripts/remake_days.py"]
