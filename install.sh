#!/bin/bash
# Ekran tarjimonini o'rnatish. sudo faqat paket yetishmasa va so'rab ishlatiladi.
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd)
PAKET=(python3-venv python3-pyqt6 python3-pyqt6.qtqml python3-pyqt6.qtquick python3-dbus python3-numpy
       python3-pil qml6-module-org-kde-layershell tesseract-ocr tesseract-ocr-eng tesseract-ocr-rus libinput-tools)
YOQ=(); for p in "${PAKET[@]}"; do dpkg -s "$p" >/dev/null 2>&1 || YOQ+=("$p"); done
if [ ${#YOQ[@]} -gt 0 ]; then
  echo "Yetishmayotgan paketlar: ${YOQ[*]}"
  read -rp "sudo apt install bilan o'rnatilsinmi? [h/Y] " j
  [ "$j" = h ] && sudo apt install "${YOQ[@]}" || { echo "To'xtatildi"; exit 1; }
fi
# --copies: KWin ruxsati faqat shu loyihaning Python nusxasiga beriladi, tizim Python'iga emas
[ -x "$D/.venv/bin/python3" ] || python3 -m venv --copies --system-site-packages "$D/.venv"
"$D/.venv/bin/pip" install -q -r "$D/requirements.txt"
PY=$(readlink -f "$D/.venv/bin/python3")
case $PY in "$D"/*) ;; *) echo ".venv --copies bilan yaratilmagan: uni o'chirib qayta ishga tushiring"; exit 1;; esac
A=${XDG_DATA_HOME:-$HOME/.local/share}/applications; mkdir -p "$A"
cat > "$A/ekran-tarjima.desktop" <<X
[Desktop Entry]
Type=Application
Name=Ekran tarjimoni
Comment=Ekrandagi matnni o'z joyida tarjima qilish (yoqish/o'chirish)
Exec="$D/ekran-tarjima"
Icon=preferences-desktop-locale
Categories=Utility;
StartupNotify=false
Actions=asl;matn;sozlama;

[Desktop Action asl]
Name=Darhol tarjima qilish
Exec="$D/ekran-tarjima" --asl

[Desktop Action matn]
Name=Matn tarjimasi
Exec="$D/ekran-tarjima" --matn

[Desktop Action sozlama]
Name=Sozlamalar
Exec="$D/ekran-tarjima" --sozlama
X
# KWin python3 ni Exec bo'yicha qidiradi va birinchi mos yozuvni oladi: python3 faqat shu faylda
# bo'lishi kerak, shuning uchun yorliq uni bevosita emas, ekran-tarjima skripti orqali chaqiradi
cat > "$A/ekran-tarjima-ruxsat.desktop" <<X
[Desktop Entry]
Type=Application
Name=Ekran tarjimoni (surat ruxsati)
Exec=$PY
NoDisplay=true
X-KDE-DBUS-Restricted-Interfaces=org.kde.KWin.ScreenShot2
X
kbuildsycoca6 >/dev/null 2>&1 || true
id -nG | grep -qw input || echo "DIQQAT: 'input' guruhida emassiz. sudo usermod -aG input $USER, keyin qayta yuklang."
echo "Tayyor. Qisqa tugma: ./ekran-tarjima --sozlama -> Tezkor tugmalar"
