FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

# boot.sh: apply migrations, seed the default user, import the CSV (all idempotent),
# then start uvicorn.
CMD ["sh", "bin/boot.sh"]
