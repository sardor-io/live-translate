#!/bin/bash
# Virtual KWin'da uchdan-uchga sinov: ekraningizga va Google'ga tegmaydi.
# Natija (rasm, log) har safar yangi vaqtincha papkada.
D=$(cd "$(dirname "$0")" && pwd)
E2E_TMP=$(mktemp -d) || exit 1; export E2E_TMP
mkdir -p "$E2E_TMP"/{run,config,cache,data}; chmod 700 "$E2E_TMP/run"
export XDG_RUNTIME_DIR=$E2E_TMP/run XDG_CONFIG_HOME=$E2E_TMP/config XDG_CACHE_HOME=$E2E_TMP/cache XDG_DATA_HOME=$E2E_TMP/data XDG_STATE_HOME=$E2E_TMP/state
export TARJIMON_DEBUG=1 PATH=$D/bin:$PATH PYTHONPATH=$D/stub KWIN_SCREENSHOT_NO_PERMISSION_CHECKS=1 QT_QPA_PLATFORM=wayland
unset DISPLAY WAYLAND_DISPLAY ANTHROPIC_API_KEY
A=$E2E_TMP/data/applications; mkdir -p "$A"; sed "s|^Exec=.*/ekran-tarjima\"|Exec=\"$(realpath "$D/../..")/ekran-tarjima\"|" "$HOME/.local/share/applications/ekran-tarjima.desktop" > "$A/ekran-tarjima.desktop"
export FAKE_INPUT=$E2E_TMP/input FAKE_LOG=$E2E_TMP/log KWIN_WAYLAND_NO_PERMISSION_CHECKS=1 export DRIVER=${1:-driver.py}
timeout -k 3 110 dbus-run-session --config-file="$D/dbus.conf" bash -c '
 kwin_wayland --virtual --width 1920 --height 1080 --no-lockscreen --socket wl-test >"$E2E_TMP/kwin.log" 2>&1 & K=$!; export KWIN_PID=$K
 for i in $(seq 50); do [ -S "$XDG_RUNTIME_DIR/wl-test" ] && break; sleep .1; done; sleep 1
 WAYLAND_DISPLAY=wl-test "'"$D"'/../../.venv/bin/python" "'"$D"'/$DRIVER"; R=$?; kill $K; exit $R' >"$E2E_TMP/out.log" 2>&1 </dev/null
R=$?; grep -E "^(OK|XATO|NATIJA|     |Traceback|\w*Error)" "$E2E_TMP/out.log"; echo "papka: $E2E_TMP"
# faqat shu sinov ochgan (E2E_TMP belgisi bor) jarayonlar
for p in $(pgrep -u "$USER"); do
  [ "$p" = $$ ] && continue
  { tr '\0' '\n' <"/proc/$p/environ" | grep -qx "E2E_TMP=$E2E_TMP" && kill "$p"; } 2>/dev/null
done
exit $R
