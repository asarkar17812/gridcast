# The daily forecast's code with exactly the frozen Python and packages, on a Debian that still gets security fixes.
# How to use it: docs/container.md. It holds no source data: that is mounted when it runs, read-only.
FROM ghcr.io/astral-sh/uv:0.14.0@sha256:63f073253f2826c7776cfd6072c08003422c4ada0ed87c7edc734ad2358f2c7f AS uv

FROM debian:trixie-slim@sha256:faa19aad47c2bab02ff384beff2e98af8a452d6a089015a639b502e123d48979 AS daily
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

# docker build --target mix: the same plus /opt/venv-mix, the second environment, for the mix of three methods. The packages of
# requirements-mix.txt, but PyTorch in its edition for the processor alone
FROM daily AS mix
USER root
RUN uv python install 3.12.10 && uv venv --python 3.12.10 /opt/venv-mix \
 && grep -v '^torch==\|^triton==\|^cuda-\|^nvidia-' requirements-mix.txt > /tmp/mix.txt \
 && echo 'torch @ https://download.pytorch.org/whl/cpu/torch-2.16.0%2Bcpu-cp312-cp312-manylinux_2_28_x86_64.whl#sha256=3fbb45061f100b1ecc181ae0f4cae84f485569b51b59d069dff1127e2afb199e' >> /tmp/mix.txt \
 && uv pip install --python /opt/venv-mix --no-deps --only-binary :all: -r /tmp/mix.txt && rm /tmp/mix.txt
USER gridcast

# docker build --target amazon: the system for every daily job on Amazon (docs/amazon.md). It adds the sign-in tool that uploads to GitHub
# need, GitHub's own published key, so that nobody can pose as GitHub, and /opt/venv-tools for the copy to a bucket. The jobs' code is not
# taken from here: it runs from the project folder on the network disk, a clone of this repository, as on any other computer
FROM mix AS amazon
USER root
RUN apt-get update && apt-get install -y --no-install-recommends openssh-client && rm -rf /var/lib/apt/lists/* \
 && uv venv --python 3.12.10 /opt/venv-tools && uv pip install --python /opt/venv-tools --no-deps --only-binary :all: -r requirements-amazon.txt \
 && echo '[ssh.github.com]:443 ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIOMqqnkVzrm0SdG6UOoqKLsabgH5C9okWi0dh2l9GKJl' > /etc/ssh/ssh_known_hosts
ENV GRIDCAST_MIX_PYTHON=/opt/venv-mix/bin/python GRIDCAST_TOOLS_PYTHON=/opt/venv-tools/bin/python
ENV GIT_SSH_COMMAND="ssh -i /key/id_ed25519 -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes -o BatchMode=yes -o ConnectTimeout=30"
USER gridcast

# without --target: the daily forecast alone
FROM daily
