FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY bot.py .

# SQLite lives on a volume so balances survive restarts
RUN mkdir -p /app/data
ENV DB_PATH=/app/data/cheapapi_bot.db
VOLUME ["/app/data"]

CMD ["python", "-u", "bot.py"]
