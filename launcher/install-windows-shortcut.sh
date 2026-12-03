#!/usr/bin/env bash
# Put a "Photo Organizer" icon on the Windows desktop. Double-clicking it starts
# the organizer inside WSL (hidden, no console window) and opens the browser.
set -euo pipefail
HERE="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
DISTRO="${WSL_DISTRO_NAME:-Ubuntu}"

ps() { (cd /mnt/c && powershell.exe -NoProfile -Command "$1" | tr -d '\r'); }

WIN_DIR="$(ps '[Environment]::GetFolderPath("LocalApplicationData")')\\PhotoOrganizer"
DESKTOP="$(ps '[Environment]::GetFolderPath("Desktop")')"
LIN_DIR="$(wslpath -u "$WIN_DIR")"
mkdir -p "$LIN_DIR"

python3 "$HERE/make_icon.py" "$LIN_DIR/PhotoOrganizer.ico"

# The .vbs runs wsl.exe with a hidden window and returns straight away.
cat > "$LIN_DIR/PhotoOrganizer.vbs" <<VBS
Set sh = CreateObject("WScript.Shell")
sh.Run "wsl.exe -d $DISTRO -- bash -lc ""exec '$HERE/start.sh'""", 0, False
VBS
sed -i 's/$/\r/' "$LIN_DIR/PhotoOrganizer.vbs"

ps "\$s = (New-Object -ComObject WScript.Shell).CreateShortcut('$DESKTOP\\Photo Organizer.lnk');
    \$s.TargetPath = \"\$env:WINDIR\\System32\\wscript.exe\";
    \$s.Arguments = '\"$WIN_DIR\\PhotoOrganizer.vbs\"';
    \$s.IconLocation = '$WIN_DIR\\PhotoOrganizer.ico,0';
    \$s.WorkingDirectory = '$WIN_DIR';
    \$s.Description = 'Open Photo Organizer';
    \$s.Save()"
echo "Created: $DESKTOP\\Photo Organizer.lnk"
