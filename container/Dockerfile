# syntax=docker/dockerfile:1
# Two targets from one file:
#   bench : fixed C++/Python toolchain for compilation, tests, experiments and
#           benchmarks (no Node, no Claude Code, no network at run time).
#   dev   : bench + git + Node.js + Claude Code for interactive development.
# The base image is pinned by digest (same base as benchmarks/linux, PR #7).
# Debian apt packages are NOT pinned by version; the exact package list of
# the image used for a run is recorded in that run's environment files.
FROM debian:bookworm-slim@sha256:99c0b25c46d0214d5a2091092e7908907dcaecd6a962cde0ac700acee222b6f3 AS bench
ARG UID=1000
ARG GID=1000
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      g++ make python3 python3-matplotlib python3-numpy python3-pandas \
      util-linux procps coreutils ca-certificates \
 && rm -rf /var/lib/apt/lists/* \
 && groupadd -g "${GID}" dev \
 && useradd -m -u "${UID}" -g "${GID}" -s /bin/bash dev
ENV OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
    MPLBACKEND=Agg PYTHONDONTWRITEBYTECODE=1 LC_ALL=C.UTF-8
USER dev
WORKDIR /home/dev

FROM bench AS dev
ARG CLAUDE_CODE_VERSION=latest
USER root
RUN apt-get update \
 && apt-get install -y --no-install-recommends git nodejs npm ripgrep less file \
 && rm -rf /var/lib/apt/lists/* \
 && npm install -g "@anthropic-ai/claude-code@${CLAUDE_CODE_VERSION}" \
 && npm cache clean --force
USER dev
WORKDIR /workspace
CMD ["bash"]
