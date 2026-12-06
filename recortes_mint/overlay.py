import os
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Comunidad Software Libre
#
# Este programa es software libre: puedes redistribuirlo y/o modificarlo
# bajo los términos de la Licencia Pública General de GNU publicada por
# la Free Software Foundation, ya sea la versión 3 de la Licencia, o
# (a tu elección) cualquier versión posterior.

import math
from datetime import datetime
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
import cairo
from gi.repository import Gtk, Gdk, GdkPixbuf

from recortes_mint import __app_name__, __version__
from recortes_mint.pin import PinnedCaptureWindow


class CaptureOverlayWindow(Gtk.Window):
    """
    Lienzo a pantalla completa:
    1. Muestra la pantalla atenuada y cursor en cruz sin ningún elemento extra.
    2. Permite seleccionar un rectángulo iluminando el área elegida.
    3. Al soltar el ratón, despliega la barra de controles siempre en la
       misma posición fija (parte inferior centrada).
    """

    def __init__(self, screenshot: GdkPixbuf.Pixbuf, on_close_callback=None):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.screenshot = screenshot
        self.on_close_callback = on_close_callback

        self.screen_w = screenshot.get_width()
        self.screen_h = screenshot.get_height()

        # Estado de selección
        self.is_selecting = False
        self.selection_done = False
        self.start_x = 0.0
        self.start_y = 0.0
        self.end_x = 0.0
        self.end_y = 0.0

        # Estado de anotaciones simples post-recorte
        self.tool_mode = "select"  # "select" | "arrow" | "rect"
        self.is_annotating = False
        self.ann_start = (0.0, 0.0)
        self.ann_current = (0.0, 0.0)
        self.annotations = []

        self._setup_window()
        self._build_ui()

    def _setup_window(self):
        self.set_title(__app_name__)
        self.set_decorated(False)
        self.set_keep_above(True)
        self.set_app_paintable(True)
        self.set_default_size(self.screen_w, self.screen_h)
        self.fullscreen()

        self.add_events(Gdk.EventMask.KEY_PRESS_MASK)
        self.connect("key-press-event", self._on_key_press)
        self.connect("realize", self._on_realize)
        self.connect("destroy", self._on_destroy)

        self._apply_css()

    def _apply_css(self):
        css = b"""
        .fixed-control-bar {
            background-color: rgba(30, 32, 34, 0.94);
            border: 1px solid rgba(255, 255, 255, 0.16);
            border-radius: 12px;
            padding: 8px 14px;
            box-shadow: 0 8px 24px rgba(0, 0, 0, 0.55);
        }
        .fixed-control-bar button {
            background-image: none;
            background-color: rgba(255, 255, 255, 0.08);
            color: #f2f2f2;
            border: 1px solid rgba(255, 255, 255, 0.12);
            border-radius: 8px;
            padding: 6px 12px;
            font-weight: 600;
        }
        .fixed-control-bar button:hover {
            background-color: rgba(255, 255, 255, 0.18);
        }
        .fixed-control-bar button.primary-action {
            background-color: #35a854;
            border-color: #2d9148;
            color: #ffffff;
        }
        .fixed-control-bar button.primary-action:hover {
            background-color: #3ebd60;
        }
        .fixed-control-bar button.active-tool {
            background-color: #2b7de9;
            border-color: #1f66c4;
            color: #ffffff;
        }
        """
        provider = Gtk.CssProvider()
        provider.load_from_data(css)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(),
            provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )

    def _build_ui(self):
        self.overlay = Gtk.Overlay()
        self.add(self.overlay)

        # Lienzo principal (sin ningún botón visible al principio)
        self.canvas = Gtk.DrawingArea()
        self.canvas.add_events(
            Gdk.EventMask.BUTTON_PRESS_MASK
            | Gdk.EventMask.BUTTON_RELEASE_MASK
            | Gdk.EventMask.POINTER_MOTION_MASK
        )
        self.canvas.connect("draw", self._on_draw)
        self.canvas.connect("button-press-event", self._on_button_press)
        self.canvas.connect("motion-notify-event", self._on_motion_notify)
        self.canvas.connect("button-release-event", self._on_button_release)
        self.overlay.add(self.canvas)

        # Barra de controles en posición FIJA (parte inferior centrada)
        self.fixed_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.fixed_bar.get_style_context().add_class("fixed-control-bar")
        self.fixed_bar.set_halign(Gtk.Align.CENTER)
        self.fixed_bar.set_valign(Gtk.Align.END)
        self.fixed_bar.set_margin_bottom(32)
        self.fixed_bar.set_no_show_all(True)

        # Botón principal: Copiar al portapapeles
        btn_copy = Gtk.Button(label="Copiar (Ctrl+C)")
        btn_copy.get_style_context().add_class("primary-action")
        btn_copy.connect("clicked", lambda *_: self.copy_to_clipboard())
        self.fixed_bar.pack_start(btn_copy, False, False, 0)

        # Botón: Pegar / Anclar flotante en pantalla
        btn_pin = Gtk.Button(label="Fijar en pantalla")
        btn_pin.connect("clicked", lambda *_: self.pin_capture())
        self.fixed_bar.pack_start(btn_pin, False, False, 0)

        # Botón: Guardar archivo
        btn_save = Gtk.Button(label="Guardar (Ctrl+S)")
        btn_save.connect("clicked", lambda *_: self.save_to_file())
        self.fixed_bar.pack_start(btn_save, False, False, 0)

        self.fixed_bar.pack_start(
            Gtk.Separator(orientation=Gtk.Orientation.VERTICAL), False, False, 4
        )

        # Herramientas rápidas de anotación
        self.btn_arrow = Gtk.Button(label="Flecha")
        self.btn_arrow.connect("clicked", lambda *_: self._set_tool("arrow"))
        self.fixed_bar.pack_start(self.btn_arrow, False, False, 0)

        self.btn_rect = Gtk.Button(label="Recuadro")
        self.btn_rect.connect("clicked", lambda *_: self._set_tool("rect"))
        self.fixed_bar.pack_start(self.btn_rect, False, False, 0)

        btn_undo = Gtk.Button(label="Deshacer")
        btn_undo.connect("clicked", lambda *_: self._undo_annotation())
        self.fixed_bar.pack_start(btn_undo, False, False, 0)

        self.fixed_bar.pack_start(
            Gtk.Separator(orientation=Gtk.Orientation.VERTICAL), False, False, 4
        )

        # Reiniciar selección
        btn_reset = Gtk.Button(label="Nuevo")
        btn_reset.connect("clicked", lambda *_: self._reset_selection())
        self.fixed_bar.pack_start(btn_reset, False, False, 0)

        # Información de licencia libre (GPLv3)
        btn_about = Gtk.Button(label="?")
        btn_about.set_tooltip_text("Acerca de y Licencia Libre (GPLv3)")
        btn_about.connect("clicked", lambda *_: self._show_about_dialog())
        self.fixed_bar.pack_start(btn_about, False, False, 0)

        # Cancelar
        btn_cancel = Gtk.Button(label="Cancelar (Esc)")
        btn_cancel.connect("clicked", lambda *_: self.destroy())
        self.fixed_bar.pack_start(btn_cancel, False, False, 0)

        self.overlay.add_overlay(self.fixed_bar)

    def _on_realize(self, widget):
        gdk_win = widget.get_window()
        if gdk_win:
            crosshair = Gdk.Cursor.new_for_display(
                gdk_win.get_display(), Gdk.CursorType.CROSSHAIR
            )
            gdk_win.set_cursor(crosshair)

    def _on_destroy(self, *_):
        if self.on_close_callback:
            self.on_close_callback()

    def _get_selection_rect(self):
        x = min(self.start_x, self.end_x)
        y = min(self.start_y, self.end_y)
        w = abs(self.end_x - self.start_x)
        h = abs(self.end_y - self.start_y)
        return x, y, w, h

    def _on_draw(self, widget, cr: cairo.Context):
        # 1. Dibujar captura base completa
        Gdk.cairo_set_source_pixbuf(cr, self.screenshot, 0, 0)
        cr.paint()

        # 2. Aplicar capa atenuada (tono apagado) sobre toda la pantalla
        cr.set_source_rgba(0.0, 0.0, 0.0, 0.48)
        cr.rectangle(0, 0, self.screen_w, self.screen_h)
        cr.fill()

        # 3. Si hay selección activa o finalizada, iluminar al 100% ese rectángulo
        x, y, w, h = self._get_selection_rect()
        if w > 1 and h > 1:
            cr.save()
            cr.rectangle(x, y, w, h)
            cr.clip()

            # Restaurar imagen nítida sin atenuación dentro del área seleccionada
            Gdk.cairo_set_source_pixbuf(cr, self.screenshot, 0, 0)
            cr.paint()

            # Dibujar anotaciones confirmadas
            for item in self.annotations:
                self._draw_annotation(cr, item)

            # Dibujar anotación en curso
            if self.is_annotating:
                self._draw_annotation(
                    cr,
                    {
                        "type": self.tool_mode,
                        "start": self.ann_start,
                        "end": self.ann_current,
                    },
                )

            cr.restore()

            # Borde limpio alrededor de la selección
            cr.set_source_rgba(0.21, 0.66, 0.33, 0.95)
            cr.set_line_width(2.0)
            cr.rectangle(x, y, w, h)
            cr.stroke()

        return False

    def _draw_annotation(self, cr: cairo.Context, item: dict):
        x1, y1 = item["start"]
        x2, y2 = item["end"]
        cr.set_source_rgba(0.92, 0.22, 0.22, 0.95)
        cr.set_line_width(3.0)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)

        if item["type"] == "rect":
            rx, ry = min(x1, x2), min(y1, y2)
            rw, rh = abs(x2 - x1), abs(y2 - y1)
            cr.rectangle(rx, ry, rw, rh)
            cr.stroke()
        elif item["type"] == "arrow":
            cr.move_to(x1, y1)
            cr.line_to(x2, y2)
            cr.stroke()

            angle = math.atan2(y2 - y1, x2 - x1)
            head_len = 15.0
            for side in (-0.45, 0.45):
                hx = x2 - head_len * math.cos(angle + side)
                hy = y2 - head_len * math.sin(angle + side)
                cr.move_to(x2, y2)
                cr.line_to(hx, hy)
                cr.stroke()

    def _on_button_press(self, widget, event):
        if event.button == 3:
            self.destroy()
            return True

        if event.button != 1:
            return False

        if self.selection_done and self.tool_mode in ("arrow", "rect"):
            self.is_annotating = True
            self.ann_start = (event.x, event.y)
            self.ann_current = (event.x, event.y)
            return True

        # Iniciar nueva selección limpia
        self.fixed_bar.hide()
        self.fixed_bar.set_no_show_all(True)
        self.annotations.clear()
        self._set_tool("select")

        self.is_selecting = True
        self.selection_done = False
        self.start_x = event.x
        self.start_y = event.y
        self.end_x = event.x
        self.end_y = event.y
        self.canvas.queue_draw()
        return True

    def _on_motion_notify(self, widget, event):
        if self.is_selecting:
            self.end_x = event.x
            self.end_y = event.y
            self.canvas.queue_draw()
            return True

        if self.is_annotating:
            self.ann_current = (event.x, event.y)
            self.canvas.queue_draw()
            return True

        return False

    def _on_button_release(self, widget, event):
        if event.button != 1:
            return False

        if self.is_selecting:
            self.is_selecting = False
            self.end_x = event.x
            self.end_y = event.y
            _, _, w, h = self._get_selection_rect()

            if w >= 6 and h >= 6:
                self.selection_done = True
                self.fixed_bar.set_no_show_all(False)
                self.fixed_bar.show_all()
            else:
                self._reset_selection()

            self.canvas.queue_draw()
            return True

        if self.is_annotating:
            self.is_annotating = False
            self.annotations.append(
                {
                    "type": self.tool_mode,
                    "start": self.ann_start,
                    "end": (event.x, event.y),
                }
            )
            self.canvas.queue_draw()
            return True

        return False

    def _set_tool(self, mode: str):
        self.tool_mode = mode
        for btn, name in ((self.btn_arrow, "arrow"), (self.btn_rect, "rect")):
            ctx = btn.get_style_context()
            if mode == name:
                ctx.add_class("active-tool")
            else:
                ctx.remove_class("active-tool")

    def _undo_annotation(self):
        if self.annotations:
            self.annotations.pop()
            self.canvas.queue_draw()

    def _reset_selection(self):
        self.is_selecting = False
        self.selection_done = False
        self.start_x = self.end_x = 0.0
        self.start_y = self.end_y = 0.0
        self.annotations.clear()
        self._set_tool("select")
        self.fixed_bar.hide()
        self.fixed_bar.set_no_show_all(True)
        self.canvas.queue_draw()

    def _render_cropped_pixbuf(self) -> GdkPixbuf.Pixbuf | None:
        x, y, w, h = self._get_selection_rect()
        ix, iy, iw, ih = int(x), int(y), int(w), int(h)
        if iw <= 0 or ih <= 0:
            return None

        surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, iw, ih)
        cr = cairo.Context(surface)

        Gdk.cairo_set_source_pixbuf(cr, self.screenshot, -ix, -iy)
        cr.paint()

        cr.translate(-ix, -iy)
        for item in self.annotations:
            self._draw_annotation(cr, item)

        return Gdk.pixbuf_get_from_surface(surface, 0, 0, iw, ih)

    def copy_to_clipboard(self):
        cropped = self._render_cropped_pixbuf()
        if cropped:
            clipboard = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
            clipboard.set_image(cropped)
            clipboard.store()
        self.destroy()

    def pin_capture(self):
        cropped = self._render_cropped_pixbuf()
        if cropped:
            PinnedCaptureWindow(cropped)
        self.destroy()

    def save_to_file(self):
        cropped = self._render_cropped_pixbuf()
        if not cropped:
            return

        dialog = Gtk.FileChooserDialog(
            title="Guardar captura de pantalla",
            parent=self,
            action=Gtk.FileChooserAction.SAVE,
        )
        dialog.add_buttons(
            Gtk.STOCK_CANCEL,
            Gtk.ResponseType.CANCEL,
            Gtk.STOCK_SAVE,
            Gtk.ResponseType.OK,
        )
        dialog.set_do_overwrite_confirmation(True)
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        dialog.set_current_name(f"Captura_{timestamp}.png")

        response = dialog.run()
        filename = dialog.get_filename()
        dialog.destroy()

        if response == Gtk.ResponseType.OK and filename:
            if not filename.lower().endswith((".png", ".jpg", ".jpeg")):
                filename += ".png"
            fmt = "jpeg" if filename.lower().endswith((".jpg", ".jpeg")) else "png"
            cropped.savev(filename, fmt, [], [])
            self.destroy()

    def _show_about_dialog(self):
        about = Gtk.AboutDialog(transient_for=self, modal=True)
        about.set_program_name(__app_name__)
        about.set_version(__version__)
        about.set_comments(
            "Herramienta gratuita y de código abierto para realizar capturas "
            "de pantalla sin distracciones visuales en Linux Mint."
        )
        about.set_license_type(Gtk.License.GPL_3_0)
        about.set_logo(GdkPixbuf.Pixbuf.new_from_file_at_size(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "recortes-mint.svg"), 64, 64))
        about.run()
        about.destroy()

    def _on_key_press(self, widget, event):
        keyval = event.keyval
        ctrl = bool(event.state & Gdk.ModifierType.CONTROL_MASK)

        if keyval == Gdk.KEY_Escape:
            self.destroy()
            return True
        if self.selection_done:
            if keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter) or (
                ctrl and keyval in (Gdk.KEY_c, Gdk.KEY_C)
            ):
                self.copy_to_clipboard()
                return True
            if ctrl and keyval in (Gdk.KEY_s, Gdk.KEY_S):
                self.save_to_file()
                return True
            if ctrl and keyval in (Gdk.KEY_z, Gdk.KEY_Z):
                self._undo_annotation()
                return True
        return False
