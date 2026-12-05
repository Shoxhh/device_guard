#!/bin/sh
# DeviceGuard Linux agenti o'rnatuvchisi (Ubuntu 22.04/24.04, Debian 12, Kali, Mint).
#
#   sudo ./install.sh --code XXXX-XXXX [--server https://panel] [--mode alert|block|log_only] [--no-learn]
#
# Nima qiladi:
#   1. /opt/deviceguard/venv ga agentni o'rnatadi (python3 -m venv + pip)
#   2. /etc/deviceguard/config.yaml (0600) va /var/lib/deviceguard (0700): faqat root o'qiy oladi
#   3. Paneldagi ulanish kodi bilan serverdan shu kompyuterning alohida kalitini oladi
#   4. Hozir ulangan qurilmalarni whitelistga qo'shadi (klaviatura va sichqoncha bloklanib qolmasin)
#   5. deviceguard.service (systemd): yonganda ishga tushadi, to'xtasa qayta tiklanadi
# Boshlang'ich rejim "alert": begona qurilma bloklanmaydi, faqat panelga xabar boradi.
# Bloklashni sinovdan keyin yoqing: --mode block yoki config.yaml da policy.mode: block
set -eu

SERVER="https://16-178-64-113.sslip.io"
CODE=""
MODE="alert"
LEARN=1
PREFIX=/opt/deviceguard
CONF_DIR=/etc/deviceguard
DATA=/var/lib/deviceguard
CONF="$CONF_DIR/config.yaml"
HERE=$(cd "$(dirname "$0")" && pwd)

say() { printf '\n==> %s\n' "$1"; }
die() { printf 'Xato: %s\n' "$1" >&2; exit 1; }

while [ $# -gt 0 ]; do
    case "$1" in
        --code) CODE="${2:-}"; shift 2 ;;
        --server) SERVER="${2:-}"; shift 2 ;;
        --mode) MODE="${2:-}"; shift 2 ;;
        --no-learn) LEARN=0; shift ;;
        -h|--help) sed -n '2,15p' "$0"; exit 0 ;;
        *) die "noma'lum parametr: $1 (--help)" ;;
    esac
done

[ "$(id -u)" -eq 0 ] || die "root sifatida ishga tushiring: sudo $0 --code XXXX-XXXX"
case "$MODE" in log_only|alert|block) ;; *) die "--mode: log_only | alert | block" ;; esac
case "$SERVER" in https://*|http://*) ;; *) die "--server https:// bilan boshlanishi kerak" ;; esac
[ -f "$HERE/pyproject.toml" ] || die "pyproject.toml topilmadi: install.sh ni arxiv ichidan ishga tushiring"
[ -d /run/systemd/system ] || die "systemd topilmadi. Hozircha faqat systemd'li distributivlar qo'llab-quvvatlanadi"
[ -d /sys/bus/usb/devices ] || die "/sys/bus/usb topilmadi"

say "Python tekshirilmoqda"
# paket menejeri orqali o'rnatish (yangi o'rnatilgan tizimda paketlar ro'yxati bo'sh bo'lishi mumkin)
APT_UPDATED=""
pkg_install() {
    if command -v apt-get >/dev/null 2>&1; then
        [ -n "$APT_UPDATED" ] || { say "Paketlar ro'yxati yangilanmoqda (apt-get update)"; apt-get update -qq >/dev/null || true; APT_UPDATED=1; }
        DEBIAN_FRONTEND=noninteractive apt-get install -y -qq "$@" >/dev/null
    elif command -v dnf >/dev/null 2>&1; then dnf install -y -q "$@" >/dev/null
    elif command -v yum >/dev/null 2>&1; then yum install -y -q "$@" >/dev/null
    elif command -v zypper >/dev/null 2>&1; then zypper --non-interactive --quiet install "$@" >/dev/null
    elif command -v pacman >/dev/null 2>&1; then pacman -S --noconfirm --needed python >/dev/null
    else return 1
    fi
}
if ! command -v python3 >/dev/null 2>&1; then
    say "python3 o'rnatilmoqda"
    pkg_install python3 || true
    command -v python3 >/dev/null 2>&1 || die "python3 topilmadi va o'rnatib bo'lmadi. Uni qo'lda o'rnating"
fi
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' \
    || die "Python 3.9 yoki yangirog'i kerak, hozirgisi: $(python3 -V 2>&1)"

say "Agent $PREFIX ga o'rnatilmoqda"
if [ -x "$PREFIX/venv/bin/deviceguard" ] && systemctl is-active --quiet deviceguard 2>/dev/null; then
    systemctl stop deviceguard
fi
if ! python3 -m venv "$PREFIX/venv" 2>/dev/null; then
    if command -v apt-get >/dev/null 2>&1; then
        say "python3-venv o'rnatilmoqda"
        pkg_install python3-venv || pkg_install "python3.$(python3 -c 'import sys;print(sys.version_info[1])')-venv"
        python3 -m venv "$PREFIX/venv"
    else
        die "python3 -m venv ishlamadi. python3-venv paketini o'rnating"
    fi
fi
"$PREFIX/venv/bin/pip" install --quiet --upgrade pip >/dev/null 2>&1 || true
"$PREFIX/venv/bin/pip" install --quiet "$HERE"
ln -sf "$PREFIX/venv/bin/deviceguard" /usr/local/bin/deviceguard
DG="$PREFIX/venv/bin/deviceguard"
export DEVICEGUARD_DATA_DIR="$DATA"

say "Papkalar: $CONF_DIR va $DATA (faqat root)"
install -d -m 0700 "$CONF_DIR" "$DATA" "$DATA/logs"
if [ ! -f "$CONF" ]; then
    umask 077
    cat > "$CONF" <<CFG
# DeviceGuard (Linux). O'zgartirgandan keyin: sudo systemctl restart deviceguard
general:
  log_path: $DATA/logs
  database: $DATA/deviceguard.db
policy:
  mode: $MODE            # log_only | alert | block
web:
  enabled: true
  url: $SERVER
CFG
else
    echo "Mavjud $CONF saqlandi"
    sed -i "s#^\(  url:\).*#\1 $SERVER#; s#^\(  mode:\) *[a-z_]*#\1 $MODE#" "$CONF"
fi
chmod 0600 "$CONF"

if [ -n "$CODE" ]; then
    say "Panelga ulanish (ulanish kodi bilan)"
    "$DG" -c "$CONF" enroll "$CODE" --url "$SERVER"
elif [ -s "$DATA/agent.key" ]; then
    echo "Kompyuter avval ulangan, kalit saqlangan"
else
    die "ulanish kodi kerak: --code XXXX-XXXX (panel: Guruhlar va ulanish)"
fi

if [ "$LEARN" -eq 1 ]; then
    say "Hozir ulangan qurilmalar whitelistga qo'shilmoqda"
    "$DG" -c "$CONF" whitelist learn || echo "Ogohlantirish: whitelist to'ldirilmadi"
fi

say "systemd xizmati"
install -m 0644 "$HERE/deviceguard.service" /etc/systemd/system/deviceguard.service
systemctl daemon-reload
systemctl enable --now deviceguard >/dev/null
sleep 2
systemctl is-active --quiet deviceguard || { journalctl -u deviceguard -n 20 --no-pager; die "xizmat ishga tushmadi"; }

say "Tekshiruv"
"$DG" -c "$CONF" web test || echo "Ogohlantirish: serverga ulanish tekshiruvi o'tmadi"
printf '\nDeviceGuard o'"'"'rnatildi. Rejim: %s. Holat: systemctl status deviceguard\n' "$MODE"
