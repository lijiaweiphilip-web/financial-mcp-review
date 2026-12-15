FROM python:3.13-slim-bookworm

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    FINANCIAL_MCP_BIND=0.0.0.0 \
    PORT=7860 \
    XDG_CACHE_HOME=/home/app/.cache

RUN useradd --create-home --uid 1000 app
WORKDIR /home/app/workspace
COPY requirements.txt ./
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY --chown=app:app app.py live.py index.html ./

USER app
EXPOSE 7860
CMD ["python", "app.py"]
