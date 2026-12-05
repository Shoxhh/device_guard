#!/bin/sh
# DeviceGuard Linux agentini o'chirish.  sudo ./uninstall.sh [--purge]
#   --purge: /etc/deviceguard va /var/lib/deviceguard (config, kalit, baza, loglar) ham o'chiriladi
set -eu
[ "$(id -u)" -eq 0 ] || { echo "root sifatida: sudo $0" >&2; exit 1; }
systemctl disable --now deviceguard >/dev/null 2>&1 || true
rm -f /etc/systemd/system/deviceguard.service /usr/local/bin/deviceguard
systemctl daemon-reload
# bloklangan qurilmalarni qayta yoqish
for f in /sys/bus/usb/devices/*/authorized; do
    [ "$(cat "$f" 2>/dev/null)" = "0" ] && echo 1 > "$f" 2>/dev/null || true
done
rm -rf /opt/deviceguard
if [ "${1:-}" = "--purge" ]; then
    rm -rf /etc/deviceguard /var/lib/deviceguard
    echo "DeviceGuard to'liq o'chirildi"
else
    echo "DeviceGuard o'chirildi. Config va kalit saqlandi: /etc/deviceguard, /var/lib/deviceguard (--purge bilan o'chiriladi)"
fi
