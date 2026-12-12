# Board Portal API image: one image for the api, worker and beat containers
# (the command differs). Images are pinned to a version AND a digest
# (document 05, "Container images"); dependencies come only from uv.lock
# ("Lock files", "One package manager"). No secrets are baked in: every
# setting comes from the environment at run time (document 04, "Secrets").
#
# To move to a newer patch release, resolve the new digest with
#   docker buildx imagetools inspect python:3.15.X-slim-trixie
# and update both the tag and the digest.

FROM ghcr.io/astral-sh/uv:0.13.5@sha256:32a7bb39b496babbd997b0a39a4d66c126bdaf5661b302bf6f06abda8deca6ff AS uv

FROM python:3.15.3-slim-trixie@sha256:b70a7fb3e60ceaf202ec9643be7d05cfddd334840ec58c54cda64242d743e41d

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    # uv: install into /opt/venv with the image's own Python, copy (no
    # hardlinks across layers), compile bytecode once at build time.
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_PYTHON_DOWNLOADS=never \
    UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=1 \
    # The venv comes first on PATH, so `python manage.py ...`, `gunicorn` and
    # `celery` work as plain commands.
    PATH=/opt/venv/bin:$PATH \
    DJANGO_SETTINGS_MODULE=config.settings.prod

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends libpq5 \
    && rm -rf /var/lib/apt/lists/*

# Dependencies first, so code changes do not reinstall them. --locked fails
# the build if uv.lock does not match pyproject.toml. uv is mounted for this
# step only, so the runtime image carries no package manager.
COPY pyproject.toml uv.lock ./
RUN --mount=from=uv,source=/uv,target=/usr/local/bin/uv \
    --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-install-project

COPY . .

# Run as non-root (ISO 27001 A.8.9 configuration management). The code stays
# owned by root so the running process cannot change it; only staticfiles
# (written by collectstatic at start-up) belongs to the portal user.
RUN useradd --create-home --uid 10001 portal \
    && mkdir -p /app/staticfiles \
    && chown portal /app/staticfiles
USER 10001

EXPOSE 8000
CMD ["gunicorn", "config.wsgi:application", "-b", "0.0.0.0:8000", "-w", "4"]
