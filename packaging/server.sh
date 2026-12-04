#!/usr/bin/env bash
# DeviceGuard veb-panel serveri Docker'da (doimiy: Docker/kompyuter qayta yonganda o'zi ishga tushadi)
#   packaging/server.sh init      # ~/deviceguard-server/config.yaml: agent kaliti + admin paroli yaratadi
#   packaging/server.sh start     # image yig'ish + konteynerni ishga tushirish (yangilash ham shu)
#   packaging/server.sh stop | status | logs | key | passwd
set -euo pipefail

NAME=deviceguard-server
REPO="$(cd "$(dirname "$0")/.." && pwd)"
DATA="${DATA:-$HOME/deviceguard-server}"
PORT="${PORT:-8800}"
BIND="${BIND:-0.0.0.0}"     # faqat shu kompyuterdan: BIND=127.0.0.1
CFG="$DATA/config.yaml"

gen_hash() {  # parol xeshi (image ichidagi deviceguard bilan, Python o'rnatish shart emas)
  docker run --rm -i --entrypoint python "$NAME" -c \
    "import sys; from deviceguard.server import hash_password; print(hash_password(sys.stdin.readline().rstrip('\n')))"
}

build() { docker build -q -f "$REPO/packaging/server.Dockerfile" -t "$NAME" "$REPO" >/dev/null; }

case "${1:-}" in
  init)
    [ -f "$CFG" ] && { echo "Allaqachon bor: $CFG (parolni almashtirish: $0 passwd)"; exit 1; }
    build
    mkdir -p "$DATA"; chmod 700 "$DATA"
    key=$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')
    pass="${ADMIN_PASSWORD:-$(python3 -c 'import secrets; print(secrets.token_urlsafe(12))')}"
    hash=$(printf '%s\n' "$pass" | gen_hash)
    umask 077
    cat > "$CFG" <<YAML
# DeviceGuard veb-panel serveri (packaging/server.sh init yaratgan)
general:
  log_path: /data/logs
  database: /data/agent.db
server:
  host: "0.0.0.0"
  port: 8800
  database: /data/server.db
  agent_key: "$key"
  admin_user: admin
  admin_password: "$hash"
  tls_cert: ""          # https: sertifikatni $DATA ga qo'yib, "/data/cert.pem" deb yozing
  tls_key: ""
  offline_after: 30
YAML
    echo "Yaratildi: $CFG"
    echo "  Admin login : admin"
    echo "  Admin parol : $pass   (saqlab qo'ying, faylda faqat xeshi bor)"
    echo "  Agent kaliti: $key"
    echo "Keyin: $0 start" ;;
  start)
    [ -f "$CFG" ] || { echo "Avval: $0 init"; exit 1; }
    build
    docker rm -f "$NAME" >/dev/null 2>&1 || true
    docker run -d --name "$NAME" --restart unless-stopped \
      -p "$BIND:$PORT:8800" -v "$DATA":/data --user "$(id -u):$(id -g)" \
      --read-only --tmpfs /tmp --cap-drop ALL --security-opt no-new-privileges \
      "$NAME" >/dev/null
    sleep 2; docker ps --filter "name=^$NAME$" --format '{{.Names}}: {{.Status}}'
    echo "Panel: http://$(hostname -I | awk '{print $1}'):$PORT  (shu kompyuterda: http://localhost:$PORT)" ;;
  stop)   docker stop "$NAME" ;;
  status) docker ps -a --filter "name=^$NAME$" --format '{{.Names}}: {{.Status}}  {{.Ports}}' ;;
  logs)   docker logs -f --tail 100 "$NAME" ;;
  key)    grep -m1 'agent_key' "$CFG" | sed 's/.*agent_key: *//; s/"//g' ;;
  passwd)
    read -rsp "Yangi admin paroli: " p; echo
    hash=$(printf '%s\n' "$p" | gen_hash)
    python3 - "$CFG" "$hash" <<'PY'
import re, sys
p, h = sys.argv[1], sys.argv[2]
s = open(p).read()
s = re.sub(r'(?m)^(\s*admin_password:\s*).*$', lambda m: f'{m.group(1)}"{h}"', s)
open(p, "w").write(s)
PY
    # panelda almashtirilgan login/parol bo'lsa, o'chiramiz: config.yaml dagisi ishlasin
    docker exec "$NAME" deviceguard -c /data/config.yaml server --reset-admin >/dev/null 2>&1 || true
    docker restart "$NAME" >/dev/null && echo "Parol almashtirildi (login: config.yaml dagi admin_user)" ;;
  *) sed -n '2,5p' "$0"; exit 1 ;;
esac
