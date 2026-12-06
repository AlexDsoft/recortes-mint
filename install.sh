#!/usr/bin/env bash
set -e
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

mkdir -p ~/.local/bin ~/.local/share/applications ~/.local/share/icons/hicolor/scalable/apps
cp "$REPO_DIR/data/recortes-mint.svg" ~/.local/share/icons/hicolor/scalable/apps/recortes-mint.svg

cat << EOB > ~/.local/bin/recortes-mint
#!/usr/bin/env bash
export PYTHONPATH="$REPO_DIR"
exec python3 -m recortes_mint.main "\$@"
EOB
chmod +x ~/.local/bin/recortes-mint

cat << EOD > ~/.local/share/applications/recortes-mint.desktop
[Desktop Entry]
Name=Recortes Mint
Comment=Captura de pantalla limpia y gratuita (GPLv3) para Linux Mint
Exec=$HOME/.local/bin/recortes-mint --capture
Icon=recortes-mint
Terminal=false
Type=Application
Categories=Utility;GTK;
Keywords=captura;recorte;screenshot;pantalla;
EOD

gtk-update-icon-cache -f -t ~/.local/share/icons/hicolor 2>/dev/null || true
update-desktop-database ~/.local/share/applications 2>/dev/null || true
echo "Recortes Mint instalado correctamente."
