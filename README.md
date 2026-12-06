<p align="center">
  <img src="data/recortes-mint.svg" width="96" height="96" alt="Logo Recortes Mint">
</p>

<h1 align="center">Recortes Mint</h1>

<p align="center">
  Herramienta gratuita y libre (<strong>GNU GPLv3</strong>) de captura de pantalla para <strong>Linux Mint (Cinnamon)</strong>, diseñada para recortar sin distracciones visuales y con una barra de controles en posición fija.
</p>

---

## Características principales

- **Cero ruido visual al iniciar:** al activar la captura, toda la pantalla se atenúa suavemente y el cursor cambia a una cruz (`+`) sin textos de ayuda ni botones flotantes.
- **Selección limpia:** el área arrastrada recupera el 100 % de su brillo original para ajustar los bordes con precisión.
- **Barra de controles en posición fija:** al soltar el clic aparece siempre centrada en la parte inferior de la pantalla con acceso rápido a:
  - **Copiar (`Ctrl + C` / `Enter`):** envía el recorte directamente al portapapeles.
  - **Fijar en pantalla:** deja el recorte flotando encima de otras ventanas como nota visual (arrastrable con clic izquierdo y cerrable con clic derecho o doble clic).
  - **Guardar (`Ctrl + S`):** exporta la captura en formato PNG o JPEG.
  - **Anotaciones rápidas:** flechas, recuadros y deshacer (`Ctrl + Z`).
  - **Cancelar (`Esc` o clic derecho):** sale sin guardar.

## Instalación en Linux Mint

1. Asegúrate de tener las dependencias nativas del sistema (habitualmente ya vienen preinstaladas en Linux Mint):

       sudo apt update
       sudo apt install -y git python3-gi python3-gi-cairo gir1.2-gtk-3.0 gir1.2-xapp-1.0

2. Clona el repositorio y ejecuta el instalador:

       git clone https://github.com/AlexDsoft/recortes-mint.git
       cd recortes-mint
       ./install.sh

3. Búscalo como **Recortes Mint** en el menú de aplicaciones para anclarlo al panel o ejecútalo en segundo plano en la bandeja del sistema con:

       ~/.local/bin/recortes-mint &

## Licencia y gratuidad

Este programa es **software libre y gratuito** distribuido bajo los términos de la licencia [GNU General Public License v3.0](LICENSE) (`GPL-3.0-or-later`). Eres libre de usarlo, copiarlo, estudiar su código fuente y redistribuir versiones modificadas bajo la misma licencia.
