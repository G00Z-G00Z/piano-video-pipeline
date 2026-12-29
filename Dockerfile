FROM python:3.12-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ffmpeg fluidsynth fluid-soundfont-gm libcairo2 fonts-dejavu-core fonts-ebgaramond \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:0.7.8 /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PROJECT_ENVIRONMENT=/opt/venv

WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY README.md ./
COPY src ./src
RUN uv sync --frozen --no-dev --no-editable
COPY config ./config
COPY themes ./themes
COPY pieces ./pieces

# Writable caches for any user id (compose runs as the host user).
ENV PATH=/opt/venv/bin:$PATH HOME=/tmp MPLCONFIGDIR=/tmp/matplotlib
RUN useradd --create-home app
USER app

ENTRYPOINT ["piano-video"]
CMD ["--help"]
