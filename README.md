<p align="center">
  <img src="data/recortes-mint.svg" width="96" height="96" alt="Logo Recortes Mint">
</p>

<h1 align="center">Recortes Mint</h1>

<p align="center">
  Herramienta gratuita y libre (<strong>GNU GPLv3</strong>) de captura de pantalla para escritorios Linux (Cinnamon / KDE Plasma), diseñada para recortar sin distracciones visuales y con una barra de controles en posición fija.
</p>

---

## Características principales

- **Cero ruido visual al iniciar:** al activar la captura, toda la pantalla se atenúa suavemente y el cursor cambia a una cruz (`+`) sin textos de ayuda ni botones flotantes.
- **Temporizador para menús contextuales:** opciones desde la bandeja del sistema para **Capturar en 3 segundos** o **Capturar en 5 segundos**, permitiendo abrir menús desplegables antes de congelar la pantalla.
- **Selección limpia:** el área arrastrada recupera el 100 % de su brillo original para ajustar los bordes con precisión.
- **Barra compacta de iconos en posición fija:** al soltar el clic aparece centrada en la parte inferior con etiquetas flotantes al pasar el ratón y acceso rápido a:
  - **Copiar (`Ctrl + C` / `Enter`):** envía el recorte directamente al portapapeles.
  - **Fijar en pantalla:** deja el recorte flotando encima de otras ventanas como nota visual (arrastrable con clic izquierdo y cerrable con clic derecho o doble clic).
  - **Guardar (`Ctrl + S`):** exporta la captura en formato PNG o JPEG.
  - **Anotaciones rápidas:** flechas, recuadros, **inserción de texto con formato** (fuente, tamaño, negrita, cursiva, subrayado, tachado y selector de color) y deshacer (`Ctrl + Z`).
  - **Nueva selección y Cancelar (`Esc` o clic derecho).**
- **Actualizaciones automáticas:** comprueba en segundo plano nuevas versiones publicadas en GitHub (y permite buscarlas manualmente desde la bandeja) para descargarlas, instalarlas y reiniciar la aplicación en un clic.

## Instalación en Linux Mint / Ubuntu / KDE

### Opción 1: Instalador `.deb` (recomendada)

1. Descarga el archivo `recortes-mint_1.2.0_all.deb` desde la sección [Releases](https://github.com/AlexDsoft/recortes-mint/releases).
2. Haz doble clic sobre el archivo descargado y pulsa **Instalar el paquete** (o ejecuta `sudo apt install ./recortes-mint_1.2.0_all.deb`).
3. Búscalo como **Recortes Mint** en el menú de aplicaciones o ejecútalo en segundo plano en la bandeja del sistema con:

       recortes-mint &

### Opción 2: Desde el código fuente

    git clone https://github.com/AlexDsoft/recortes-mint.git
    cd recortes-mint
    ./install.sh

También puedes generar tu propio paquete `.deb` ejecutando `./build-deb.sh`.

## Licencia y gratuidad

Este programa es **software libre y gratuito** distribuido bajo los términos de la licencia [GNU General Public License v3.0](LICENSE) (`GPL-3.0-or-later`). Eres libre de usarlo, copiarlo, estudiar su código fuente y redistribuir versiones modificadas bajo la misma licencia.
