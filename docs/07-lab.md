# 07. Sinov muhiti: Kali Linux ichida Windows

DeviceGuard Windows WMI'ga bog'liq, shuning uchun Kali'da Windows 10 LTSC virtual mashinasi
ishlatiladi: [dockurr/windows](https://github.com/dockur/windows) (Docker ichida QEMU/KVM, o'rnatish
avtomatik). Sudo kerak emas, faqat `docker` guruhi va `/dev/kvm`.

## 1. VM'ni boshqarish

```bash
lab/vm.sh iso        # sekin/uziladigan internet: rasmiy ISO'ni davom ettirib yuklash (ixtiyoriy)
lab/vm.sh oem        # avtomatik sinov: Windows o'rnatilgach build + install + tekshiruvlar
lab/vm.sh start      # birinchi marta: Windows o'rnatiladi (~20-40 daqiqa)
lab/vm.sh logs       # jarayonni kuzatish
lab/vm.sh status
lab/vm.sh stop
```

- Ekran: <http://localhost:8006> (brauzer) yoki RDP `localhost:3389`
- Login: `admin` / `deviceguard`
- Disk obrazi: `~/deviceguard-vm/storage` (repodan tashqarida)
- Loyiha papkasi Windows ichida `\\host.lan\Data` bo'lib ko'rinadi

## 2. Avtomatik sinov (lab/vm-setup.ps1)

`lab/vm.sh oem` dan keyin yaratilgan VM'da Windows o'rnatilishi bilan quyidagilar bajariladi:
Python -> `packaging\build.ps1` (pytest + PyInstaller) -> zip'dan `install.ps1` -> tekshiruvlar
(exe, vazifa, monitor, WMI scan, ACL, bitta nusxa, TC-07 qayta tiklanish).
Natijalar Kali'da `lab/vm-results/` ga tushadi: `checks.txt`, `vm-setup.log`, `deviceguard.log`
va tayyor `DeviceGuard-*-win64.zip`.

## 3. DeviceGuard'ni VM'ga qo'lda o'rnatish (manba koddan)

Windows ichida **Administrator PowerShell**:

```powershell
powershell -ExecutionPolicy Bypass -File \\host.lan\Data\lab\setup-windows.ps1
cd C:\deviceguard
deviceguard status
deviceguard scan
deviceguard run
```

Kali'da kodni o'zgartirgach, skriptni qayta ishga tushiring: kod `C:\deviceguard` ga yangilanadi.

## 4. Qurilma ulanishini sinash (USB passthrough)

Kali'ga ulangan haqiqiy USB qurilmani VM'ga "ulash" — Windows buni yangi qurilma deb ko'radi:

```bash
lab/vm.sh usb-list                 # lsusb + VM'ga ulanganlar
lab/vm.sh usb-attach 0951:1666     # flesh -> VM  (TC-02)
lab/vm.sh usb-detach 0951:1666
```

Ulangan qurilma Kali'dan uziladi va VM ichida ishlaydi. Klaviatura/sichqonchani ulashda
ehtiyot bo'ling: Kali'da boshqaruv yo'qoladi (detach bilan qaytariladi).

## 5. Veb-panelni sinash

```bash
packaging/server.sh init && packaging/server.sh start        # Kali'da panel serveri (Docker)
packaging/server.sh key > lab/vm-results/agent_key.txt      # VM o'qiydi, git'ga tushmaydi
```

VM ichida Administrator PowerShell:
`powershell -ExecutionPolicy Bypass -File \\host.lan\Data\lab\web-test.ps1`.
Skript kodni yig'adi (Windows'da pytest + PyInstaller), o'rnatadi, `web:` ni `http://172.17.0.1:8800` ga
sozlaydi va ulanishni tekshiradi. Natija `lab/vm-results/web-test.log` ga yoziladi.

Fleshkasiz "begona fleshka" sinovi uchun QEMU'ning soxta USB diskidan foydalaning
(Kali'dagi qurilmalarga tegmaydi):

```bash
docker exec deviceguard-win dd if=/dev/zero of=/tmp/usbflash.img bs=1M count=64
# QEMU monitor (lab/vm.sh dagi qmon kabi, port 7100):
drive_add 0 if=none,id=dgflash,file=/tmp/usbflash.img,format=raw
device_add usb-storage,drive=dgflash,id=dgusb,serial=DGTEST2026,removable=on
device_del dgusb
```

## 6. Test-keyslar bilan bog'liqlik

| Test | Qanday |
|---|---|
| TC-01 | `whitelist learn`, keyin flesh detach/attach -> INFO |
| TC-02 | noma'lum flesh attach -> HIGH |
| TC-03 | USB klaviatura attach -> CRITICAL |
| TC-04 | `deviceguard events` va `%ProgramData%\DeviceGuard\logs\events.jsonl` |
| TC-09 | `run` logidagi vaqt bilan attach vaqtini solishtirish |
