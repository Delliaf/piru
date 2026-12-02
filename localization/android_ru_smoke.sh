#!/usr/bin/env bash
# Runs only after the APK artifact is saved. Hosted macOS hypervisor availability
# varies; a failure is reported separately from the APK build.
set -euo pipefail
APK="$1"
OUT="$2"
mkdir -p "$OUT"
export ANDROID_AVD_HOME="${ANDROID_AVD_HOME:-$PIRU_ANDROID/avd}"
ADB="$ANDROID_HOME/platform-tools/adb"
EMU="$ANDROID_HOME/emulator/emulator"
BUILD_TOOLS=$(ls -d "$ANDROID_HOME"/build-tools/* | sort -V | tail -1)
PKG=$("$BUILD_TOOLS/aapt" dump badging "$APK" | sed -n "s/^package: name='\([^']*\)'.*/\1/p")
test -n "$PKG"
"$EMU" -avd piru-spike -no-window -no-audio -no-snapshot -gpu swiftshader_indirect -memory 3072 >"$OUT/emulator.log" 2>&1 &
EMU_PID=$!
trap 'kill "$EMU_PID" 2>/dev/null || true' EXIT
for n in $(seq 1 90); do
  kill -0 "$EMU_PID" 2>/dev/null || { tail -100 "$OUT/emulator.log"; exit 1; }
  if [ "$("$ADB" shell getprop sys.boot_completed 2>/dev/null | tr -d "\r" || true)" = 1 ]; then break; fi
  sleep 5
done
test "$("$ADB" shell getprop sys.boot_completed | tr -d "\r")" = 1
"$ADB" shell input keyevent 82
"$ADB" install "$APK"
"$ADB" shell cmd locale set-app-locales "$PKG" --user 0 --locales ru-RU
"$ADB" shell cmd locale get-app-locales "$PKG" --user 0 | tee "$OUT/locale.txt"
grep -qi 'ru' "$OUT/locale.txt"
"$ADB" shell am force-stop "$PKG"
"$ADB" shell am start -W -a android.intent.action.MAIN -c android.intent.category.LAUNCHER -p "$PKG"
for n in $(seq 1 12); do
  sleep 5
  "$ADB" shell uiautomator dump /sdcard/piru-window.xml >/dev/null 2>&1 || continue
  "$ADB" pull /sdcard/piru-window.xml "$OUT/window.xml" >/dev/null
  if grep -Eq '[А-Яа-яЁё]' "$OUT/window.xml"; then break; fi
done
"$ADB" exec-out screencap -p >"$OUT/launch-ru.png"
"$ADB" logcat -d -t 2000 >"$OUT/logcat.txt"
test -n "$("$ADB" shell pidof "$PKG")"
python3 - "$OUT/window.xml" <<'PY'
import re, sys, xml.etree.ElementTree as ET
root = ET.parse(sys.argv[1]).getroot()
texts = [node.get(k, "") for node in root.iter("node") for k in ("text", "content-desc")]
matches = [s for s in texts if re.search(r"[А-Яа-яЁё]", s)]
if not matches:
    raise SystemExit("No Russian text found in the accessible UI")
print("Russian accessibility labels:", matches)
PY
