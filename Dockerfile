FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
RUN groupadd --gid 10001 tutorbridge \
    && useradd --uid 10001 --gid 10001 --no-create-home tutorbridge \
    && install -d -o 10001 -g 10001 -m 0700 /app/data
COPY src/ /app/src/
COPY scripts/final/sqlite_recovery.py /app/tools/sqlite_recovery.py
USER 10001:10001
EXPOSE 8000
CMD ["python", "src/server.py"]
