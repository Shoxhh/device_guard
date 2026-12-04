# DeviceGuard markaziy veb-paneli (admin kompyuteri, istalgan Docker'li tizim)
#   packaging/server.sh init + start   yoki qo'lda:
#   docker build -f packaging/server.Dockerfile -t deviceguard-server .
#   docker run -d --name deviceguard-server --restart unless-stopped -p 8800:8800 \
#       -v ~/deviceguard-server:/data deviceguard-server
# /data/config.yaml (server: bo'limi) va server.db shu papkada saqlanadi.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
RUN pip install --no-cache-dir .

USER 10001
VOLUME /data
EXPOSE 8800
HEALTHCHECK --interval=30s --timeout=6s CMD ["python", "-c", "import ssl,urllib.request as r\nfor u in ('http','https'):\n  try:\n    r.urlopen(u+'://127.0.0.1:8800/healthz',timeout=2,context=ssl._create_unverified_context()); raise SystemExit(0)\n  except OSError: pass\nraise SystemExit(1)"]
ENTRYPOINT ["deviceguard", "-c", "/data/config.yaml", "server"]
