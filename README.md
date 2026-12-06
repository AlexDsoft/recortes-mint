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

### Opción 1: Instalador `.deb` (recomendada)

1. Descarga el archivo `recortes-mint_1.0.0_all.deb` desde la sección [Releases](https://github.com/AlexDsoft/recortes-mint/releases).
2. Haz doble clic sobre el archivo descargado y pulsa **Instalar el paquete**.
3. Búscalo como **Recortes Mint** en el menú de inicio para anclarlo al panel o ejecútalo en segundo plano en la bandeja del sistema con:

       recortes-mint &

### Opción 2: Desde el código fuente

    git clone https://github.com/AlexDsoft/recortes-mint.git
    cd recortes-mint
    ./install.sh

También puedes generar tu propio paquete `.deb` ejecutando `./build-deb.sh`.

## Licencia y gratuidad

Este programa es **software libre y gratuito** distribuido bajo los términos de la licencia [GNU General Public License v3.0](LICENSE) (`GPL-3.0-or-later`). Eres libre de usarlo, copiarlo, estudiar su código fuente y redistribuir versiones modificadas bajo la misma licencia.
