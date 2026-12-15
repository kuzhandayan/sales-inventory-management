FROM python:3.13-slim AS base
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

FROM base AS test
COPY requirements-dev.txt .
RUN pip install --no-cache-dir -r requirements-dev.txt
COPY . .
CMD ["pytest", "-v", "-p", "no:cacheprovider"]

FROM base AS app
RUN useradd --system app
# The app user owns the files, so it can read them whatever their permissions were on the host.
COPY --chown=app . .
USER app
CMD ["sh", "start.sh"]
