# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Comunidad Software Libre
#
# Este programa es software libre: puedes redistribuirlo y/o modificarlo
# bajo los términos de la Licencia Pública General de GNU publicada por
# la Free Software Foundation, ya sea la versión 3 de la Licencia, o
# (a tu elección) cualquier versión posterior.

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gtk, Gdk, GdkPixbuf


class PinnedCaptureWindow(Gtk.Window):
    """Mantiene un recorte flotando siempre visible sobre otras ventanas."""

    def __init__(self, pixbuf: GdkPixbuf.Pixbuf):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.pixbuf = pixbuf

        self.set_title("Recorte anclado")
        self.set_decorated(False)
        self.set_keep_above(True)
        self.set_resizable(False)
        self.set_skip_taskbar_hint(True)

        frame = Gtk.Frame()
        frame.get_style_context().add_class("pinned-frame")

        image = Gtk.Image.new_from_pixbuf(self.pixbuf)
        event_box = Gtk.EventBox()
        event_box.add(image)
        event_box.set_tooltip_text(
            "Arrastra para mover · Clic derecho o doble clic para cerrar"
        )

        event_box.add_events(
            Gdk.EventMask.BUTTON_PRESS_MASK
            | Gdk.EventMask.POINTER_MOTION_MASK
        )
        event_box.connect("button-press-event", self._on_button_press)

        frame.add(event_box)
        self.add(frame)
        self.show_all()

    def _on_button_press(self, widget, event):
        if event.button == 3 or (
            event.button == 1 and event.type == Gdk.EventType._2BUTTON_PRESS
        ):
            self.destroy()
            return True

        if event.button == 1:
            self.begin_move_drag(
                event.button, int(event.x_root), int(event.y_root), event.time
            )
            return True
        return False
