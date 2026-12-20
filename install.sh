#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
packages=(python3 python3-gi gir1.2-gtk-3.0 libnotify-bin gnome-terminal librsvg2-common xdg-user-dirs curl ca-certificates python3-fonttools python3-brotli)
missing=()
for package in "${packages[@]}"; do
    if [[ $(dpkg-query -W -f='${Status}' "$package" 2>/dev/null || true) != 'install ok installed' ]]; then
        missing+=("$package")
    fi
done
if (( ${#missing[@]} )); then
    sudo apt-get update
    sudo apt-get install -y "${missing[@]}"
fi

app="$HOME/.local/share/slop-cash-monitor"
apps="$HOME/.local/share/applications"
auto="$HOME/.config/autostart"
desktop=$(xdg-user-dir DESKTOP)
mkdir -p "$app/assets" "$app/work" "$apps" "$auto"
install -m644 monitor.py quotas.py AGENTS.md LICENSE README.md "$app/"
cd "$app"

fetch() {
    local tmp
    tmp=$(mktemp)
    if curl -fsS --max-time 25 "https://slop.cash/$1" -o "$tmp" &&
        printf '%s  %s\n' "$2" "$tmp" | sha256sum --check --status; then
        install -m644 "$tmp" "$1"
    else
        echo "Optional artwork unavailable or changed: $1" >&2
    fi
    unlink "$tmp"
}
fetch slop-mark.svg d3a8fc8f03c4bb7bfa0be45cb163a2bb8a142f8b300e9fd08b86b146c8973ac1
fetch assets/bricolage-grotesque-latin-opsz-normal-Cre6nC2_.woff2 a79fdb52d4a5c76552452f69202add96e287401fff03d3e8c0e38b4dcb5a99cd
fetch assets/jetbrains-mono-latin-500-normal-BWZEU5yA.woff2 cb182feeed4d798ff6961d3c79f7026279448fca0676438aaecb21f3fc39553a
/usr/bin/python3 - <<'PY'
from pathlib import Path
from fontTools.ttLib import TTFont
for source in Path('assets').glob('*.woff2'):
    font=TTFont(source)
    font.flavor=None
    font.save(source.with_suffix('.ttf'))
PY

# Preserve the CLI search path for launches outside the current shell.
# Keep only absolute directories, never shell aliases or environment secrets.
printf '%s\n' "$PATH" | tr ':' '\n' | sed -n '/^\//p' > cli-paths
icon=utilities-system-monitor
if [[ -f slop-mark.svg ]]; then icon="$app/slop-mark.svg"; fi
entry="$apps/SlopCash.desktop"
cat > "$entry" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Slop Cash Monitor
Icon=$icon
StartupWMClass=SlopCash
Exec=/usr/bin/python3 "$app/monitor.py"
Path=$app
Terminal=false
Categories=Utility;
DESKTOP
sed '/^Exec=/s/$/ --background/' "$entry" > "$auto/SlopCash.desktop"
if [[ -n "$desktop" && "$desktop" != "$HOME" ]]; then
    mkdir -p "$desktop"
    shortcut="$desktop/Slop Cash Monitor.desktop"
    install -m755 "$entry" "$shortcut"
    gio set "$shortcut" metadata::trusted true 2>/dev/null || true
fi
echo 'Installed Slop Cash Monitor. Open it from Applications or the desktop.'
if [[ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]]; then
    gio launch "$entry" || echo 'Open Slop Cash Monitor from Applications.'
fi
