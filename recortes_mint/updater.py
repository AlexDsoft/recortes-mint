# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Comunidad Software Libre
#
# Este programa es software libre: puedes redistribuirlo y/o modificarlo
# bajo los términos de la Licencia Pública General de GNU publicada por
# la Free Software Foundation, ya sea la versión 3 de la Licencia, o
# (a tu elección) cualquier versión posterior.

import json
import os
import re
import shutil
import subprocess
import tarfile
import tempfile
import threading
import urllib.request
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib

from recortes_mint import __app_name__, __version__

GITHUB_REPO = "AlexDsoft/recortes-mint"
LATEST_RELEASE_API = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
TAGS_API = f"https://api.github.com/repos/{GITHUB_REPO}/tags"


def _parse_version(version_str: str) -> tuple[int, ...]:
    nums = re.findall(r"\d+", version_str or "")
    return tuple(int(n) for n in nums) if nums else (0,)


def _fetch_json(url: str):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": f"RecortesMint/{__version__}",
            "Accept": "application/vnd.github+json",
        },
    )
    with urllib.request.urlopen(req, timeout=8) as resp:
        return json.loads(resp.read().decode("utf-8"))


class UpdateManager:
    """Comprueba e instala nuevas versiones desde GitHub."""

    def __init__(self):
        self._checking = False
        self._installing = False

    def check_for_updates(self, silent: bool = True):
        if self._checking or self._installing:
            return
        self._checking = True
        thread = threading.Thread(
            target=self._check_worker, args=(silent,), daemon=True
        )
        thread.start()

    def _check_worker(self, silent: bool):
        try:
            tag_name = ""
            deb_url = ""
            release_notes = ""

            try:
                data = _fetch_json(LATEST_RELEASE_API)
                tag_name = data.get("tag_name", "")
                release_notes = (data.get("body") or "").strip()
                for asset in data.get("assets", []):
                    name = asset.get("name", "")
                    if name.endswith(".deb"):
                        deb_url = asset.get("browser_download_url", "")
                        break
            except Exception:
                # Respaldo si aún no existe Release publicada pero sí etiqueta (tag)
                tags = _fetch_json(TAGS_API)
                if isinstance(tags, list) and tags:
                    tag_name = tags[0].get("name", "")

            if not tag_name:
                if not silent:
                    GLib.idle_add(
                        self._show_info,
                        "No se pudo comprobar",
                        "No se encontraron versiones publicadas en GitHub.",
                    )
                return

            remote_ver = _parse_version(tag_name)
            local_ver = _parse_version(__version__)

            if remote_ver > local_ver:
                GLib.idle_add(
                    self._prompt_update, tag_name, deb_url, release_notes
                )
            elif not silent:
                GLib.idle_add(
                    self._show_info,
                    "Recortes Mint está actualizado",
                    f"Ya tienes instalada la última versión disponible (v{__version__}).",
                )
        except Exception as exc:
            if not silent:
                GLib.idle_add(
                    self._show_info,
                    "Error al buscar actualizaciones",
                    f"No se pudo conectar con GitHub:\n{exc}",
                )
        finally:
            self._checking = False

    def _show_info(self, title: str, message: str):
        dialog = Gtk.MessageDialog(
            flags=0,
            message_type=Gtk.MessageType.INFO,
            buttons=Gtk.ButtonsType.OK,
            text=title,
        )
        dialog.format_secondary_text(message)
        dialog.set_keep_above(True)
        dialog.run()
        dialog.destroy()
        return False

    def _prompt_update(self, tag_name: str, deb_url: str, release_notes: str):
        dialog = Gtk.MessageDialog(
            flags=0,
            message_type=Gtk.MessageType.QUESTION,
            buttons=Gtk.ButtonsType.NONE,
            text=f"Nueva versión disponible: {__app_name__} {tag_name}",
        )
        detail = (
            f"Versión instalada: v{__version__}\n"
            f"Nueva versión: {tag_name}\n\n"
            "¿Quieres descargar e instalar la actualización ahora?"
        )
        if release_notes:
            detail += f"\n\nNovedades:\n{release_notes}"
        dialog.format_secondary_text(detail)
        dialog.add_button("Más tarde", Gtk.ResponseType.CANCEL)
        btn_install = dialog.add_button("Actualizar ahora", Gtk.ResponseType.OK)
        btn_install.get_style_context().add_class("suggested-action")
        dialog.set_keep_above(True)

        response = dialog.run()
        dialog.destroy()

        if response == Gtk.ResponseType.OK:
            self._start_install(tag_name, deb_url)
        return False

    def _start_install(self, tag_name: str, deb_url: str):
        if self._installing:
            return
        self._installing = True
        thread = threading.Thread(
            target=self._install_worker, args=(tag_name, deb_url), daemon=True
        )
        thread.start()

    def _install_worker(self, tag_name: str, deb_url: str):
        tmp_dir = tempfile.mkdtemp(prefix="recortes-mint-update-")
        try:
            deb_path = os.path.join(tmp_dir, "recortes-mint-update.deb")
            downloaded = False

            if deb_url:
                try:
                    req = urllib.request.Request(
                        deb_url, headers={"User-Agent": f"RecortesMint/{__version__}"}
                    )
                    with urllib.request.urlopen(req, timeout=25) as resp, open(
                        deb_path, "wb"
                    ) as out:
                        shutil.copyfileobj(resp, out)
                    downloaded = os.path.getsize(deb_path) > 1024
                except Exception:
                    downloaded = False

            if not downloaded:
                # Descargar código de la etiqueta y compilar el .deb localmente
                tar_url = f"https://github.com/{GITHUB_REPO}/archive/refs/tags/{tag_name}.tar.gz"
                tar_path = os.path.join(tmp_dir, "source.tar.gz")
                req = urllib.request.Request(
                    tar_url, headers={"User-Agent": f"RecortesMint/{__version__}"}
                )
                with urllib.request.urlopen(req, timeout=25) as resp, open(
                    tar_path, "wb"
                ) as out:
                    shutil.copyfileobj(resp, out)

                with tarfile.open(tar_path, "r:gz") as tf:
                    tf.extractall(tmp_dir)

                src_dir = None
                for entry in os.listdir(tmp_dir):
                    full = os.path.join(tmp_dir, entry)
                    if os.path.isdir(full) and os.path.exists(
                        os.path.join(full, "build-deb.sh")
                    ):
                        src_dir = full
                        break

                if not src_dir:
                    raise RuntimeError("No se encontró build-deb.sh en el paquete descargado.")

                subprocess.run(["bash", "./build-deb.sh"], cwd=src_dir, check=True)
                dist_dir = os.path.join(src_dir, "dist")
                debs = [f for f in os.listdir(dist_dir) if f.endswith(".deb")]
                if not debs:
                    raise RuntimeError("No se pudo generar el instalador .deb.")
                deb_path = os.path.join(dist_dir, debs[0])

            # Instalar el paquete con ventana gráfica de contraseña del sistema
            res = subprocess.run(["pkexec", "dpkg", "-i", deb_path])
            if res.returncode != 0:
                raise RuntimeError("La instalación fue cancelada o requiere permisos de administrador.")

            GLib.idle_add(self._restart_application)

        except Exception as exc:
            GLib.idle_add(
                self._show_info,
                "No se completó la actualización",
                str(exc),
            )
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)
            self._installing = False

    def _restart_application(self):
        executable = "/usr/bin/recortes-mint"
        if os.path.exists(executable):
            os.execv(executable, [executable])
        else:
            os.execv(os.sys.executable, [os.sys.executable, "-m", "recortes_mint.main"])
        return False
