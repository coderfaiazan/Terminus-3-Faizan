FROM public.ecr.aws/docker/library/python:3.13-slim-bookworm@sha256:01f42367a0a94ad4bc17111776fd66e3500c1d87c15bbd6055b7371d39c124fb

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        tmux \
        asciinema \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY . /app/environment/

# Generate derived data (databases etc.) from checked-in sources so rebuilds are deterministic.
RUN python3 /app/environment/tools/init_db.py \
    && chmod +x /app/environment/tools/run_task.sh \
    && mkdir -p /app/out /app/environment/data/journal

ENV TASK_ROOT=/app/environment
ENV PYTHONPATH=/app/environment
