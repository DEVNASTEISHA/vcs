# syntax=docker/dockerfile:1
FROM python:3.12-slim-bookworm

LABEL org.opencontainers.image.title="vcs-local"
LABEL org.opencontainers.image.description="Simplified Git-like VCS — containerized runtime"
LABEL org.opencontainers.image.version="0.1"

# --- Non-root user WITHOUT a home directory ----------------------------------
# Rationale: $HOME-writes should fail under --read-only, so we don't create one.
# uid 1000 matches the typical first Linux user; `dvcs` also supports
# `-u $(id -u):$(id -g)` override at runtime.
RUN useradd --no-create-home --shell /bin/sh --uid 1000 vcs

# --- VCS source, read-only under /opt/vcs ------------------------------------
# Only the Python packages are needed — tests, bin/, tmp/, docs, and scenarios
# are excluded via .dockerignore.
COPY --chown=root:root . /opt/vcs
RUN chmod -R a-w /opt/vcs

# --- Python settings ---------------------------------------------------------
#  PYTHONDONTWRITEBYTECODE : no __pycache__ writes (image is read-only anyway)
#  PYTHONUNBUFFERED        : flush stdout (useful for piped output)
#  PYTHONPATH              : so `python -m commands` finds the packages
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/opt/vcs \
    LANG=C.UTF-8 \
    LC_ALL=C.UTF-8

# --- `vcs` entry point on PATH -----------------------------------------------
# Minimal wrapper: no BASH_SOURCE gymnastics, PYTHONPATH is already in ENV.
RUN printf '#!/bin/sh\nexec python -m commands "$@"\n' > /usr/local/bin/vcs \
 && chmod 0755 /usr/local/bin/vcs

# --- /work: the ONLY persistent writable location ---------------------------
# Bind-mounted at runtime from a host directory. Everything else in the
# container is read-only (see `--read-only` in the run command).
RUN mkdir -p /work && chown vcs:vcs /work
WORKDIR /work

USER vcs

ENTRYPOINT ["/usr/local/bin/vcs"]
