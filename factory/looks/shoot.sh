#!/bin/bash
# shoot.sh <page.html?query> <out.png>: one still of a look, headless.
D="$(cd "$(dirname "$0")" && pwd)"; C="${CHROME:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}"
U="$(mktemp -d)"; nice -n 10 "$C" --headless=new --disable-gpu --hide-scrollbars --mute-audio --allow-file-access-from-files --user-data-dir="$U" --force-device-scale-factor=1 --window-size=1080,1920 --virtual-time-budget=20000 --screenshot="$2" "file://$D/$1" 2>&1 | grep -iE "error|written" | grep -v -iE "gcm|dbus|task_policy|ssl"
