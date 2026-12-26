FROM python:3.13-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000

RUN apt-get update && apt-get install -y --no-install-recommends curl unzip ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY . /app

# Download official Tomato Ads dataset, build compact SQLite marts, verify tests, then purge raw CSVs
RUN curl -fsSL -o /tmp/tomato_ads_v1.zip https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797832535136-tomato_ads_v1.zip \
    && unzip -oq /tmp/tomato_ads_v1.zip -d /app/data/raw/ \
    && rm -f /tmp/tomato_ads_v1.zip \
    && python3 /app/models/build_warehouse.py --compact \
    && python3 /app/tests/run_data_tests.py \
    && python3 /app/analysis/run_15_questions.py \
    && python3 /app/analysis/run_m3_incrementality.py \
    && python3 /app/analysis/run_m4_week21_root_cause.py \
    && python3 /app/analysis/run_bonus_modules.py \
    && python3 /app/report/generate_pdf.py \
    && rm -f /app/data/raw/*.csv

EXPOSE 8000
CMD ["python3", "app/server.py"]
