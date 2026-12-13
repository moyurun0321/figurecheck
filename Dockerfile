FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src \
    MPLBACKEND=Agg \
    MPLCONFIGDIR=/tmp/matplotlib \
    PORT=10000

WORKDIR /app

COPY requirements-web.txt ./
RUN python -m pip install --no-cache-dir --upgrade pip \
    && python -m pip install --no-cache-dir -r requirements-web.txt

COPY src ./src
COPY deploy ./deploy
ENV FIGURECHECK_BUILD_CHECKS=/app/validation.json
RUN MPLCONFIGDIR=/tmp/validation-cache python -m figurecheck.core.validation

RUN useradd --create-home --uid 10001 figurecheck \
    && mkdir -p /tmp/matplotlib \
    && chown -R figurecheck:figurecheck /app /tmp/matplotlib

USER figurecheck
EXPOSE 10000

HEALTHCHECK --interval=30s --timeout=5s --start-period=45s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:10000/healthz', timeout=4).read()"

CMD ["gunicorn", "--config", "deploy/gunicorn.conf.py", "figurecheck.web.wsgi:application"]
