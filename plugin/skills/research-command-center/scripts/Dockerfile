FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY skills/research-command-center/scripts/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt && groupadd --gid 10001 cs && useradd --uid 10001 --gid 10001 --no-create-home cs && mkdir /data && chown cs:cs /data
COPY skills/independent-runtime/scripts /app/skills/independent-runtime/scripts
COPY skills/research-command-center/scripts /app/skills/research-command-center/scripts
ENV CS_DATA_DIR=/data CS_MODE=disabled
USER cs
WORKDIR /app/skills/research-command-center/scripts
EXPOSE 8000
CMD ["uvicorn","server:from_env","--factory","--host","0.0.0.0","--port","8000","--workers","1","--no-access-log"]
