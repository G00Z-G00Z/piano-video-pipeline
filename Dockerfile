# MIDIVisualizer (draws background, keyboard, falling notes and effects), pinned to v7.3.
FROM debian:bookworm-slim AS midivisualizer
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates git cmake make g++ pkg-config xorg-dev libgl1-mesa-dev libgtk-3-dev \
    libnotify-dev libasound2-dev
RUN git init /src \
    && git -C /src fetch --depth 1 https://github.com/kosua20/MIDIVisualizer.git 1c942137679bc1846fd278d1e57ff91c71e94b72 \
    && git -C /src checkout FETCH_HEAD
# adds MIDIVIZ_RAW_OUTPUT, to stream raw frames into ffmpeg instead of writing PNG files
COPY docker/midivisualizer-raw-output.patch /tmp/
RUN git -C /src apply /tmp/midivisualizer-raw-output.patch
# No FFmpeg headers on purpose: only its PNG export is used.
RUN cmake -S /src -B /build -DCMAKE_BUILD_TYPE=Release \
    && cmake --build /build -j"$(nproc)" --target MIDIVisualizer

FROM python:3.12-slim-bookworm AS runtime

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ffmpeg fluidsynth fluid-soundfont-gm fontconfig fonts-dejavu-core fonts-ebgaramond \
        tini xvfb xauth libgl1 libgl1-mesa-dri libgtk-3-0 libnotify4 libasound2 \
        libx11-6 libxrandr2 libxinerama1 libxcursor1 libxi6 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=midivisualizer /build/MIDIVisualizer /usr/local/bin/MIDIVisualizer
COPY --from=midivisualizer /src/LICENSE /usr/share/doc/midivisualizer/LICENSE
COPY --from=ghcr.io/astral-sh/uv:0.7.8 /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PROJECT_ENVIRONMENT=/opt/venv

LABEL org.opencontainers.image.title="piano-video" \
      org.opencontainers.image.description="Turn a piano MIDI recording into a video" \
      org.opencontainers.image.source="https://github.com/G00Z-G00Z/piano-video-pipeline" \
      org.opencontainers.image.licenses="MIT"

WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY README.md LICENSE ./
COPY src ./src
RUN uv sync --frozen --no-dev --no-editable
COPY assets ./assets
COPY config ./config
COPY pieces ./pieces

# Software OpenGL; writable caches for any user id (compose runs as the host user).
ENV PATH=/opt/venv/bin:$PATH HOME=/tmp MPLCONFIGDIR=/tmp/matplotlib \
    LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe PIANO_VIDEO_CONTAINER=1 \
    PIANO_VIDEO_DEFAULTS=/app/config/pipeline.toml
RUN useradd --create-home app
USER app

# tini reaps the X server that xvfb-run starts; as PID 1 it would hang.
ENTRYPOINT ["tini", "--", "piano-video"]
CMD ["--help"]

# Optional GPU drawing (compose.gpu-*.yaml): VirtualGL renders on the GPU what Xvfb shows.
FROM runtime AS gpu
USER root
ADD --checksum=sha256:df3f7788ce41b182a47c0d298e5cd6d2d63579522cb41825970b7726e825485e \
    https://github.com/VirtualGL/virtualgl/releases/download/3.1.5/virtualgl_3.1.5_amd64.deb /tmp/virtualgl.deb
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        /tmp/virtualgl.deb libegl1 libegl-mesa0 libglu1-mesa libxv1 libxtst6 mesa-utils \
    && rm -rf /var/lib/apt/lists/* /tmp/virtualgl.deb
# tells libglvnd about the NVIDIA driver the container toolkit mounts
RUN printf '%s' '{"file_format_version":"1.0.0","ICD":{"library_path":"libEGL_nvidia.so.0"}}' \
    > /usr/share/glvnd/egl_vendor.d/10_nvidia.json
USER app

FROM runtime AS test
USER root
RUN uv sync --frozen --no-editable
COPY tests ./tests
COPY launcher ./launcher
COPY compose.gpu-intel.yaml compose.gpu-nvidia.yaml ./
USER app
ENTRYPOINT ["tini", "--", "pytest", "-p", "no:cacheprovider"]
CMD []
