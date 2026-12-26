FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt ./
RUN python -m pip install --no-cache-dir -r requirements.txt \
    && useradd --create-home --uid 10001 appuser
COPY --chown=appuser:appuser app app
COPY --chown=appuser:appuser scripts scripts
COPY --chown=appuser:appuser waterjustice waterjustice
COPY --chown=appuser:appuser data data
RUN mkdir -p /app/data/nwdp && chown -R appuser:appuser /app/data/nwdp
USER appuser
EXPOSE 8000 8501
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health').read()" || exit 1
CMD ["uvicorn", "waterjustice.api:app", "--host", "0.0.0.0", "--port", "8000"]
