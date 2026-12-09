#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Comunidad Software Libre
#
# Este programa es software libre: puedes redistribuirlo y/o modificarlo
# bajo los términos de la Licencia Pública General de GNU publicada por
# la Free Software Foundation, ya sea la versión 3 de la Licencia, o
# (a tu elección) cualquier versión posterior.

import os
import sys
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("XApp", "1.0")
from gi.repository import Gtk, Gdk, GdkPixbuf, GLib, XApp

from recortes_mint import __app_name__, __version__
from recortes_mint.overlay import CaptureOverlayWindow
from recortes_mint.updater import UpdateManager


class RecortesMintApp:
    """Gestiona el icono del área de notificación y lanza el modo captura."""

    def __init__(self, capture_on_start: bool = False):
        self.active_overlay = None
        self.pending_timer = None
        self.status_icon = None
        self.updater = UpdateManager()

        self._setup_tray_icon()

        if capture_on_start:
            GLib.timeout_add(160, self._trigger_capture_once)

        # Comprobar actualizaciones 5 s después de arrancar y cada 4 horas
        GLib.timeout_add_seconds(5, self._initial_update_check)
        GLib.timeout_add_seconds(4 * 3600, self._periodic_update_check)

    def _initial_update_check(self):
        self.updater.check_for_updates(silent=True)
        return False

    def _periodic_update_check(self):
        self.updater.check_for_updates(silent=True)
        return True

    def _setup_tray_icon(self):
        self.status_icon = XApp.StatusIcon()
        self.status_icon.set_icon_name(
            os.path.join(
                os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                "data",
                "recortes-mint.svg",
            )
        )
        self.status_icon.set_tooltip_text(
            f"{__app_name__} v{__version__} — Haz clic para capturar pantalla"
        )
        # Clic izquierdo directo inicia el recorte inmediatamente
        self.status_icon.connect("activate", lambda *_: self.start_capture(0))

        # Menú contextual para clic derecho
        menu = Gtk.Menu()

        item_capture = Gtk.MenuItem(label="Hacer captura ahora")
        item_capture.connect("activate", lambda *_: self.start_capture(0))
        menu.append(item_capture)

        item_delay_3 = Gtk.MenuItem(label="Capturar en 3 segundos")
        item_delay_3.connect("activate", lambda *_: self.start_capture(3))
        menu.append(item_delay_3)

        item_delay_5 = Gtk.MenuItem(label="Capturar en 5 segundos")
        item_delay_5.connect("activate", lambda *_: self.start_capture(5))
        menu.append(item_delay_5)

        menu.append(Gtk.SeparatorMenuItem())

        item_update = Gtk.MenuItem(label="Buscar actualizaciones")
        item_update.connect("activate", lambda *_: self.updater.check_for_updates(silent=False))
        menu.append(item_update)

        item_about = Gtk.MenuItem(label="Acerca de (Software Libre GPLv3)")
        item_about.connect("activate", lambda *_: self._show_about())
        menu.append(item_about)

        menu.append(Gtk.SeparatorMenuItem())

        item_quit = Gtk.MenuItem(label="Salir")
        item_quit.connect("activate", lambda *_: Gtk.main_quit())
        menu.append(item_quit)

        menu.show_all()
        self.status_icon.set_secondary_menu(menu)

    def _trigger_capture_once(self):
        self.start_capture(0)
        return False

    def start_capture(self, delay_seconds: int = 0):
        if self.active_overlay is not None or self.pending_timer is not None:
            return

        # Si no hay retardo, pausa breve (120 ms) para que se cierre el menú de la bandeja
        delay_ms = delay_seconds * 1000 if delay_seconds > 0 else 120
        self.pending_timer = GLib.timeout_add(delay_ms, self._capture_screen)

    def _capture_screen(self):
        self.pending_timer = None
        root_win = Gdk.get_default_root_window()
        if not root_win:
            return False

        width = root_win.get_width()
        height = root_win.get_height()
        screenshot = Gdk.pixbuf_get_from_window(root_win, 0, 0, width, height)

        if screenshot:
            self.active_overlay = CaptureOverlayWindow(
                screenshot, on_close_callback=self._on_overlay_closed
            )
            self.active_overlay.show_all()

        return False

    def _on_overlay_closed(self):
        self.active_overlay = None

    def _show_about(self):
        about = Gtk.AboutDialog()
        about.set_program_name(__app_name__)
        about.set_version(__version__)
        about.set_comments(
            "Aplicación gratuita y libre (GNU GPLv3) para capturas de pantalla "
            "limpias en Linux Mint."
        )
        about.set_license_type(Gtk.License.GPL_3_0)
        about.set_logo(
            GdkPixbuf.Pixbuf.new_from_file_at_size(
                os.path.join(
                    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    "data",
                    "recortes-mint.svg",
                ),
                64,
                64,
            )
        )
        about.run()
        about.destroy()


def main():
    capture_now = "--capture" in sys.argv or "-c" in sys.argv
    RecortesMintApp(capture_on_start=capture_now)
    Gtk.main()


if __name__ == "__main__":
    main()
