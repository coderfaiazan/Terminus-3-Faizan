FROM public.ecr.aws/docker/library/python:3.13-slim-bookworm@sha256:01f42367a0a94ad4bc17111776fd66e3500c1d87c15bbd6055b7371d39c124fb

# util-linux provides setpriv for the privilege drop; jq is the CLI the yq
# package drives. The declared registry packages are installed fresh here so
# the verifier never depends on anything the agent may have altered.
RUN apt-get update \
    && apt-get install -y --no-install-recommends util-linux jq \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \
    pytest==8.4.1 \
    pytest-json-ctrf==0.3.5 \
    jq==1.8.0 \
    yq==3.4.3 \
    PyYAML==6.0.2

COPY . /tests/

RUN mkdir -p /app/out /app/environment /logs/verifier

ENV RECON_ROOT=/app/environment
ENV PYTHONPATH=/app/environment

WORKDIR /app
