FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

RUN groupadd --gid 10001 aiops \
    && useradd --uid 10001 --gid 10001 \
       --create-home aiops

COPY --chown=aiops:aiops . .

RUN mkdir -p /app/models \
    && chown -R aiops:aiops /app

USER aiops

CMD ["python", "main.py"]
