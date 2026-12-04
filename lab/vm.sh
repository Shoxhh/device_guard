#!/usr/bin/env bash
# DeviceGuard sinov muhiti: Kali ichida Windows 10 LTSC (KVM/QEMU, dockurr/windows)
#   ./vm.sh iso | oem | start | stop | status | logs | usb-list | usb-attach VID:PID | usb-detach VID:PID
# Ekran: http://localhost:8006   RDP: localhost:3389 (admin / deviceguard)
# Loyiha papkasi Windows ichida: \\host.lan\Data
set -euo pipefail

NAME=deviceguard-win
REPO="$(cd "$(dirname "$0")/.." && pwd)"
STORAGE="${STORAGE:-$HOME/deviceguard-vm/storage}"
ISO="${ISO:-$HOME/deviceguard-vm/win10-ltsc-eval.iso}"
OEM="${OEM:-$HOME/deviceguard-vm/oem}"
ISO_URL="https://software-download.microsoft.com/download/pr/19044.1288.211006-0501.21h2_release_svc_refresh_CLIENT_LTSC_EVAL_x64FRE_en-us.iso"

qmon() {  # QEMU monitor buyrug'i (konteyner ichidagi telnet porti 7100)
  docker exec -i "$NAME" bash -c "exec 3<>/dev/tcp/127.0.0.1/7100; echo '$1' >&3; sleep 1; timeout 1 cat <&3" \
    | tr -d '\r' | grep -av -e 'QEMU .* monitor' -e '(qemu)' || true
}

case "${1:-}" in
  iso)  # sekin/uziladigan internet uchun: rasmiy ISO'ni davom ettirib yuklash
    until curl -fL -C - --retry 20 --retry-delay 5 --speed-limit 1024 --speed-time 60 \
        -o "$ISO.part" "$ISO_URL"; do echo "uzildi, qayta urinish..."; sleep 5; done
    mv "$ISO.part" "$ISO"; ls -lh "$ISO" ;;
  oem)  # Windows o'rnatilgach avtomatik: Python -> build -> install -> tekshiruvlar (lab/vm-setup.ps1)
    rm -rf "$OEM" && mkdir -p "$OEM/device-guard"
    rsync -a --exclude .git --exclude '.venv*' --exclude __pycache__ --exclude '*.egg-info' \
      --exclude .pytest_cache --exclude build --exclude dist --exclude lab/vm-results \
      --exclude config/config.yaml "$REPO/" "$OEM/device-guard/"
    [ -f "$REPO/config/config.yaml" ] && cp "$REPO/config/config.yaml" "$OEM/config.yaml"
    printf '@echo off\r\npowershell -NoProfile -ExecutionPolicy Bypass -File C:\\OEM\\device-guard\\lab\\vm-setup.ps1\r\n' > "$OEM/install.bat"
    echo "OEM tayyor: $OEM (VM birinchi marta yaratilganda ishlatiladi)" ;;
  start)
    mkdir -p "$STORAGE"
    iso_opt=()
    [ -f "$ISO" ] && iso_opt=(-v "$ISO":/boot.iso)   # oldindan yuklangan ISO
    [ -d "$OEM" ] && iso_opt+=(-v "$OEM":/oem)
    if docker ps -a --format '{{.Names}}' | grep -qx "$NAME"; then
      docker start "$NAME"
    else
      docker run -d --name "$NAME" \
        -e VERSION=10l -e RAM_SIZE=3G -e CPU_CORES=4 -e DISK_SIZE=48G \
        -e USERNAME=admin -e PASSWORD=deviceguard -e LANGUAGE=English -e MONITOR=7100 \
        --device /dev/kvm --device /dev/net/tun \
        -v /dev/bus/usb:/dev/bus/usb --device-cgroup-rule='c 189:* rmw' \
        --cap-add NET_ADMIN \
        -p 127.0.0.1:8006:8006 -p 127.0.0.1:3389:3389/tcp -p 127.0.0.1:3389:3389/udp \
        -v "$STORAGE":/storage -v "$REPO":/shared "${iso_opt[@]}" \
        --restart unless-stopped --stop-timeout 120 \
        dockurr/windows
    fi
    echo "Ekran: http://localhost:8006" ;;
  stop)   docker stop -t 120 "$NAME" ;;
  status) docker ps -a --filter "name=^$NAME$" --format '{{.Names}}: {{.Status}}' ;;
  logs)   docker logs -f --tail 50 "$NAME" ;;
  type)  # VM'ga klaviatura orqali yozish: ./vm.sh type "matn" @ret  (@<qemu-tugma> maxsus tugma)
    shift
    python3 "$(dirname "$0")/sendkeys.py" "$@" | docker exec -i "$NAME" bash -c \
      'exec 3<>/dev/tcp/127.0.0.1/7100; while read -r l; do echo "$l" >&3; sleep 0.03; done; sleep 1' ;;
  usb-list) lsusb; echo "--- VM'ga ulanganlar:"; qmon "info usb" ;;
  usb-attach)  # "qurilma ulandi" hodisasini taqlid qilish
    # konteynerga udev hotplug yetmaydi: QEMU yangi qurilmani VID:PID bo'yicha topa olmaydi,
    # shuning uchun /dev/bus/usb/BBB/DDD yo'li bilan ulanadi; Kali'da mount bo'lsa avval ajratiladi
    vid="${2%%:*}"; pid="${2##*:}"
    dev=$(lsusb -d "$vid:$pid" | head -1 | awk '{printf "/dev/bus/usb/%s/%s", $2, substr($4,1,3)}')
    [ -n "$dev" ] || { echo "$vid:$pid Kali'da topilmadi (lsusb)"; exit 1; }
    sync
    for s in /sys/block/sd*; do
      readlink -f "$s" | grep -q "/$(basename "$(readlink -f /sys/dev/char/$(( 0x$(stat -c %t "$dev") )):$(( 0x$(stat -c %T "$dev") )))")/" || continue
      for part in $(lsblk -rno PATH,MOUNTPOINT "/dev/${s##*/}" | awk '$2!="" {print $1}'); do udisksctl unmount -b "$part"; done
    done
    qmon "device_del u$vid$pid" >/dev/null; sleep 1
    qmon "device_add usb-host,hostdevice=$dev,id=u$vid$pid"
    sleep 3; qmon "info usb" | grep "u$vid$pid" ;;
  usb-detach) vid="${2%%:*}"; pid="${2##*:}"; qmon "device_del u$vid$pid" ;;
  *) sed -n '2,6p' "$0"; exit 1 ;;
esac
