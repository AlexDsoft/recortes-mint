#!/usr/bin/env bash
set -e

APP_NAME="recortes-mint"
VERSION="1.1.0"
ARCH="all"
PKG_DIR="build_deb/${APP_NAME}_${VERSION}_${ARCH}"

rm -rf build_deb dist
mkdir -p "${PKG_DIR}/DEBIAN"
mkdir -p "${PKG_DIR}/usr/bin"
mkdir -p "${PKG_DIR}/usr/share/${APP_NAME}"
mkdir -p "${PKG_DIR}/usr/share/applications"
mkdir -p "${PKG_DIR}/usr/share/icons/hicolor/scalable/apps"
mkdir -p "${PKG_DIR}/usr/share/doc/${APP_NAME}"
mkdir -p dist

# Copiar código fuente y recursos
cp -r recortes_mint "${PKG_DIR}/usr/share/${APP_NAME}/"
rm -rf "${PKG_DIR}/usr/share/${APP_NAME}/recortes_mint/__pycache__"
cp -r data "${PKG_DIR}/usr/share/${APP_NAME}/"
cp data/recortes-mint.svg "${PKG_DIR}/usr/share/icons/hicolor/scalable/apps/recortes-mint.svg"

# Ejecutable del sistema
cat << 'EOB' > "${PKG_DIR}/usr/bin/recortes-mint"
#!/usr/bin/env bash
export PYTHONPATH="/usr/share/recortes-mint"
exec python3 -m recortes_mint.main "$@"
EOB

# Lanzador del menú de aplicaciones
cat << 'EOD' > "${PKG_DIR}/usr/share/applications/recortes-mint.desktop"
[Desktop Entry]
Name=Recortes Mint
Comment=Captura de pantalla limpia y gratuita (GPLv3) para Linux Mint
Exec=/usr/bin/recortes-mint --capture
Icon=recortes-mint
Terminal=false
Type=Application
Categories=Utility;GTK;
Keywords=captura;recorte;screenshot;pantalla;
EOD

# Archivo copyright estándar de Debian/Mint
cat << 'EOC' > "${PKG_DIR}/usr/share/doc/recortes-mint/copyright"
Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/
Upstream-Name: recortes-mint
Source: https://github.com/AlexDsoft/recortes-mint

Files: *
Copyright: 2026 Comunidad Software Libre
License: GPL-3.0+
 Este programa es software libre: puede redistribuirlo y/o modificarlo
 bajo los términos de la Licencia Pública General de GNU publicada por
 la Free Software Foundation, ya sea la versión 3 de la Licencia, o
 (a su elección) cualquier versión posterior.
 .
 En sistemas Debian/Linux Mint, el texto completo de la licencia GNU GPL
 versión 3 se encuentra en /usr/share/common-licenses/GPL-3.
EOC

# Metadatos y dependencias del paquete .deb
cat << EOC > "${PKG_DIR}/DEBIAN/control"
Package: ${APP_NAME}
Version: ${VERSION}
Section: utils
Priority: optional
Architecture: ${ARCH}
Maintainer: AlexDsoft <alexdsoft@users.noreply.github.com>
Depends: python3, python3-gi, python3-gi-cairo, gir1.2-gtk-3.0, gir1.2-xapp-1.0
Homepage: https://github.com/AlexDsoft/recortes-mint
Description: Captura de pantalla limpia y gratuita para Linux Mint
 Herramienta ligera de recorte de pantalla para Cinnamon sin elementos
 visuales que estorben al seleccionar y con barra de controles fija.
EOC

# Actualizar caché de iconos y menú al instalar
cat << 'EOP' > "${PKG_DIR}/DEBIAN/postinst"
#!/usr/bin/env bash
set -e
gtk-update-icon-cache -f -t /usr/share/icons/hicolor 2>/dev/null || true
update-desktop-database /usr/share/applications 2>/dev/null || true
EOP

# Permisos estándar exigidos por Debian/Mint
find "${PKG_DIR}" -type d -exec chmod 0755 {} +
find "${PKG_DIR}" -type f -exec chmod 0644 {} +
chmod 0755 "${PKG_DIR}/usr/bin/recortes-mint"
chmod 0755 "${PKG_DIR}/DEBIAN/postinst"

# Construir el archivo .deb final
dpkg-deb --build --root-owner-group "${PKG_DIR}" "dist/${APP_NAME}_${VERSION}_${ARCH}.deb"
rm -rf build_deb

echo "Paquete generado en: dist/${APP_NAME}_${VERSION}_${ARCH}.deb"
