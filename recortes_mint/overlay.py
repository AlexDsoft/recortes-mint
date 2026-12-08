# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Comunidad Software Libre
#
# Este programa es software libre: puedes redistribuirlo y/o modificarlo
# bajo los términos de la Licencia Pública General de GNU publicada por
# la Free Software Foundation, ya sea la versión 3 de la Licencia, o
# (a tu elección) cualquier versión posterior.

import os
import math
from datetime import datetime
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("Pango", "1.0")
gi.require_version("PangoCairo", "1.0")
import cairo
from gi.repository import Gtk, Gdk, GdkPixbuf, Pango, PangoCairo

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

        # Estado de anotaciones post-recorte
        self.tool_mode = "select"  # "select" | "arrow" | "rect" | "text"
        self.is_annotating = False
        self.ann_start = (0.0, 0.0)
        self.ann_current = (0.0, 0.0)
        self.annotations = []

        # Estado de inserción de texto
        self.is_editing_text = False
        self.text_pos = (0.0, 0.0)
        self.text_color = (0.92, 0.22, 0.22, 1.0)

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
            border-radius: 14px;
            padding: 8px 12px;
            box-shadow: 0 8px 24px rgba(0, 0, 0, 0.55);
        }
        .fixed-control-bar button {
            background-image: none;
            background-color: rgba(255, 255, 255, 0.08);
            color: #f2f2f2;
            border: 1px solid rgba(255, 255, 255, 0.12);
            border-radius: 10px;
            padding: 5px 6px;
            min-width: 50px;
            min-height: 48px;
        }
        .fixed-control-bar button:hover {
            background-color: rgba(255, 255, 255, 0.22);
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
        .fixed-control-bar button.cancel-action:hover {
            background-color: rgba(220, 53, 69, 0.85);
            border-color: rgba(220, 53, 69, 0.95);
        }
        .hover-tooltip-pill {
            background-color: rgba(20, 22, 24, 0.96);
            color: #ffffff;
            border: 1px solid rgba(255, 255, 255, 0.22);
            border-radius: 8px;
            padding: 6px 14px;
            font-size: 13px;
            font-weight: 600;
            box-shadow: 0 4px 14px rgba(0, 0, 0, 0.50);
        }
        .text-editor-panel {
            background-color: rgba(28, 30, 33, 0.97);
            color: #f2f2f2;
            border: 1px solid rgba(255, 255, 255, 0.22);
            border-radius: 14px;
            padding: 12px 14px;
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.65);
        }
        .text-editor-panel button,
        .text-editor-panel togglebutton {
            background-image: none;
            background-color: rgba(255, 255, 255, 0.10);
            color: #f2f2f2;
            border: 1px solid rgba(255, 255, 255, 0.16);
            border-radius: 7px;
            padding: 4px 10px;
            min-height: 30px;
        }
        .text-editor-panel button:hover,
        .text-editor-panel togglebutton:hover {
            background-color: rgba(255, 255, 255, 0.22);
        }
        .text-editor-panel togglebutton:checked {
            background-color: #2b7de9;
            border-color: #1f66c4;
            color: #ffffff;
        }
        .text-editor-panel button.confirm-text-btn {
            background-color: #35a854;
            border-color: #2d9148;
            color: #ffffff;
            font-weight: 600;
        }
        .text-editor-panel button.confirm-text-btn:hover {
            background-color: #3ebd60;
        }
        .text-input-scroll {
            border: 1px solid rgba(255, 255, 255, 0.25);
            border-radius: 8px;
        }
        .text-input-view,
        .text-input-view text {
            background-color: rgba(18, 20, 22, 0.95);
            color: #ffffff;
            font-size: 14px;
        }
        """
        provider = Gtk.CssProvider()
        provider.load_from_data(css)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(),
            provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )

    def _draw_button_icon(self, widget, cr: cairo.Context, icon_name: str):
        alloc_w = widget.get_allocated_width()
        alloc_h = widget.get_allocated_height()
        scale = min(alloc_w, alloc_h) / 17.5

        cr.set_antialias(cairo.ANTIALIAS_BEST)
        cr.translate(alloc_w / 2.0, alloc_h / 2.0)
        cr.scale(scale, scale)
        cr.translate(-10.0, -10.0)

        cr.set_source_rgba(1.0, 1.0, 1.0, 0.98)
        cr.set_line_width(1.65)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.set_line_join(cairo.LINE_JOIN_ROUND)

        if icon_name == "copy":
            cr.move_to(8, 6)
            cr.line_to(8, 3.5)
            cr.line_to(16.5, 3.5)
            cr.line_to(16.5, 13)
            cr.line_to(14, 13)
            cr.stroke()
            cr.rectangle(3.5, 7, 9, 10)
            cr.stroke()

        elif icon_name == "pin":
            cr.save()
            cr.translate(10, 10)
            cr.rotate(math.radians(45))
            cr.move_to(-3.5, -6)
            cr.line_to(3.5, -6)
            cr.move_to(-2.2, -6)
            cr.line_to(-2.2, -1)
            cr.line_to(-4.2, 1.5)
            cr.line_to(4.2, 1.5)
            cr.line_to(2.2, -1)
            cr.line_to(2.2, -6)
            cr.stroke()
            cr.move_to(0, 1.5)
            cr.line_to(0, 7.5)
            cr.stroke()
            cr.restore()

        elif icon_name == "save":
            cr.move_to(10, 3.5)
            cr.line_to(10, 12.5)
            cr.move_to(6.2, 9)
            cr.line_to(10, 12.8)
            cr.line_to(13.8, 9)
            cr.move_to(3.5, 13)
            cr.line_to(3.5, 16.5)
            cr.line_to(16.5, 16.5)
            cr.line_to(16.5, 13)
            cr.stroke()

        elif icon_name == "arrow":
            cr.move_to(4.5, 15.5)
            cr.line_to(15.5, 4.5)
            cr.move_to(8.5, 4.5)
            cr.line_to(15.5, 4.5)
            cr.line_to(15.5, 11.5)
            cr.stroke()

        elif icon_name == "rect":
            cr.rectangle(3.5, 5, 13, 10)
            cr.stroke()

        elif icon_name == "text":
            cr.move_to(4.5, 5.5)
            cr.line_to(4.5, 4.0)
            cr.line_to(15.5, 4.0)
            cr.line_to(15.5, 5.5)
            cr.move_to(10.0, 4.0)
            cr.line_to(10.0, 16.0)
            cr.move_to(7.5, 16.0)
            cr.line_to(12.5, 16.0)
            cr.stroke()

        elif icon_name == "undo":
            cr.move_to(7.5, 4.5)
            cr.line_to(4, 8)
            cr.line_to(7.5, 11.5)
            cr.move_to(4.5, 8)
            cr.line_to(11.5, 8)
            cr.arc(11.5, 11.75, 3.75, -math.pi / 2, math.pi / 2)
            cr.line_to(7, 15.5)
            cr.stroke()

        elif icon_name == "reset":
            cr.move_to(6.5, 3)
            cr.line_to(6.5, 13.5)
            cr.line_to(17, 13.5)
            cr.move_to(3, 6.5)
            cr.line_to(13.5, 6.5)
            cr.line_to(13.5, 17)
            cr.stroke()

        elif icon_name == "info":
            cr.arc(10, 10, 7.2, 0, 2 * math.pi)
            cr.stroke()
            cr.move_to(10, 9.5)
            cr.line_to(10, 14)
            cr.stroke()
            cr.arc(10, 6.5, 0.9, 0, 2 * math.pi)
            cr.fill()

        elif icon_name == "cancel":
            cr.move_to(5, 5)
            cr.line_to(15, 15)
            cr.move_to(15, 5)
            cr.line_to(5, 15)
            cr.stroke()

        return False

    def _set_pointer_cursor(self, widget=None):
        top_win = self.get_window()
        if top_win:
            arrow = Gdk.Cursor.new_for_display(
                top_win.get_display(), Gdk.CursorType.LEFT_PTR
            )
            top_win.set_cursor(arrow)
            if widget is not None and hasattr(widget, "get_event_window"):
                ev_win = widget.get_event_window()
                if ev_win:
                    ev_win.set_cursor(arrow)

    def _set_crosshair_cursor(self):
        top_win = self.get_window()
        if top_win:
            crosshair = Gdk.Cursor.new_for_display(
                top_win.get_display(), Gdk.CursorType.CROSSHAIR
            )
            top_win.set_cursor(crosshair)

    def _on_btn_enter(self, widget, event, tooltip: str):
        self._set_pointer_cursor(widget)
        self.hover_label.set_text(tooltip)
        self.hover_label.show()
        return False

    def _on_btn_leave(self, widget, event):
        self._set_crosshair_cursor()
        self.hover_label.hide()
        return False

    def _make_icon_button(self, icon_name: str, tooltip: str, callback, css_class: str = None) -> Gtk.Button:
        btn = Gtk.Button()
        btn.add_events(Gdk.EventMask.ENTER_NOTIFY_MASK | Gdk.EventMask.LEAVE_NOTIFY_MASK)
        if css_class:
            btn.get_style_context().add_class(css_class)
        icon_area = Gtk.DrawingArea()
        icon_area.set_size_request(36, 36)
        icon_area.set_hexpand(True)
        icon_area.set_vexpand(True)
        icon_area.connect("draw", self._draw_button_icon, icon_name)
        btn.add(icon_area)
        btn.connect("realize", lambda w: self._set_pointer_cursor(w))
        btn.connect("enter-notify-event", self._on_btn_enter, tooltip)
        btn.connect("leave-notify-event", self._on_btn_leave)
        btn.connect("clicked", lambda *_: callback())
        return btn

    def _build_text_editor_panel(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        box.get_style_context().add_class("text-editor-panel")
        box.set_halign(Gtk.Align.CENTER)
        box.set_valign(Gtk.Align.START)
        box.set_margin_top(24)
        box.set_no_show_all(True)
        box.add_events(Gdk.EventMask.ENTER_NOTIFY_MASK | Gdk.EventMask.LEAVE_NOTIFY_MASK)
        box.connect("enter-notify-event", lambda w, e: self._set_pointer_cursor(w))
        box.connect("leave-notify-event", lambda w, e: self._set_crosshair_cursor())

        # Fila 1: Fuente, tamaño, estilos y colores
        fmt_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)

        self.font_combo = Gtk.ComboBoxText()
        font_map = PangoCairo.font_map_get_default()
        families = sorted({fam.get_name() for fam in font_map.list_families()})
        default_idx = 0
        for idx, name in enumerate(families):
            self.font_combo.append_text(name)
            if name.lower() in ("sans", "ubuntu", "dejavu sans", "noto sans"):
                default_idx = idx
        self.font_combo.set_active(default_idx)
        self.font_combo.connect("changed", lambda *_: self.canvas.queue_draw())
        fmt_row.pack_start(self.font_combo, False, False, 0)

        adj = Gtk.Adjustment(value=24, lower=8, upper=144, step_increment=2, page_increment=6)
        self.size_spin = Gtk.SpinButton(adjustment=adj, climb_rate=1, digits=0)
        self.size_spin.set_width_chars(3)
        self.size_spin.connect("value-changed", lambda *_: self.canvas.queue_draw())
        fmt_row.pack_start(self.size_spin, False, False, 0)

        self.btn_bold = Gtk.ToggleButton()
        lbl_b = Gtk.Label()
        lbl_b.set_markup("<b>N</b>")
        self.btn_bold.add(lbl_b)
        self.btn_bold.connect("toggled", lambda *_: self.canvas.queue_draw())
        fmt_row.pack_start(self.btn_bold, False, False, 0)

        self.btn_italic = Gtk.ToggleButton()
        lbl_i = Gtk.Label()
        lbl_i.set_markup("<i>K</i>")
        self.btn_italic.add(lbl_i)
        self.btn_italic.connect("toggled", lambda *_: self.canvas.queue_draw())
        fmt_row.pack_start(self.btn_italic, False, False, 0)

        self.btn_underline = Gtk.ToggleButton()
        lbl_u = Gtk.Label()
        lbl_u.set_markup("<u>S</u>")
        self.btn_underline.add(lbl_u)
        self.btn_underline.connect("toggled", lambda *_: self.canvas.queue_draw())
        fmt_row.pack_start(self.btn_underline, False, False, 0)

        self.btn_strike = Gtk.ToggleButton()
        lbl_s = Gtk.Label()
        lbl_s.set_markup("<s>T</s>")
        self.btn_strike.add(lbl_s)
        self.btn_strike.connect("toggled", lambda *_: self.canvas.queue_draw())
        fmt_row.pack_start(self.btn_strike, False, False, 0)

        fmt_row.pack_start(
            Gtk.Separator(orientation=Gtk.Orientation.VERTICAL), False, False, 2
        )

        # Paleta de colores rápidos + selector personalizado
        swatches = [
            ("#eb3737", (0.92, 0.22, 0.22, 1.0)),
            ("#f5c518", (0.96, 0.77, 0.09, 1.0)),
            ("#35a854", (0.21, 0.66, 0.33, 1.0)),
            ("#2b7de9", (0.17, 0.49, 0.91, 1.0)),
            ("#f2711c", (0.95, 0.44, 0.11, 1.0)),
            ("#ffffff", (1.0, 1.0, 1.0, 1.0)),
            ("#141414", (0.08, 0.08, 0.08, 1.0)),
        ]
        for hex_code, rgba_tuple in swatches:
            swatch_btn = Gtk.Button()
            swatch_btn.set_size_request(24, 24)
            s_prov = Gtk.CssProvider()
            s_prov.load_from_data(
                f"button {{ background-color: {hex_code}; min-width: 24px; min-height: 24px; padding: 0; border-radius: 6px; }}".encode()
            )
            swatch_btn.get_style_context().add_provider(
                s_prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
            )
            swatch_btn.connect("clicked", self._on_swatch_clicked, rgba_tuple)
            fmt_row.pack_start(swatch_btn, False, False, 0)

        self.color_btn = Gtk.ColorButton()
        init_rgba = Gdk.RGBA(*self.text_color)
        self.color_btn.set_rgba(init_rgba)
        self.color_btn.connect("color-set", self._on_color_btn_set)
        fmt_row.pack_start(self.color_btn, False, False, 0)

        box.pack_start(fmt_row, False, False, 0)

        # Fila 2: Cuadro de escritura multilínea + botones Confirmar/Cancelar
        input_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)

        scroll = Gtk.ScrolledWindow()
        scroll.get_style_context().add_class("text-input-scroll")
        scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scroll.set_size_request(380, 56)

        self.text_view = Gtk.TextView()
        self.text_view.get_style_context().add_class("text-input-view")
        self.text_view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self.text_view.set_left_margin(8)
        self.text_view.set_right_margin(8)
        self.text_view.set_top_margin(6)
        self.text_view.set_bottom_margin(6)
        self.text_buffer = self.text_view.get_buffer()
        self.text_buffer.connect("changed", lambda *_: self.canvas.queue_draw())
        scroll.add(self.text_view)
        input_row.pack_start(scroll, True, True, 0)

        actions_col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        btn_ok = Gtk.Button(label="Insertar (Ctrl+Enter)")
        btn_ok.get_style_context().add_class("confirm-text-btn")
        btn_ok.connect("clicked", lambda *_: self._commit_text_annotation())
        actions_col.pack_start(btn_ok, True, True, 0)

        btn_cancel_txt = Gtk.Button(label="Cancelar (Esc)")
        btn_cancel_txt.connect("clicked", lambda *_: self._cancel_text_editor())
        actions_col.pack_start(btn_cancel_txt, True, True, 0)

        input_row.pack_start(actions_col, False, False, 0)
        box.pack_start(input_row, False, False, 0)

        return box

    def _on_swatch_clicked(self, widget, rgba_tuple):
        self.text_color = rgba_tuple
        self.color_btn.set_rgba(Gdk.RGBA(*rgba_tuple))
        self.canvas.queue_draw()

    def _on_color_btn_set(self, widget):
        rgba = widget.get_rgba()
        self.text_color = (rgba.red, rgba.green, rgba.blue, rgba.alpha)
        self.canvas.queue_draw()

    def _get_current_text_item(self) -> dict:
        start_iter, end_iter = self.text_buffer.get_bounds()
        text = self.text_buffer.get_text(start_iter, end_iter, False)
        return {
            "type": "text",
            "pos": self.text_pos,
            "text": text,
            "family": self.font_combo.get_active_text() or "Sans",
            "size": int(self.size_spin.get_value()),
            "bold": self.btn_bold.get_active(),
            "italic": self.btn_italic.get_active(),
            "underline": self.btn_underline.get_active(),
            "strikethrough": self.btn_strike.get_active(),
            "color": self.text_color,
        }

    def _open_text_editor(self, x: float, y: float):
        self.text_pos = (x, y)
        self.is_editing_text = True
        self.text_buffer.set_text("")

        # Situar el panel arriba o abajo para no tapar el punto donde se escribe
        if y < self.screen_h * 0.5:
            self.text_editor_box.set_valign(Gtk.Align.END)
            self.text_editor_box.set_margin_top(0)
            self.text_editor_box.set_margin_bottom(104)
        else:
            self.text_editor_box.set_valign(Gtk.Align.START)
            self.text_editor_box.set_margin_bottom(0)
            self.text_editor_box.set_margin_top(24)

        self.text_editor_box.set_no_show_all(False)
        self.text_editor_box.show_all()
        self.text_view.grab_focus()
        self.canvas.queue_draw()

    def _commit_text_annotation(self):
        if not self.is_editing_text:
            return
        item = self._get_current_text_item()
        if item["text"].strip():
            self.annotations.append(item)
        self._cancel_text_editor()

    def _cancel_text_editor(self):
        self.is_editing_text = False
        self.text_buffer.set_text("")
        self.text_editor_box.hide()
        self.text_editor_box.set_no_show_all(True)
        self._set_crosshair_cursor()
        self.canvas.queue_draw()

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

        # Panel flotante para insertar y dar formato al texto
        self.text_editor_box = self._build_text_editor_panel()
        self.overlay.add_overlay(self.text_editor_box)

        # Etiqueta flotante integrada para mostrar la función al pasar el ratón
        self.hover_label = Gtk.Label()
        self.hover_label.get_style_context().add_class("hover-tooltip-pill")
        self.hover_label.set_halign(Gtk.Align.CENTER)
        self.hover_label.set_valign(Gtk.Align.END)
        self.hover_label.set_margin_bottom(104)
        self.hover_label.set_no_show_all(True)
        self.overlay.add_overlay(self.hover_label)

        # Barra de controles con iconos en posición FIJA (parte inferior centrada)
        self.fixed_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.fixed_bar.get_style_context().add_class("fixed-control-bar")
        self.fixed_bar.set_halign(Gtk.Align.CENTER)
        self.fixed_bar.set_valign(Gtk.Align.END)
        self.fixed_bar.set_margin_bottom(32)
        self.fixed_bar.set_no_show_all(True)
        self.fixed_bar.connect("hide", lambda *_: self.hover_label.hide())

        # Botón principal: Copiar al portapapeles
        btn_copy = self._make_icon_button(
            "copy", "Copiar al portapapeles (Ctrl+C)", self.copy_to_clipboard, "primary-action"
        )
        self.fixed_bar.pack_start(btn_copy, False, False, 0)

        # Botón: Fijar flotante en pantalla
        btn_pin = self._make_icon_button(
            "pin", "Fijar en pantalla", self.pin_capture
        )
        self.fixed_bar.pack_start(btn_pin, False, False, 0)

        # Botón: Guardar archivo
        btn_save = self._make_icon_button(
            "save", "Guardar captura (Ctrl+S)", self.save_to_file
        )
        self.fixed_bar.pack_start(btn_save, False, False, 0)

        self.fixed_bar.pack_start(
            Gtk.Separator(orientation=Gtk.Orientation.VERTICAL), False, False, 4
        )

        # Herramientas rápidas de anotación
        self.btn_arrow = self._make_icon_button(
            "arrow", "Dibujar flecha", lambda: self._set_tool("arrow")
        )
        self.fixed_bar.pack_start(self.btn_arrow, False, False, 0)

        self.btn_rect = self._make_icon_button(
            "rect", "Dibujar recuadro", lambda: self._set_tool("rect")
        )
        self.fixed_bar.pack_start(self.btn_rect, False, False, 0)

        self.btn_text = self._make_icon_button(
            "text", "Insertar texto", lambda: self._set_tool("text")
        )
        self.fixed_bar.pack_start(self.btn_text, False, False, 0)

        btn_undo = self._make_icon_button(
            "undo", "Deshacer anotación (Ctrl+Z)", self._undo_annotation
        )
        self.fixed_bar.pack_start(btn_undo, False, False, 0)

        self.fixed_bar.pack_start(
            Gtk.Separator(orientation=Gtk.Orientation.VERTICAL), False, False, 4
        )

        # Reiniciar selección
        btn_reset = self._make_icon_button(
            "reset", "Volver a seleccionar", self._reset_selection
        )
        self.fixed_bar.pack_start(btn_reset, False, False, 0)

        # Información de licencia libre (GPLv3)
        btn_about = self._make_icon_button(
            "info", "Acerca de y Licencia Libre (GPLv3)", self._show_about_dialog
        )
        self.fixed_bar.pack_start(btn_about, False, False, 0)

        # Cancelar
        btn_cancel = self._make_icon_button(
            "cancel", "Cancelar (Esc)", self.destroy, "cancel-action"
        )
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

            # Dibujar anotación geométrica en curso
            if self.is_annotating:
                self._draw_annotation(
                    cr,
                    {
                        "type": self.tool_mode,
                        "start": self.ann_start,
                        "end": self.ann_current,
                    },
                )

            # Vista previa del texto en edición + cursor de inserción
            if self.is_editing_text:
                tx, ty = self.text_pos
                cr.set_source_rgba(0.17, 0.49, 0.91, 0.95)
                cr.set_line_width(2.0)
                cr.move_to(tx, ty)
                cr.line_to(tx, ty + int(self.size_spin.get_value()) + 6)
                cr.stroke()
                self._draw_annotation(cr, self._get_current_text_item())

            cr.restore()

            # Borde limpio alrededor de la selección
            cr.set_source_rgba(0.21, 0.66, 0.33, 0.95)
            cr.set_line_width(2.0)
            cr.rectangle(x, y, w, h)
            cr.stroke()

        return False

    def _draw_annotation(self, cr: cairo.Context, item: dict):
        if item["type"] == "text":
            text = item.get("text", "")
            if not text.strip():
                return
            tx, ty = item["pos"]
            r, g, b, a = item.get("color", (0.92, 0.22, 0.22, 1.0))

            cr.save()
            cr.move_to(tx, ty)
            layout = PangoCairo.create_layout(cr)
            layout.set_text(text, -1)

            desc = Pango.FontDescription()
            desc.set_family(item.get("family", "Sans"))
            desc.set_size(int(item.get("size", 24) * Pango.SCALE))
            desc.set_weight(
                Pango.Weight.BOLD if item.get("bold") else Pango.Weight.NORMAL
            )
            desc.set_style(
                Pango.Style.ITALIC if item.get("italic") else Pango.Style.NORMAL
            )
            layout.set_font_description(desc)

            attrs = Pango.AttrList()
            if item.get("underline"):
                attrs.insert(Pango.attr_underline_new(Pango.Underline.SINGLE))
            if item.get("strikethrough"):
                attrs.insert(Pango.attr_strikethrough_new(True))
            layout.set_attributes(attrs)

            cr.set_source_rgba(r, g, b, a)
            PangoCairo.show_layout(cr, layout)
            cr.restore()
            return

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
            if self.is_editing_text:
                self._cancel_text_editor()
            else:
                self.destroy()
            return True

        if event.button != 1:
            return False

        if self.selection_done and self.tool_mode == "text":
            if self.is_editing_text:
                # Reubicar el punto de inserción si ya estaba escribiendo
                self.text_pos = (event.x, event.y)
                self.text_view.grab_focus()
                self.canvas.queue_draw()
            else:
                self._open_text_editor(event.x, event.y)
            return True

        if self.selection_done and self.tool_mode in ("arrow", "rect"):
            self.is_annotating = True
            self.ann_start = (event.x, event.y)
            self.ann_current = (event.x, event.y)
            return True

        # Iniciar nueva selección limpia
        if self.is_editing_text:
            self._cancel_text_editor()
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
        if self.is_editing_text and mode != "text":
            self._cancel_text_editor()
        self.tool_mode = mode
        for btn, name in (
            (self.btn_arrow, "arrow"),
            (self.btn_rect, "rect"),
            (self.btn_text, "text"),
        ):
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
        if self.is_editing_text:
            self._cancel_text_editor()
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
        if self.is_editing_text:
            self._commit_text_annotation()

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

    def _on_key_press(self, widget, event):
        keyval = event.keyval
        ctrl = bool(event.state & Gdk.ModifierType.CONTROL_MASK)

        if self.is_editing_text:
            if keyval == Gdk.KEY_Escape:
                self._cancel_text_editor()
                return True
            if ctrl and keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter):
                self._commit_text_annotation()
                return True
            return False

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
