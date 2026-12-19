# Debian base pinned by digest. The run records the resolved package versions.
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
