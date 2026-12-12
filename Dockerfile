# syntax=docker/dockerfile:1.7
FROM ubuntu:22.04@sha256:b000e69a50ff940390233025e7a337fb8469b509e2334fa4d018ac30f3e18cdb

ARG DEBIAN_FRONTEND=noninteractive
ARG ARDUPILOT_REPOSITORY=https://github.com/vjo101/ardupilot.git
ARG ARDUPILOT_REVISION=c93ea3a12fe4f77bef49a7ca99c5736c42c68c49
ARG GPSFUZZER_REVISION

LABEL org.opencontainers.image.title="GPSFuzzer SITL"
LABEL org.opencontainers.image.source="https://github.com/vjo101/GPSFUZZER"
LABEL io.gpsfuzzer.ardupilot.repository="${ARDUPILOT_REPOSITORY}"
LABEL io.gpsfuzzer.ardupilot.revision="${ARDUPILOT_REVISION}"
LABEL io.gpsfuzzer.revision="${GPSFUZZER_REVISION}"

ENV DEBIAN_FRONTEND=noninteractive \
    PATH="/opt/venv/bin:${PATH}" \
    HOME=/tmp \
    ARDUPILOT_HOME=/opt/ardupilot \
    GPSFUZZER_HOME=/opt/gpsfuzzer

RUN apt-get update && apt-get install -y --no-install-recommends \
      ca-certificates \
      git \
      build-essential \
      ccache \
      gawk \
      make \
      wget \
      valgrind \
      screen \
      python3 \
      python3-dev \
      python3-venv \
      python3-pip \
      python3-setuptools \
      python3-numpy \
      python3-psutil \
      python3-pyparsing \
      python3-pexpect \
      python3-matplotlib \
      python3-opencv \
      python3-scipy \
      python3-serial \
      python3-wxgtk4.0 \
      python3-yaml \
      xfonts-base \
      xterm \
      libtool \
      libxml2-dev \
      libxslt1-dev \
      pkg-config \
      libffi-dev \
    && rm -rf /var/lib/apt/lists/*

COPY . /opt/gpsfuzzer

RUN test -n "${GPSFUZZER_REVISION}" \
    && test "$(git -C /opt/gpsfuzzer rev-parse HEAD)" = "${GPSFUZZER_REVISION}" \
    && git config --system --add safe.directory /opt/gpsfuzzer \
    && python3 -m venv --system-site-packages /opt/venv \
    && /opt/venv/bin/python -m pip install --no-cache-dir \
         -r /opt/gpsfuzzer/requirements.txt \
         MAVProxy==1.8.75 \
         empy==3.3.4 \
         pexpect==4.9.0

RUN set -eu; \
    case "${ARDUPILOT_REVISION}" in \
      *[!0-9a-fA-F]*|'') echo "ARDUPILOT_REVISION must be a full commit SHA" >&2; exit 2 ;; \
    esac; \
    if [ "${#ARDUPILOT_REVISION}" -ne 40 ]; then \
      echo "ARDUPILOT_REVISION must be a full 40-character commit SHA" >&2; exit 2; \
    fi; \
    git init /opt/ardupilot; \
    git -C /opt/ardupilot remote add origin "${ARDUPILOT_REPOSITORY}"; \
    if ! git -C /opt/ardupilot fetch --depth=1 origin "${ARDUPILOT_REVISION}"; then \
      echo "Could not fetch ArduPilot revision ${ARDUPILOT_REVISION} from public repository ${ARDUPILOT_REPOSITORY}; check the revision and network access" >&2; exit 1; \
    fi; \
    git -C /opt/ardupilot checkout --detach FETCH_HEAD; \
    actual_revision="$(git -C /opt/ardupilot rev-parse HEAD)"; \
    if [ "${actual_revision}" != "${ARDUPILOT_REVISION}" ]; then \
      echo "Fetched ArduPilot revision ${actual_revision}, expected ${ARDUPILOT_REVISION}" >&2; exit 1; \
    fi; \
    git -C /opt/ardupilot submodule update --init --recursive

RUN cd /opt/ardupilot \
    && /opt/venv/bin/python ./waf configure --board sitl \
    && /opt/venv/bin/python ./waf copter

RUN git config --system --add safe.directory /opt/ardupilot \
    && printf 'repository=%s\nrevision=%s\n' "${ARDUPILOT_REPOSITORY}" "${ARDUPILOT_REVISION}" > /opt/ardupilot-build-info

ENV PYTHONPATH=/opt/gpsfuzzer
ENV MAVPROXY_CMD=/opt/venv/bin/mavproxy.py

WORKDIR /workspace
VOLUME ["/results"]
ENTRYPOINT ["python", "-m", "gpsfuzzer"]
CMD ["--ardupilot", "/opt/ardupilot", "--results", "/results"]
