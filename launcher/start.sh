#!/usr/bin/env bash
# Start the organizer (unless it is already running) and open it in the
# Windows browser. Run by the Windows desktop shortcut; see install-windows-shortcut.sh.
cd "$(dirname "$(readlink -f "$0")")/.." || exit 1
URL=http://localhost:8765

up() { curl -s -o /dev/null --max-time 1 "$URL/"; }
open_browser() { (cd /mnt/c && cmd.exe /c start "" "$URL" >/dev/null 2>&1); }

if up; then open_browser; exit 0; fi

# Open the browser as soon as the server answers (give up after a minute).
( for _ in $(seq 120); do if up; then open_browser; exit 0; fi; sleep 0.5; done ) &

mkdir -p data
exec python3 app.py >> data/server.log 2>&1
