#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Androtools GUI — Powered by Agdala 2026
Invítame a una taza de café: agdala.sv@gmail.com

Interfaz gráfica GTK3 para el toolkit de terminal androtools.sh.
Usa ADB/Fastboot portables incluidos en ./tools/platform-tools.
"""

import json
import os
import re
import subprocess
import threading
import urllib.request
from datetime import datetime
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib, Pango

BASE = Path(__file__).resolve().parent
SH = BASE / "androtools.sh"
ADB_DIR = BASE / "tools" / "platform-tools"
ADB = ADB_DIR / "adb"
FASTBOOT = ADB_DIR / "fastboot"
TOOLS_DIR = BASE / "tools"
EXTRAS = TOOLS_DIR / "extras"
UAD = EXTRAS / "uad-cli"
SCRCPY = EXTRAS / "scrcpy" / "scrcpy"
PYEXE = EXTRAS / "venv" / "bin" / "python"
JRE = EXTRAS / "jre" / "bin" / "java"
APKTOOL = EXTRAS / "apktool.jar"
JADX = EXTRAS / "jadx" / "bin" / "jadx"
NEO_APK = EXTRAS / "NeoBackup.apk"
SHIZUKU_APK = EXTRAS / "Shizuku.apk"
QUICKADB = EXTRAS / "QuickADB.AppImage"
QUARK_RULES = EXTRAS / "quark-rules" / "rules"
ANDROGUARD = EXTRAS / "venv" / "bin" / "androguard"
QUARK = EXTRAS / "venv" / "bin" / "quark"
ADB_STATUS = EXTRAS / "adb_status.py"
MAGISK_APK = TOOLS_DIR / "Magisk.apk"
TELEGRAM_URL = "https://t.me/Agdala10"
FIRMWARE_LINKS = {
    "Google Pixel": "https://developers.google.com/android/images",
    "Samsung": "https://frija.en.uptodown.com/windows",
    "Xiaomi": "https://xiaomifirmwareupdater.com/",
    "Motorola": "https://motorola-global-portal.custhelp.com/app/standalone/bootloader/recovery-images",
    "Huawei / Honor": "https://consumer.huawei.com/en/support/",
    "OnePlus": "https://www.oneplus.com/global/support/software-update",
    "OPPO / realme": "https://www.oppo.com/en/software-updates/",
}
# Tipos de sensor estándar de Android (android.hardware.Sensor TYPE_*).
SENSOR_TYPES = {
    1: "Acelerómetro", 2: "Magnetómetro", 3: "Orientación", 4: "Giroscopio",
    5: "Luz", 6: "Presión", 7: "Temperatura", 8: "Proximidad", 9: "Gravedad",
    10: "Aceleración lineal", 11: "Vector de rotación", 12: "Humedad relativa",
    13: "Temperatura ambiente", 14: "Magnetómetro sin calibrar",
    15: "Rotación de juego", 16: "Giroscopio sin calibrar",
    17: "Movimiento significativo", 18: "Detector de pasos", 19: "Contador de pasos",
    20: "Vector geomagnético", 21: "Frecuencia cardíaca", 22: "Pose 6DOF",
    23: "Detección estacionaria", 24: "Detección de movimiento", 25: "Latido",
    26: "Acelerómetro sin calibrar", 27: "Device attitude",
}
BACKUP_BASE = Path.home() / "android_backups"
EXCLUDE_FILE = BACKUP_BASE / "apps_exclude.txt"

RED = "#ff6b6b"
GREEN = "#4ade80"
YELLOW = "#fbbf24"
CYAN = "#38bdf8"
MUTED = "#94a3b8"

CSS = b"""
window { background-color: #0b0f14; color: #e6edf3; }
.headerbar { background-color: #111827; border-bottom: 1px solid #1f2937; }
.notebook header { background-color: #111827; }
notebook > header > tabs > tab { padding: 8px 14px; color: #cbd5e1; }
notebook > header > tabs > tab:checked { color: #38bdf8; font-weight: bold; }
button { background-color: #1f2937; color: #e6edf3; border-radius: 10px;
         padding: 9px 14px; border: 1px solid #334155; }
button:hover { background-color: #2563eb; border-color: #38bdf8; }
button:active { background-color: #1d4ed8; }
button.danger { background-color: #7f1d1d; border-color: #ef4444; }
button.danger:hover { background-color: #b91c1c; }
button.ok { background-color: #14532d; border-color: #22c55e; }
button.ok:hover { background-color: #166534; }
button.state-ok { background-color: #166534; border-color: #4ade80; color: #bbf7d0; }
button.state-ok:hover { background-color: #15803d; }
button.state-fail { background-color: #7f1d1d; border-color: #ef4444; color: #fecaca; }
button.state-fail:hover { background-color: #991b1b; }
button.tool-icon {
    min-width: 104px; min-height: 104px; padding: 10px 6px;
    border-radius: 18px; background-color: #111827;
    border: 2px solid #334155;
}
button.tool-icon:hover { background-color: #1e293b; border-color: #38bdf8; }
button.tool-icon.state-ok { background-color: #14532d; border-color: #4ade80; color: #bbf7d0; }
button.tool-icon.state-fail { background-color: #7f1d1d; border-color: #ef4444; color: #fecaca; }
label.tool-emoji { font-size: 28px; }
label.tool-name { font-size: 11px; font-weight: bold; color: #e6edf3; }
label.section-title { font-size: 15px; font-weight: bold; color: #38bdf8; }
entry, treeview, textview { background-color: #0f172a; color: #e6edf3; }
treeview { font-family: monospace; }
progress, progressbar { min-height: 18px; }
progressbar > trough > progress { background-color: #22c55e; border-radius: 6px; }
progressbar { color: #e6edf3; }
frame { border: 1px solid #1f2937; border-radius: 10px; }
label.title { font-size: 20px; font-weight: bold; color: #38bdf8; }
label.sub { color: #94a3b8; font-size: 11px; }
label.card { font-weight: bold; color: #e6edf3; }
"""


def adb(args, timeout=120):
    """Ejecuta el ADB portable y devuelve stdout+stderr."""
    if not ADB.exists():
        raise RuntimeError("ADB portable no instalado. Usa el botón 'Instalar ADB'.")
    cmd = [str(ADB)] + list(args)
    res = subprocess.run(
        cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, timeout=timeout, errors="replace"
    )
    return res.stdout


def fastboot(args, timeout=120):
    """Ejecuta el fastboot portable."""
    if not FASTBOOT.exists():
        raise RuntimeError("Fastboot portable no instalado. Usa 'Instalar ADB'.")
    cmd = [str(FASTBOOT)] + list(args)
    res = subprocess.run(
        cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, timeout=timeout, errors="replace"
    )
    return res.stdout


def shell_tool(args, timeout=300):
    """Llama al toolkit de terminal (mismo motor que la versión CLI)."""
    if not SH.exists():
        raise RuntimeError(f"No se encontró {SH}")
    res = subprocess.run(
        [str(SH)] + list(args), stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, text=True, timeout=timeout,
        errors="replace"
    )
    return res.stdout


def run_external(cmd, timeout=300, env=None):
    """Ejecuta un binario externo portable y devuelve stdout+stderr."""
    res = subprocess.run(
        list(cmd), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, timeout=timeout, errors="replace", env=env
    )
    return res.stdout


def load_bloatware():
    """Lee la lista BLOATWARE del script de terminal para no duplicarla."""
    if not SH.exists():
        return []
    txt = SH.read_text(errors="replace")
    m = re.search(r"BLOATWARE=\((.*?)\)\n", txt, re.S)
    return re.findall(r'"([^"]+)"', m.group(1)) if m else []


def read_exclusions():
    if not EXCLUDE_FILE.exists():
        return set()
    return {
        line.strip() for line in EXCLUDE_FILE.read_text(errors="replace").splitlines()
        if line.strip() and not line.strip().startswith("#")
    }


def write_exclusions(pkgs):
    BACKUP_BASE.mkdir(parents=True, exist_ok=True)
    EXCLUDE_FILE.write_text("\n".join(sorted(pkgs)) + "\n", encoding="utf-8")


class Androtools(Gtk.Window):
    def __init__(self):
        Gtk.Window.__init__(self, title="Androtools — Panel de control Android")
        self.set_default_size(1180, 780)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.set_border_width(0)

        self.model_label = Gtk.Label(label="")
        self.adb_label = Gtk.Label(label="ADB: —")
        self.quick_label = Gtk.Label(label="")
        self.conn_method = None
        self.busy = False
        self.detect_rows = []

        self._apply_theme()
        self._build_ui()
        self._check_tools()
        self.set_resizable(True)

    # ---------------- Estilo ----------------
    def _apply_theme(self):
        settings = Gtk.Settings.get_default()
        settings.set_property("gtk-application-prefer-dark-theme", True)
        # Botones nativos de la ventana: minimizar, maximizar y cerrar
        settings.set_property("gtk-decoration-layout", "minimize,maximize,close")
        provider = Gtk.CssProvider()
        provider.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

    # ---------------- UI ----------------
    def _build_ui(self):
        hb = Gtk.HeaderBar()
        hb.set_show_close_button(True)
        hb.set_title("Androtools")
        hb.set_subtitle(
            "Powered by Agdala 2026  •  Telegram: https://t.me/Agdala10"
        )
        self.set_titlebar(hb)

        # Prioridad: configuración/conexión a la izquierda, utilidades a la derecha.
        btn_wizard = Gtk.Button(label="Asistente")
        btn_wizard.set_tooltip_text("Asistente de primer uso: activar depuración USB")
        btn_wizard.connect("clicked", lambda w: self.show_wizard())
        hb.pack_start(btn_wizard)

        btn_status = Gtk.Button(label="Estado ADB")
        btn_status.connect("clicked", lambda w: self.run_state_task(w, self.task_tools_status))
        hb.pack_start(btn_status)

        btn_setup = Gtk.Button(label="Instalar ADB")
        btn_setup.get_style_context().add_class("ok")
        btn_setup.connect("clicked", lambda w: self.run_state_task(w, self.task_setup_tools))
        hb.pack_start(btn_setup)

        btn_telegram = Gtk.Button(label="📨 Telegram")
        btn_telegram.set_tooltip_text("Contactar por Telegram: https://t.me/Agdala10")
        btn_telegram.get_style_context().add_class("ok")
        btn_telegram.connect("clicked", lambda w: self.open_telegram())
        hb.pack_end(btn_telegram)

        self.btn_log = Gtk.Button(label="Mostrar log")
        self.btn_log.set_tooltip_text("Mostrar u ocultar la consola inferior")
        self.btn_log.connect("clicked", lambda w: self.toggle_log())
        hb.pack_end(self.btn_log)

        btn_open = Gtk.Button(label="📂 Backups")
        btn_open.set_tooltip_text("Abrir ~/android_backups")
        btn_open.connect("clicked", lambda w: self.open_backups())
        hb.pack_end(btn_open)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.add(root)

        hero = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=18)
        hero.set_border_width(18)
        title = Gtk.Label()
        title.set_markup(
            '<span foreground="#38bdf8" font_size="22" weight="bold">ANDROTOOLS</span>\n'
            '<span foreground="#94a3b8" size="small">'
            'Backup • Diagnóstico • Limpieza • Restauración</span>'
        )
        title.set_justify(Gtk.Justification.LEFT)
        title.set_line_wrap(True)
        hero.pack_start(title, True, True, 0)
        hero.pack_start(self.adb_label, False, False, 0)
        root.pack_start(hero, False, False, 0)

        self.notebook = Gtk.Notebook()
        self.notebook.set_tab_pos(Gtk.PositionType.TOP)
        root.pack_start(self.notebook, True, True, 0)

        self.notebook.append_page(self._page_inicio(), Gtk.Label(label="  Inicio  "))
        self.notebook.append_page(self._page_apps(), Gtk.Label(label="  Apps  "))
        self.notebook.append_page(self._page_bloat(), Gtk.Label(label="  Bloatware  "))
        self.notebook.append_page(self._page_sensores(), Gtk.Label(label="  Sensores  "))
        self.notebook.append_page(self._page_tools(), Gtk.Label(label="  Herramientas  "))
        self.notebook.append_page(self._page_root(), Gtk.Label(label="  Root / Avanzado  "))

        bottom = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        bottom.set_border_width(12)

        progbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self.progress = Gtk.ProgressBar()
        self.progress.set_show_text(True)
        self.progress.set_text("0%")
        self.progress.set_fraction(0.0)
        self.spinner = Gtk.Spinner()
        progbox.pack_start(self.progress, True, True, 0)
        progbox.pack_start(self.spinner, False, False, 0)
        progbox.set_no_show_all(True)
        progbox.hide()
        self.progress_box = progbox
        self.progress_timer = None
        bottom.pack_start(progbox, False, False, 0)

        self.log = Gtk.TextView()
        self.log.set_editable(False)
        self.log.set_wrap_mode(Gtk.WrapMode.WORD)
        self.log.set_monospace(True)
        self.logbuf = self.log.get_buffer()
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scroll.set_min_content_height(140)
        scroll.add(self.log)

        self.log_revealer = Gtk.Revealer()
        self.log_revealer.set_transition_type(Gtk.RevealerTransitionType.SLIDE_UP)
        self.log_revealer.set_reveal_child(False)
        self.log_revealer.add(scroll)
        bottom.pack_start(self.log_revealer, True, True, 0)

        self.status = Gtk.Statusbar()
        self.ctx = self.status.get_context_id("androtools")
        self.status.push(
            self.ctx,
            "Powered by Agdala 2026 • Telegram: https://t.me/Agdala10 "
            "• Café: agdala.sv@gmail.com"
        )
        bottom.pack_start(self.status, False, False, 0)

        root.pack_start(bottom, False, False, 0)

    def _icon_button(self, emoji, label, callback, cls=None, tooltip=None):
        """Botón cuadrado con esquinas redondeadas, icono emoji y texto."""
        b = Gtk.Button()
        b.set_size_request(104, 104)
        b.set_hexpand(False)
        b.set_vexpand(False)
        b.set_halign(Gtk.Align.CENTER)
        b.set_valign(Gtk.Align.CENTER)
        b.get_style_context().add_class("tool-icon")
        if cls:
            b.get_style_context().add_class(cls)

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        content.set_halign(Gtk.Align.CENTER)
        content.set_valign(Gtk.Align.CENTER)

        icon = Gtk.Label()
        icon.set_markup(f'<span size="28000">{GLib.markup_escape_text(emoji)}</span>')
        icon.get_style_context().add_class("tool-emoji")

        text = Gtk.Label(label=label)
        text.set_line_wrap(True)
        text.set_justify(Gtk.Justification.CENTER)
        text.get_style_context().add_class("tool-name")

        content.pack_start(icon, False, False, 0)
        content.pack_start(text, False, False, 0)
        b.add(content)

        if tooltip:
            b.set_tooltip_text(tooltip)
        b.connect("clicked", callback)
        return b

    def _page_inicio(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        box.set_border_width(18)

        grid = Gtk.Grid()
        grid.set_column_homogeneous(True)
        grid.set_row_homogeneous(True)
        grid.set_column_spacing(12)
        grid.set_row_spacing(12)

        items = [
            ("🔍", "DIAGNÓSTICO", lambda w: self.run_state_task(
                w, self.task_diagnostic, done=self.fill_diagnostic),
             "ok", "Modelo, batería, temperatura, carga, cámaras y sensores"),
            ("📷", "BACKUP MULTIMEDIA", lambda w: self.run_state_task(w, self.task_backup_media),
             None, "Fotos, vídeos, música y SMS"),
            ("💬", "BACKUP WHATSAPP", lambda w: self.backup_whatsapp_with_guide(w),
             None, "Guía previa + multimedia + copias cifradas + DB si hay root"),
            ("✈️", "BACKUP TELEGRAM", lambda w: self.run_state_task(w, self.task_backup_telegram),
             None, "Multimedia, telegram.ab y cache4.db si hay root"),
            ("📥", "REST. MULTIMEDIA", lambda w: self.run_state_task(w, self.task_restore_media),
             None, "Restaura el último backup multimedia"),
            ("📥", "REST. WHATSAPP", lambda w: self.run_state_task(w, self.task_restore_whatsapp),
             None, "Restaura el último backup de WhatsApp"),
            ("📥", "REST. TELEGRAM", lambda w: self.run_state_task(w, self.task_restore_telegram),
             None, "Restaura el último backup de Telegram"),
            ("📱", "GESTIÓN DE APPS", lambda w: (
                self.notebook.set_current_page(1),
                self.set_button_state(w, True, "Panel de apps abierto")
            ), "ok", "Abre el panel de apps del usuario"),
            ("📂", "VER BACKUPS", lambda w: (
                self.open_backups(),
                self.set_button_state(w, True, "Carpeta abierta")
            ), None, "Abre ~/android_backups"),
        ]
        for i, (emoji, label, cb, cls, tip) in enumerate(items):
            grid.attach(self._icon_button(emoji, label, cb, cls, tip),
                        i % 3, i // 3, 1, 1)

        box.pack_start(grid, False, False, 0)

        diag_frame = Gtk.Frame()
        diag_frame.set_label("Informe de diagnóstico (visible al pulsar DIAGNÓSTICO)")
        self.diag_label = Gtk.Label(label="Pulsa DIAGNÓSTICO para ver el informe del dispositivo.")
        self.diag_label.set_line_wrap(True)
        self.diag_label.set_xalign(0.0)
        self.diag_label.set_selectable(True)
        diag_scroll = Gtk.ScrolledWindow()
        diag_scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        diag_scroll.set_min_content_height(190)
        diag_scroll.add(self.diag_label)
        diag_frame.add(diag_scroll)
        box.pack_start(diag_frame, False, False, 0)
        box.pack_start(self._advanced_section(), False, False, 0)

        note = Gtk.Label()
        note.set_markup(
            '<span foreground="#94a3b8" size="small">'
            'Los backups se guardan en ~/android_backups con carpetas separadas '
            '(media_, whatsapp_, telegram_, apps_). Las herramientas avanzadas '
            'están en este mismo menú.</span>'
        )
        note.set_line_wrap(True)
        box.pack_start(note, False, False, 0)

        outer = Gtk.ScrolledWindow()
        outer.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        outer.add(box)
        return outer

    def _page_apps(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        box.set_border_width(18)

        title = Gtk.Label(label="Apps instaladas manualmente", name="title")
        title.get_style_context().add_class("title")
        box.pack_start(title, False, False, 0)

        toolbar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        b_list = Gtk.Button(label="Listar apps")
        b_list.connect("clicked", lambda w: self.run_state_task(
            w, self.task_list_apps, done=self.fill_apps))
        b_detect = Gtk.Button(label="Detectar malware / bloatware / ads")
        b_detect.get_style_context().add_class("ok")
        b_detect.connect("clicked", lambda w: self.run_state_task(
            w, self.task_detect_apps, done=self.fill_apps))
        b_all = Gtk.Button(label="Seleccionar todas")
        b_all.connect("clicked", lambda w: self.select_apps(True))
        b_none = Gtk.Button(label="Quitar selección")
        b_none.connect("clicked", lambda w: self.select_apps(False))
        b_backup = Gtk.Button(label="💾 Guardar APKs seleccionadas")
        b_backup.get_style_context().add_class("ok")
        b_backup.connect("clicked", lambda w: self.backup_selected_apps(w))
        b_restore = Gtk.Button(label="Restaurar APKs")
        b_restore.connect("clicked", lambda w: self.run_state_task(w, self.task_restore_apps))
        self.chk_exclude = Gtk.CheckButton(label="Marcar sospechosas como excluidas")
        for b in (b_list, b_detect, b_all, b_none, b_backup, b_restore):
            toolbar.pack_start(b, False, False, 0)
        toolbar.pack_end(self.chk_exclude, False, False, 0)
        box.pack_start(toolbar, False, False, 0)

        self.apps_count_label = Gtk.Label(label="Seleccionadas: 0 de 0")
        self.apps_count_label.set_xalign(0.0)
        box.pack_start(self.apps_count_label, False, False, 0)

        store = Gtk.ListStore(bool, str, str, str, str)
        self.apps_store = store
        tree = Gtk.TreeView(model=store)
        toggle = Gtk.CellRendererToggle()
        toggle.connect("toggled", self.on_app_toggled)
        tree.append_column(Gtk.TreeViewColumn("✓", toggle, active=0))
        for i, colname in enumerate(("Paquete", "Riesgo", "Motivo", "Estado"), start=1):
            col = Gtk.TreeViewColumn(colname, Gtk.CellRendererText(), text=i)
            col.set_resizable(True)
            col.set_min_width(140)
            tree.append_column(col)
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scroll.set_min_content_height(320)
        scroll.add(tree)
        box.pack_start(scroll, True, True, 0)

        info = Gtk.Label()
        info.set_markup(
            '<span foreground="#94a3b8" size="small">'
            'Marca la casilla de cada app antes de pulsar <b>Guardar APKs '
            'seleccionadas</b>. El detector es heurístico: ALTO/MEDIO se pueden '
            'excluir del backup. No sustituye a un antivirus con firmas.</span>'
        )
        info.set_line_wrap(True)
        box.pack_start(info, False, False, 0)
        return box

    def _page_bloat(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        box.set_border_width(18)
        title = Gtk.Label(label="Bloatware preinstalado")
        title.get_style_context().add_class("title")
        box.pack_start(title, False, False, 0)

        self.bloat_count_label = Gtk.Label(label="Nivel: sin analizar")
        self.bloat_count_label.set_xalign(0.0)
        self.bloat_count_label.set_line_wrap(True)
        box.pack_start(self.bloat_count_label, False, False, 0)

        toolbar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        b_list = Gtk.Button(label="Listar y medir nivel")
        b_list.get_style_context().add_class("ok")
        b_list.connect("clicked", lambda w: self.run_state_task(
            w, self.task_list_bloat, done=self.fill_bloat))
        b_all = Gtk.Button(label="Seleccionar instaladas")
        b_all.connect("clicked", lambda w: self.select_bloat(True))
        b_none = Gtk.Button(label="Quitar selección")
        b_none.connect("clicked", lambda w: self.select_bloat(False))
        b_remove = Gtk.Button(label="🗑 Eliminar seleccionadas")
        b_remove.get_style_context().add_class("danger")
        b_remove.connect("clicked", lambda w: self.remove_selected_bloat(w))
        toolbar.pack_start(b_list, False, False, 0)
        toolbar.pack_start(b_all, False, False, 0)
        toolbar.pack_start(b_none, False, False, 0)
        toolbar.pack_start(b_remove, False, False, 0)
        box.pack_start(toolbar, False, False, 0)

        self.bloat_store = Gtk.ListStore(bool, str, str, str)
        tree = Gtk.TreeView(model=self.bloat_store)
        toggle = Gtk.CellRendererToggle()
        toggle.connect("toggled", self.on_bloat_toggled)
        tree.append_column(Gtk.TreeViewColumn("✓", toggle, active=0))
        for i, colname in enumerate(("Paquete", "Estado", "Nivel / tipo"), start=1):
            col = Gtk.TreeViewColumn(colname, Gtk.CellRendererText(), text=i)
            col.set_resizable(True)
            col.set_min_width(160)
            tree.append_column(col)
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scroll.set_min_content_height(300)
        scroll.add(tree)
        box.pack_start(scroll, True, True, 0)

        warn = Gtk.Label()
        warn.set_markup(
            '<span foreground="#fbbf24">Marca solo lo que quieres eliminar y confirma. '
            'Quitar apps del sistema puede anular la garantía o romper funciones '
            'del fabricante.</span>'
        )
        warn.set_line_wrap(True)
        box.pack_start(warn, False, False, 0)
        return box

    def _page_sensores(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        box.set_border_width(18)
        title = Gtk.Label(label="Sensores y pantalla táctil")
        title.get_style_context().add_class("title")
        box.pack_start(title, False, False, 0)

        self.sensor_count_label = Gtk.Label(label="Lista: sin leer")
        self.sensor_count_label.set_xalign(0.0)
        self.sensor_count_label.set_line_wrap(True)
        box.pack_start(self.sensor_count_label, False, False, 0)

        toolbar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        b_check = Gtk.Button(label="Listar sensores y funciones")
        b_check.get_style_context().add_class("ok")
        b_check.connect("clicked", lambda w: self.run_state_task(
            w, self.task_sensors, False, done=self.fill_sensors))
        b_force = Gtk.Button(label="Forzar reinicio del framework")
        b_force.get_style_context().add_class("danger")
        b_force.connect("clicked", lambda w: self.run_state_task(
            w, self.task_sensors, True, done=self.fill_sensors))
        toolbar.pack_start(b_check, False, False, 0)
        toolbar.pack_start(b_force, False, False, 0)
        box.pack_start(toolbar, False, False, 0)

        self.sensor_store = Gtk.ListStore(str, str, str, str)
        tree = Gtk.TreeView(model=self.sensor_store)
        for i, colname in enumerate(("Sensor", "Tipo", "Fabricante", "Funciones")):
            col = Gtk.TreeViewColumn(colname, Gtk.CellRendererText(), text=i)
            col.set_resizable(True)
            col.set_min_width(140)
            tree.append_column(col)
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scroll.set_min_content_height(300)
        scroll.add(tree)
        box.pack_start(scroll, True, True, 0)

        note = Gtk.Label()
        note.set_markup(
            '<span foreground="#94a3b8" size="small">'
            'Funciones = capacidades que reporta el sensor (rango, consumo, '
            'despierta pantalla, continuo). Tras cambiar la pantalla, ADB no puede '
            'recalibrar el panel por sí solo; usa la app del fabricante si el tacto falla.'
            '</span>'
        )
        note.set_line_wrap(True)
        box.pack_start(note, False, False, 0)
        return box

    # ---------------- Herramientas avanzadas DENTRO del menú principal ----------------
    def _advanced_section(self):
        frame = Gtk.Frame()
        frame.set_label("Menú principal · herramientas avanzadas (portables)")

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        box.set_border_width(12)

        title = Gtk.Label(label="Herramientas avanzadas (portables)")
        title.get_style_context().add_class("section-title")
        title.set_xalign(0.0)
        box.pack_start(title, False, False, 0)

        grid = Gtk.Grid()
        grid.set_column_homogeneous(True)
        grid.set_row_homogeneous(True)
        grid.set_column_spacing(10)
        grid.set_row_spacing(10)

        tools = [
            ("📦", "UAD listar", lambda w: self.run_state_task(
                w, self.task_uad_list, done=self.show_tools_text), "ok",
             "Lista paquetes con la base comunitaria UAD-ng"),
            ("🔄", "UAD update", lambda w: self.run_state_task(
                w, self.task_uad_update, done=self.show_tools_text), None,
             "Actualiza las listas de UAD-ng"),
            ("🖥️", "Ver pantalla", lambda w: self.run_state_task(w, self.task_scrcpy),
             "ok", "scrcpy: mira y controla el teléfono"),
            ("🔬", "Analizar APK", lambda w: self.choose_apk(
                w, self.task_analyze_apk, ".apk"), "ok",
             "Androguard + Quark-Engine"),
            ("💾", "Neo Backup", lambda w: self.run_state_task(
                w, self.task_install_extra_apk, NEO_APK), None,
             "Instala Neo Backup en el teléfono"),
            ("🔐", "Shizuku", lambda w: self.run_state_task(
                w, self.task_install_extra_apk, SHIZUKU_APK), None,
             "Instala Shizuku en el teléfono"),
            ("🧩", "apktool", lambda w: self.choose_apk(
                w, self.task_apktool, ".apk"), None,
             "Decodifica recursos y manifiesto"),
            ("🧠", "jadx", lambda w: self.choose_apk(
                w, self.task_jadx, ".apk"), None,
             "Descompila el APK a código Java"),
            ("⚡", "adbutils", lambda w: self.run_state_task(
                w, self.task_adbutils, done=self.show_tools_text), None,
             "Estado avanzado del dispositivo"),
            ("🚀", "QuickADB", lambda w: self.run_state_task(w, self.task_quickadb),
             None, "Abre la GUI independiente de ADB/Fastboot"),
        ]
        for i, (emoji, label, cb, cls, tip) in enumerate(tools):
            grid.attach(self._icon_button(emoji, label, cb, cls, tip),
                        i % 5, i // 5, 1, 1)
        box.pack_start(grid, False, False, 0)

        results = Gtk.Frame()
        results.set_label("Resultado de herramientas")
        self.tools_buf = Gtk.TextBuffer()
        view = Gtk.TextView(buffer=self.tools_buf)
        view.set_editable(False)
        view.set_wrap_mode(Gtk.WrapMode.WORD)
        view.set_monospace(True)
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scroll.set_min_content_height(150)
        scroll.add(view)
        results.add(scroll)
        box.pack_start(results, True, True, 0)

        note = Gtk.Label(label=(
            "Copias portables en tools/extras · JRE incluido · "
            "salidas en ~/android_backups/decode y /decompile"
        ))
        note.get_style_context().add_class("sub")
        note.set_line_wrap(True)
        box.pack_start(note, False, False, 0)

        frame.add(box)
        return frame

    def _page_root(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        box.set_border_width(18)

        title = Gtk.Label(label="Root / permisos avanzados")
        title.get_style_context().add_class("title")
        box.pack_start(title, False, False, 0)

        self.root_status_label = Gtk.Label(label="Estado: sin verificar")
        self.root_status_label.set_line_wrap(True)
        self.root_status_label.set_selectable(True)
        box.pack_start(self.root_status_label, False, False, 0)

        toolbar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        b_su = Gtk.Button(label="Probar root (su)")
        b_su.connect("clicked", lambda w: self.run_state_task(
            w, self.task_check_root, done=self.fill_root_status))
        b_adbroot = Gtk.Button(label="Activar adb root (superficial)")
        b_adbroot.connect("clicked", lambda w: self.run_state_task(
            w, self.task_adb_root, done=self.fill_root_status))
        b_wa = Gtk.Button(label="Backup WhatsApp completo")
        b_wa.get_style_context().add_class("ok")
        b_wa.connect("clicked", lambda w: self.run_state_task(w, self.task_backup_whatsapp_root))
        b_bloat = Gtk.Button(label="Eliminar bloatware con root")
        b_bloat.get_style_context().add_class("danger")
        b_bloat.connect("clicked", lambda w: self.run_state_task(w, self.task_remove_bloat_root))
        for b in (b_su, b_adbroot, b_wa, b_bloat):
            toolbar.pack_start(b, False, False, 0)
        box.pack_start(toolbar, False, False, 0)

        frame = Gtk.Frame()
        frame.set_label("Permisos avanzados por paquete")
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        inner.set_border_width(12)

        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.entry_pkg = Gtk.Entry()
        self.entry_pkg.set_placeholder_text("com.paquete.app")
        self.entry_pkg.set_hexpand(True)
        self.entry_perm = Gtk.Entry()
        self.entry_perm.set_placeholder_text("android.permission.READ_SMS")
        self.entry_perm.set_hexpand(True)
        row.pack_start(self.entry_pkg, True, True, 0)
        row.pack_start(self.entry_perm, True, True, 0)
        inner.pack_start(row, False, False, 0)

        actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        b_grant = Gtk.Button(label="Conceder (root)")
        b_grant.get_style_context().add_class("ok")
        b_grant.connect("clicked", lambda w: self.run_state_task(w, self.task_grant_permission))
        b_revoke = Gtk.Button(label="Revocar (root)")
        b_revoke.get_style_context().add_class("danger")
        b_revoke.connect("clicked", lambda w: self.run_state_task(w, self.task_revoke_permission))
        actions.pack_start(b_grant, False, False, 0)
        actions.pack_start(b_revoke, False, False, 0)
        inner.pack_start(actions, False, False, 0)

        hint = Gtk.Label()
        hint.set_markup(
            '<span foreground="#94a3b8" size="small">'
            'Requiere root real (su) o adb root activo. Solo concede permisos que '
            'la app ya declara en su manifiesto.</span>'
        )
        hint.set_line_wrap(True)
        inner.pack_start(hint, False, False, 0)
        frame.add(inner)
        box.pack_start(frame, False, False, 0)

        magisk_frame = Gtk.Frame()
        magisk_frame.set_label("Magisk / bootloader (sem automático)")
        magisk_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        magisk_box.set_border_width(12)

        magisk_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        b_bl = Gtk.Button(label="Reiniciar a bootloader")
        b_bl.connect("clicked", lambda w: self.run_state_task(w, self.task_reboot_bootloader))
        b_state = Gtk.Button(label="Estado bootloader")
        b_state.connect("clicked", lambda w: self.run_state_task(w, self.task_bootloader_state))
        b_dl = Gtk.Button(label="Descargar Magisk")
        b_dl.get_style_context().add_class("ok")
        b_dl.connect("clicked", lambda w: self.run_state_task(w, self.task_download_magisk))
        b_fw = Gtk.Button(label="Guía firmware por marca")
        b_fw.connect("clicked", lambda w: (
            self.show_firmware_guide(),
            self.set_button_state(w, True, "Guía abierta")
        ))
        b_apk = Gtk.Button(label="Instalar Magisk APK")
        b_apk.connect("clicked", lambda w: self.install_magisk_apk(w))
        b_boot = Gtk.Button(label="Flashear boot parcheado")
        b_boot.get_style_context().add_class("danger")
        b_boot.connect("clicked", lambda w: self.flash_patched_boot(w))
        for b in (b_bl, b_state, b_dl, b_fw, b_apk, b_boot):
            magisk_bar.pack_start(b, False, False, 0)
        magisk_box.pack_start(magisk_bar, False, False, 0)

        self.bootloader_label = Gtk.Label(label="Bootloader: sin consultar")
        self.bootloader_label.set_line_wrap(True)
        self.bootloader_label.set_selectable(True)
        magisk_box.pack_start(self.bootloader_label, False, False, 0)

        magisk_hint = Gtk.Label()
        magisk_hint.set_markup(
            '<span foreground="#94a3b8" size="small">'
            'El root no es universal: depende del modelo, versión y bootloader. '
            'Magisk requiere desbloquear el bootloader (borra el teléfono), '
            'obtener el boot.img exacto de tu firmware, parchearlo con la app '
            'Magisk y flashearlo. Androtools guía y ejecuta los pasos, pero no '
            'puede inventar un boot.img válido ni garantizar el resultado.'
            '</span>'
        )
        magisk_hint.set_line_wrap(True)
        magisk_box.pack_start(magisk_hint, False, False, 0)
        magisk_frame.add(magisk_box)
        box.pack_start(magisk_frame, False, False, 0)

        warn = Gtk.Label()
        warn.set_markup(
            '<span foreground="#fbbf24">Con root puedes modificar el sistema. '
            'Úsalo bajo tu responsabilidad; puede anular la garantía.</span>'
        )
        warn.set_line_wrap(True)
        box.pack_start(warn, False, False, 0)
        return box

    def _page_tools(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        box.set_border_width(18)
        title = Gtk.Label(label="Herramientas portables")
        title.get_style_context().add_class("title")
        box.pack_start(title, False, False, 0)

        path = Gtk.Label()
        path.set_markup(f'<span foreground="#38bdf8">{ADB_DIR}</span>')
        path.set_selectable(True)
        box.pack_start(path, False, False, 0)

        toolbar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        b_status = Gtk.Button(label="Ver estado")
        b_status.connect("clicked", lambda w: self.run_state_task(w, self.task_tools_status))
        b_setup = Gtk.Button(label="Instalar / actualizar ADB")
        b_setup.get_style_context().add_class("ok")
        b_setup.connect("clicked", lambda w: self.run_state_task(w, self.task_setup_tools))
        b_excl = Gtk.Button(label="Ver exclusiones")
        b_excl.connect("clicked", lambda w: self.run_state_task(w, self.task_show_exclusions))
        for b in (b_status, b_setup, b_excl):
            toolbar.pack_start(b, False, False, 0)
        box.pack_start(toolbar, False, False, 0)

        wifi_frame = Gtk.Frame()
        wifi_frame.set_label("Depuración por WiFi")
        wifi_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        wifi_box.set_border_width(12)

        wifi_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        b_wifi_enable = Gtk.Button(label="Activar por USB")
        b_wifi_enable.get_style_context().add_class("ok")
        b_wifi_enable.connect("clicked", lambda w: self.run_state_task(w, self.task_wifi_enable))
        b_wifi_status = Gtk.Button(label="Estado")
        b_wifi_status.connect("clicked", lambda w: self.run_state_task(w, self.task_wifi_status))
        b_wifi_off = Gtk.Button(label="Desconectar")
        b_wifi_off.get_style_context().add_class("danger")
        b_wifi_off.connect("clicked", lambda w: self.run_state_task(w, self.task_wifi_disconnect))
        for b in (b_wifi_enable, b_wifi_status, b_wifi_off):
            wifi_bar.pack_start(b, False, False, 0)
        wifi_box.pack_start(wifi_bar, False, False, 0)

        self.wifi_label = Gtk.Label(label="WiFi ADB: sin verificar")
        self.wifi_label.set_line_wrap(True)
        self.wifi_label.set_selectable(True)
        wifi_box.pack_start(self.wifi_label, False, False, 0)

        row1 = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.entry_wifi_ip = Gtk.Entry()
        self.entry_wifi_ip.set_placeholder_text("192.168.1.25")
        self.entry_wifi_port = Gtk.Entry()
        self.entry_wifi_port.set_text("5555")
        self.entry_wifi_port.set_width_chars(6)
        b_wifi_connect = Gtk.Button(label="Conectar IP:Puerto")
        b_wifi_connect.connect("clicked", lambda w: self.run_state_task(w, self.task_wifi_connect))
        row1.pack_start(self.entry_wifi_ip, True, True, 0)
        row1.pack_start(self.entry_wifi_port, False, False, 0)
        row1.pack_start(b_wifi_connect, False, False, 0)
        wifi_box.pack_start(row1, False, False, 0)

        row2 = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.entry_pair_port = Gtk.Entry()
        self.entry_pair_port.set_placeholder_text("Puerto vinculación")
        self.entry_pair_port.set_width_chars(10)
        self.entry_pair_code = Gtk.Entry()
        self.entry_pair_code.set_placeholder_text("Código de 6 dígitos")
        self.entry_pair_code.set_width_chars(12)
        b_pair = Gtk.Button(label="Vincular Android 11+")
        b_pair.connect("clicked", lambda w: self.run_state_task(w, self.task_wifi_pair))
        b_pair_wizard = Gtk.Button(label="Asistente vinculación")
        b_pair_wizard.get_style_context().add_class("ok")
        b_pair_wizard.connect("clicked", lambda w: self.wifi_pairing_assistant(w))
        row2.pack_start(self.entry_pair_port, False, False, 0)
        row2.pack_start(self.entry_pair_code, False, False, 0)
        row2.pack_start(b_pair, False, False, 0)
        row2.pack_start(b_pair_wizard, False, False, 0)
        wifi_box.pack_start(row2, False, False, 0)

        hint = Gtk.Label()
        hint.set_markup(
            '<span foreground="#94a3b8" size="small">'
            'Activar por USB usa `adb tcpip 5555` y detecta la IP de wlan0. '
            'Android 11+ también permite Vincular con código desde '
            'Opciones de desarrollador → Depuración inalámbrica.</span>'
        )
        hint.set_line_wrap(True)
        wifi_box.pack_start(hint, False, False, 0)
        wifi_frame.add(wifi_box)
        box.pack_start(wifi_frame, False, False, 0)

        brand = Gtk.Label()
        brand.set_markup(
            '<span foreground="#fbbf24" weight="bold">Powered by Agdala 2026</span>\n'
            '<span foreground="#94a3b8">Invítame a una taza de café: '
            'agdala.sv@gmail.com</span>\n'
            '<span foreground="#38bdf8" weight="bold">Telegram: '
            'https://t.me/Agdala10</span>'
        )
        brand.set_line_wrap(True)
        box.pack_start(brand, False, False, 0)
        return box

    # ---------------- Motor de tareas ----------------
    # ---------------- Feedback visual de botones ----------------
    def set_button_state(self, button, ok, tooltip=None):
        """Colorea el botón de verde (éxito) o rojo (fallo)."""
        ctx = button.get_style_context()
        for cls in ("state-ok", "state-fail"):
            if ctx.has_class(cls):
                ctx.remove_class(cls)
        ctx.add_class("state-ok" if ok else "state-fail")
        if tooltip:
            button.set_tooltip_text(tooltip)

    @staticmethod
    def _as_result(data):
        """Normaliza el resultado de una tarea a (ok, texto)."""
        if isinstance(data, tuple) and len(data) == 2 and isinstance(data[0], bool):
            return data[0], data[1]
        if isinstance(data, dict):
            ok = bool(data.get("ok") or data.get("su") or data.get("mode"))
            return ok, data.get("text", str(data))
        text = str(data)
        lower = text.lower()
        malos = (
            "error", "failed", "failure", "fallid", "unable", "no hay root",
            "no se pudo", "sin dispositivo", "no detect", "cancelado", "falta"
        )
        return not any(m in lower for m in malos), text

    def run_state_task(self, button, fn, *args, done=None):
        """Ejecuta una tarea, muestra la barra verde y colorea el botón."""
        def target():
            try:
                return fn(*args)
            except Exception as exc:
                return False, f"ERROR: {exc}"

        def cb(data):
            ok, text = self._as_result(data)
            self.set_button_state(button, ok, "Resultado: OK" if ok else "Resultado: falló")
            if isinstance(text, str) and text.strip():
                self.append_log(text)
                resumen = re.sub(r"\x1b\[[0-9;]*m", "", text).strip().splitlines()
                resumen = (resumen[0] if resumen else "")[:90]
                self.status.push(
                    self.ctx,
                    ("OK" if ok else "FALLÓ") + (" · " + resumen if resumen else "")
                )
            if done:
                done(data)

        self.run_task(target, cb)

    def run_task(self, fn, done=None, *args):
        if self.busy:
            self.status.push(self.ctx, "Ya hay una tarea en curso…")
            return

        def target():
            try:
                data = fn(*args)
            except Exception as exc:
                data = f"ERROR: {exc}"
            GLib.idle_add(self._task_done, done, data)

        self.busy = True
        self.spinner.start()
        self._start_progress()
        self.status.push(self.ctx, "Trabajando…")
        threading.Thread(target=target, daemon=True).start()

    def _start_progress(self):
        if self.progress_timer:
            GLib.source_remove(self.progress_timer)
        self.progress_box.show_all()
        self.progress.set_fraction(0.0)
        self.progress.set_text("0%")
        self.progress_timer = GLib.timeout_add(110, self._animate_progress)

    def _animate_progress(self):
        if not self.busy:
            return False
        frac = self.progress.get_fraction()
        if frac < 0.90:
            frac = min(0.90, frac + 0.018)
            self.progress.set_fraction(frac)
            self.progress.set_text(f"{int(frac * 100)}%")
        return True

    def _task_done(self, done, data):
        self.busy = False
        self.spinner.stop()
        if self.progress_timer:
            GLib.source_remove(self.progress_timer)
            self.progress_timer = None
        self.progress.set_fraction(1.0)
        self.progress.set_text("100%")
        self.status.push(self.ctx, "Listo • Powered by Agdala 2026")
        GLib.timeout_add(500, self._hide_progress)
        if done:
            done(data)
        if isinstance(data, str) and data.strip():
            self.append_log(data)

    def _hide_progress(self):
        if not self.busy:
            self.progress_box.hide()
        return False

    def toggle_log(self):
        visible = not self.log_revealer.get_reveal_child()
        self.log_revealer.set_reveal_child(visible)
        self.btn_log.set_label("Ocultar log" if visible else "Mostrar log")

    def show_message(self, text, title="Androtools"):
        dialog = Gtk.MessageDialog(
            parent=self,
            flags=Gtk.DialogFlags.MODAL,
            type=Gtk.MessageType.INFO,
            buttons=Gtk.ButtonsType.OK,
            message_format=title,
        )
        dialog.set_title(title)
        dialog.format_secondary_text(text)
        dialog.run()
        dialog.destroy()

    def append_log(self, text):
        end = self.logbuf.get_end_iter()
        stamp = datetime.now().strftime("%H:%M:%S")
        self.logbuf.insert(end, f"[{stamp}] {text.rstrip()}\n")
        self.log.scroll_to_iter(self.logbuf.get_end_iter(), 0.0, False, 0.0, 0.0)

    def report(self, fraction, text=""):
        GLib.idle_add(self._set_progress, fraction, text)

    def _set_progress(self, fraction, text):
        self.progress.set_fraction(max(0.0, min(1.0, fraction)))
        if text:
            self.progress.set_text(text)

    def _check_tools(self):
        if ADB.exists():
            self.append_log(f"ADB portable listo: {ADB}")
        else:
            self.append_log("ADB portable NO instalado. Pulsa 'Instalar ADB'.")
            self.adb_label.set_markup(
                f'<span foreground="{RED}" weight="bold">ADB: falta</span>'
            )

    def refresh_adb_label(self):
        """Pone 'ADB: OK' en verde si hay dispositivo, indicando el método:
        Cable (USB) o WiFi (inalámbrica). Se llama periódicamente sin bloquear."""
        if not ADB.exists():
            GLib.idle_add(self.adb_label.set_markup,
                          f'<span foreground="{RED}" weight="bold">ADB: falta</span>')
            return True

        def target():
            method = None
            try:
                out = adb(["devices"], timeout=8)
                for line in out.splitlines():
                    if not re.match(r"^\S+\s+device$", line.strip()):
                        continue
                    serial = line.split()[0]
                    # WiFi: IP:puerto (o IPv6:puerto). Cable: número de serie.
                    method = "WiFi" if (":" in serial and
                                        re.match(r"^[\d.]+:\d+$", serial)) else "Cable (USB)"
                    break
                if method:
                    GLib.idle_add(self.adb_label.set_markup,
                                  f'<span foreground="{GREEN}" weight="bold">'
                                  f'ADB: OK · {method}</span>')
                    self.conn_method = method
                else:
                    GLib.idle_add(self.adb_label.set_markup,
                                  f'<span foreground="{YELLOW}" weight="bold">'
                                  'ADB: sin dispositivo · elige método en Asistente</span>')
            except Exception:
                GLib.idle_add(self.adb_label.set_markup,
                              f'<span foreground="{YELLOW}" weight="bold">'
                              'ADB: sin dispositivo · elige método en Asistente</span>')

        threading.Thread(target=target, daemon=True).start()
        return True  # mantener el sondeo periódico

    # ---------------- Asistente de primer uso ----------------
    def _choose_debug_method(self):
        """Pregunta si la depuración será por cable o por WiFi."""
        dialog = Gtk.Dialog(
            title="Androtools — Método de depuración",
            parent=self,
            flags=Gtk.DialogFlags.MODAL,
        )
        dialog.set_default_size(620, 400)
        dialog.add_button("Cancelar", Gtk.ResponseType.CANCEL)
        ok = dialog.add_button("Continuar", Gtk.ResponseType.OK)
        ok.get_style_context().add_class("ok")

        info = Gtk.Label()
        info.set_markup(
            '<span foreground="#38bdf8" font_size="16" weight="bold">'
            '¿Cómo vas a conectar el teléfono?</span>\n\n'
            'Elige el método y Androtools seguirá los pasos correspondientes.'
        )
        info.set_line_wrap(True)

        rb_usb = Gtk.RadioButton.new_with_label_from_widget(
            None, "Cable USB (depuración USB clásica)")
        rb_wifi = Gtk.RadioButton.new_with_label_from_widget(
            rb_usb, "WiFi (depuración inalámbrica)")
        if self.conn_method and "WiFi" in self.conn_method:
            rb_wifi.set_active(True)

        content = dialog.get_content_area()
        content.set_border_width(22)
        content.set_spacing(12)
        content.pack_start(info, False, False, 0)
        content.pack_start(rb_usb, False, False, 0)
        content.pack_start(rb_wifi, False, False, 0)
        dialog.show_all()
        response = dialog.run()
        chosen = "wifi" if rb_wifi.get_active() else "usb"
        dialog.destroy()
        return chosen if response == Gtk.ResponseType.OK else None

    def show_wizard(self, on_complete=None):
        """Pregunta el método (cable o WiFi) y guía los pasos según él."""
        method = self._choose_debug_method()
        if not method:
            self.append_log("Asistente cancelado: no se eligió método.")
            if on_complete:
                on_complete()
            return

        is_wifi = method == "wifi"
        self.conn_method = "WiFi" if is_wifi else "Cable (USB)"
        self.append_log(f"Asistente: método elegido = {self.conn_method}")

        dev_step = (
            "1. Opciones de desarrollador", Gtk.AssistantPageType.CONTENT,
            '<b>1.</b> Abre <b>Ajustes</b> en el teléfono.\n'
            '<b>2.</b> Entra en <b>Acerca del teléfono</b>.\n'
            '<b>3.</b> Pulsa 7 veces <b>Número de compilación</b>.\n'
            '<b>4.</b> Aparecerá el mensaje «Ya eres desarrollador».'
        )

        if is_wifi:
            steps = [
                ("Bienvenido — WiFi", Gtk.AssistantPageType.INTRO,
                 '<span foreground="#38bdf8" font_size="17" weight="bold">'
                 'Depuración inalámbrica (WiFi)</span>\n\n'
                 'Este asistente te guía para activar la depuración por WiFi. '
                 'Necesitas el teléfono y la PC en la <b>misma red</b>.'),
                dev_step,
                ("2. Activar depuración inalámbrica", Gtk.AssistantPageType.CONTENT,
                 '<b>1.</b> Entra en <b>Opciones de desarrollador</b>.\n'
                 '<b>2.</b> Activa <b>Depuración inalámbrica</b>.\n'
                 '<b>3.</b> Comprueba que la PC y el teléfono estén en el '
                 '<b>mismo WiFi</b> y que el teléfono esté despierto.'),
                ("3. Vincular con código (Android 11+)", Gtk.AssistantPageType.CONTENT,
                 '<b>1.</b> Pulsa <b>Vincular dispositivo con código</b>.\n'
                 '<b>2.</b> Anota la <b>IP</b>, el <b>puerto de vinculación</b> y '
                 'el <b>código de 6 dígitos</b>.\n'
                 '<b>3.</b> Sin cerrar esa pantalla, vuelve atrás y copia el '
                 '<b>puerto de conexión</b> (suele ser distinto).\n'
                 '<b>4.</b> En Androtools abre <b>Herramientas → Asistente '
                 'vinculación</b> y llena los cuatro campos.'),
                ("4. Alternativa por cable", Gtk.AssistantPageType.CONTENT,
                 'Si tu Android no muestra «Vincular con código»:\n'
                 '<b>1.</b> Conecta el teléfono por cable USB.\n'
                 '<b>2.</b> En Androtools, pestaña <b>Herramientas</b>, pulsa '
                 '<b>Activar por USB</b>.\n'
                 '<b>3.</b> Se ejecuta <b>adb tcpip 5555</b>, se detecta la IP '
                 'y se conecta por WiFi. Luego puedes quitar el cable.'),
                ("5. Probar conexión", Gtk.AssistantPageType.CONFIRM,
                 'Pulsa <b>Probar conexión</b> para verificar. Si usas Android 11+, '
                 'abre también el <b>Asistente vinculación</b>.\n\n'
                 'Cuando termines, cierra este asistente y usa el panel principal.'),
            ]
        else:
            steps = [
                ("Bienvenido — Cable USB", Gtk.AssistantPageType.INTRO,
                 '<span foreground="#38bdf8" font_size="17" weight="bold">'
                 'Depuración por cable USB</span>\n\n'
                 'Este asistente te guía para activar el modo desarrollador y '
                 'la depuración USB. Necesitas el teléfono y un cable de datos.'),
                dev_step,
                ("2. Depuración USB", Gtk.AssistantPageType.CONTENT,
                 '<b>1.</b> Vuelve a Ajustes.\n'
                 '<b>2.</b> Entra en <b>Opciones de desarrollador</b>.\n'
                 '<b>3.</b> Activa <b>Depuración USB</b>.\n'
                 '<b>4.</b> Si aparece una advertencia, confirma con Aceptar.'),
                ("3. Conectar el cable", Gtk.AssistantPageType.CONTENT,
                 '<b>1.</b> Conecta el teléfono a la PC con cable de <b>datos</b>.\n'
                 '<b>2.</b> En el teléfono aparecerá «Permitir depuración USB».\n'
                 '<b>3.</b> Marca «Confiar en este equipo» y pulsa <b>Aceptar</b>.\n\n'
                 '<span foreground="#94a3b8">Si no aparece el diálogo, cambia el '
                 'cable o el puerto USB.</span>'),
                ("4. Probar conexión", Gtk.AssistantPageType.CONFIRM,
                 'Pulsa el botón para comprobar que Androtools ve el dispositivo.\n\n'
                 'Cuando todo esté listo, cierra este asistente y usa el panel '
                 'principal.'),
            ]

        assistant = Gtk.Assistant()
        assistant.set_title(f"Androtools — Asistente ({self.conn_method})")
        assistant.set_default_size(720, 540)
        assistant.set_transient_for(self)
        assistant.set_modal(True)

        pages = []
        for title, ptype, markup in steps:
            page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
            page.set_border_width(24)
            label = Gtk.Label()
            label.set_markup(markup)
            label.set_line_wrap(True)
            label.set_justify(Gtk.Justification.LEFT)
            label.set_selectable(True)
            page.pack_start(label, True, True, 0)
            assistant.append_page(page)
            assistant.set_page_title(page, title)
            assistant.set_page_type(page, ptype)
            assistant.set_page_complete(page, True)
            pages.append(page)

        last = pages[-1]
        test_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        b_test = Gtk.Button(label="Probar conexión")
        b_test.get_style_context().add_class("ok")
        b_test.connect("clicked", lambda b: self._wizard_test(b, method))
        self.wizard_test_label = Gtk.Label(label="Estado: sin probar")
        self.wizard_test_label.set_line_wrap(True)
        test_box.pack_start(b_test, False, False, 0)
        if is_wifi:
            b_pair = Gtk.Button(label="Asistente vinculación")
            b_pair.connect("clicked", lambda b: self.wifi_pairing_assistant())
            test_box.pack_start(b_pair, False, False, 0)
        test_box.pack_start(self.wizard_test_label, True, True, 0)
        last.pack_start(test_box, False, False, 0)

        assistant.on_complete = on_complete
        assistant.wizard_done = False
        assistant.connect("apply", self._wizard_apply)
        assistant.connect("cancel", lambda a: (setattr(a, "wizard_done", True), a.destroy()))
        assistant.connect("destroy", lambda a: (self._wizard_cleanup(pages), self._wizard_finish(a)))
        assistant.show_all()

    def _wizard_test(self, button, method="usb"):
        self.wizard_test_label.set_label("Estado: comprobando…")

        def target():
            try:
                out = adb(["devices"], timeout=20)
                lines = [
                    l.strip() for l in out.splitlines()
                    if l.strip() and not l.startswith("List of devices")
                ]
                ok = any(re.match(r"^\S+\s+device$", l) for l in lines)
                hint = (
                    "Revisa el cable, el permiso RSA y la depuración USB."
                    if method == "usb" else
                    "Revisa que ambos estén en el mismo WiFi, el código de "
                    "vinculación y el puerto de conexión (no el de vinculación)."
                )
                text = (
                    '<span foreground="#4ade80"><b>Dispositivo detectado '
                    f'({self.conn_method or "conectado"})</b></span>\n'
                    + "\n".join(lines)
                    if ok and lines else
                    '<span foreground="#fbbf24"><b>No se detectó dispositivo</b></span>\n'
                    + (("\n".join(lines)) or hint)
                )
            except Exception as exc:
                text = f'<span foreground="#ff6b6b"><b>Error:</b> {exc}</span>'
            GLib.idle_add(self.wizard_test_label.set_markup, text)
            GLib.idle_add(self.append_log, "Prueba de conexión del asistente: " + re.sub(r"<[^>]+>", "", text))

        threading.Thread(target=target, daemon=True).start()

    def _wizard_apply(self, assistant):
        (BASE / ".first_run_done").write_text("ok\n", encoding="utf-8")
        self.append_log("Asistente completado. Ya puedes usar Androtools.")
        assistant.wizard_done = True
        assistant.destroy()

    def _wizard_cleanup(self, pages):
        if hasattr(self, "wizard_test_label"):
            self.wizard_test_label = None

    def _wizard_finish(self, assistant):
        if getattr(assistant, "finish_called", False):
            return
        assistant.finish_called = True
        cb = getattr(assistant, "on_complete", None)
        if cb:
            cb()

    def show_whatsapp_guide(self):
        """Guía que se muestra antes de hacer el backup de WhatsApp."""
        dialog = Gtk.Dialog(
            title="Androtools — Guía de backup de WhatsApp",
            parent=self,
            flags=Gtk.DialogFlags.MODAL,
        )
        dialog.set_default_size(680, 480)
        dialog.add_button("Cancelar", Gtk.ResponseType.CANCEL)
        ok = dialog.add_button("Entendido, continuar", Gtk.ResponseType.OK)
        ok.get_style_context().add_class("ok")

        label = Gtk.Label()
        label.set_markup(
            '<span foreground="#38bdf8" font_size="17" weight="bold">'
            'Antes de respaldar WhatsApp</span>\n\n'
            '<b>1.</b> Abre WhatsApp → <b>Ajustes</b> → <b>Chats</b> → '
            '<b>Copia de seguridad</b>.\n'
            '<b>2.</b> Activa <b>Copia de seguridad local</b> (diaria o semanal) '
            'y pulsa <b>Guardar</b> una vez.\n\n'
            '<span foreground="#fbbf24" weight="bold">Qué puede copiar Androtools '
            'por ADB:</span>\n'
            '• Multimedia en <b>/sdcard/Android/media/com.whatsapp/WhatsApp</b>.\n'
            '• Copias cifradas <b>msgstore*.crypt12/14/15</b> desde <b>Databases/</b>.\n'
            '• Si el teléfono está rooteado, también <b>msgstore.db</b> y <b>wa.db</b>.\n\n'
            '<span foreground="#94a3b8">En Android 12+ <b>adb backup</b> está '
            'bloqueado y genera archivos de 0 bytes; Androtools los descarta.</span>\n\n'
            '<b>Restauración:</b> los archivos vuelven al mismo destino. Para los '
            'chats cifrados, termina en WhatsApp → Ajustes → Chats → '
            '<b>Copia de seguridad → Restaurar</b>.'
        )
        label.set_line_wrap(True)
        label.set_justify(Gtk.Justification.LEFT)
        label.set_selectable(True)

        content = dialog.get_content_area()
        content.set_border_width(20)
        content.set_spacing(10)
        content.pack_start(label, True, True, 0)
        dialog.show_all()
        response = dialog.run()
        dialog.destroy()
        return response == Gtk.ResponseType.OK

    def backup_whatsapp_with_guide(self, button=None):
        if self.show_whatsapp_guide():
            if button:
                self.run_state_task(button, self.task_backup_whatsapp)
            else:
                self.run_task(self.task_backup_whatsapp)
        else:
            self.append_log("Backup de WhatsApp cancelado desde la guía.")
            if button:
                self.set_button_state(button, False, "Cancelado desde la guía")

    def open_backups(self):
        """Abre la carpeta de backups con el gestor de archivos del sistema."""
        BACKUP_BASE.mkdir(parents=True, exist_ok=True)
        self.append_log(f"Abriendo carpeta de backups: {BACKUP_BASE}")
        try:
            Gtk.show_uri_on_window(self, BACKUP_BASE.as_uri(), Gdk.get_current_time())
        except Exception:
            subprocess.run(["xdg-open", str(BACKUP_BASE)], check=False)

    def open_telegram(self):
        """Abre el contacto de Telegram del autor en el navegador."""
        self.append_log(f"Abriendo Telegram: {TELEGRAM_URL}")
        try:
            Gtk.show_uri_on_window(self, TELEGRAM_URL, Gdk.get_current_time())
        except Exception:
            subprocess.Popen(["xdg-open", TELEGRAM_URL])

    # ---------------- Root / permisos ----------------
    def _su_available(self):
        try:
            out = adb(["shell", "su", "-c", "id"], timeout=15)
            return "uid=0" in out
        except Exception:
            return False

    def _root_mode(self):
        """Devuelve 'adbd' si el daemon ADB corre como root, 'su' si hay root real."""
        try:
            cur = adb(["shell", "id"], timeout=15)
        except Exception:
            cur = ""
        if "uid=0" in cur:
            return "adbd"
        if self._su_available():
            return "su"
        return None

    def task_check_root(self):
        mode = self._root_mode()
        try:
            who = adb(["shell", "id"], timeout=15).strip()
        except Exception as exc:
            who = str(exc)
        text = (
            f"Modo: {mode or 'sin root'} | su: {'sí' if self._su_available() else 'no'} | whoami: {who}"
        )
        return {"su": self._su_available(), "mode": mode, "text": text}

    def task_adb_root(self):
        """Root superficial: reinicia adbd como root (emuladores/userdebug)."""
        self.report(0.10, "Reiniciando adbd como root…")
        try:
            out = adb(["root"], timeout=20)
        except Exception as exc:
            out = f"adb root: {exc}"
        self.report(0.55, "Esperando a que el dispositivo vuelva…")
        try:
            adb(["wait-for-device"], timeout=30)
        except Exception:
            pass
        self.report(0.85, "Verificando modo root…")
        mode = self._root_mode()
        return {
            "su": self._su_available(),
            "mode": mode,
            "text": out.strip() + f"\nModo resultante: {mode or 'sin root'}",
        }

    def task_backup_whatsapp_root(self):
        mode = self._root_mode()
        if not mode:
            return False, "No hay root disponible (ni su ni adb root). No se puede hacer el backup completo."
        return True, shell_tool(["--backup", "whatsapp"])

    def task_remove_bloat_root(self):
        mode = self._root_mode()
        if not mode:
            return False, "No hay root disponible. Usa el botón normal de Bloatware."
        pkgs = load_bloatware()
        removed = 0
        for pkg in pkgs:
            try:
                if mode == "su":
                    adb(["shell", f"su -c 'pm uninstall -k --user 0 {pkg}'"], timeout=30)
                else:
                    adb(["shell", "pm", "uninstall", "-k", "--user", "0", pkg], timeout=30)
                removed += 1
                self.report(removed / max(len(pkgs), 1), pkg)
            except Exception:
                pass
        return removed > 0, f"Procesadas {removed} apps con root ({mode})."

    def task_grant_permission(self):
        pkg = self.entry_pkg.get_text().strip()
        perm = self.entry_perm.get_text().strip()
        if not pkg or not perm:
            return False, "Completa el paquete y el permiso."
        mode = self._root_mode()
        if not mode:
            return False, "Se necesita root (su o adb root) para conceder permisos."
        cmd = f"pm grant {pkg} {perm}"
        try:
            if mode == "su":
                adb(["shell", f"su -c '{cmd}'"], timeout=30)
            else:
                adb(["shell"] + cmd.split(), timeout=30)
        except Exception as exc:
            return False, f"No se pudo conceder: {exc}"
        return True, f"Concedido {perm} a {pkg} usando {mode}."

    def task_revoke_permission(self):
        pkg = self.entry_pkg.get_text().strip()
        perm = self.entry_perm.get_text().strip()
        if not pkg or not perm:
            return False, "Completa el paquete y el permiso."
        mode = self._root_mode()
        if not mode:
            return False, "Se necesita root (su o adb root) para revocar permisos."
        cmd = f"pm revoke {pkg} {perm}"
        try:
            if mode == "su":
                adb(["shell", f"su -c '{cmd}'"], timeout=30)
            else:
                adb(["shell"] + cmd.split(), timeout=30)
        except Exception as exc:
            return False, f"No se pudo revocar: {exc}"
        return True, f"Revocado {perm} a {pkg} usando {mode}."

    def fill_root_status(self, data):
        if isinstance(data, str):
            self.append_log(data)
            return
        su = "sí" if data.get("su") else "no"
        mode = data.get("mode") or "sin root"
        self.root_status_label.set_markup(
            f'<span foreground="#38bdf8" weight="bold">Root real (su): {su}</span>\n'
            f'<span foreground="#4ade80">Modo activo: {mode}</span>'
        )
        self.append_log(data.get("text", ""))

    # ---------------- Magisk / bootloader ----------------
    def task_reboot_bootloader(self):
        try:
            adb(["reboot", "bootloader"], timeout=30)
        except Exception as exc:
            return False, f"No se pudo reiniciar a bootloader: {exc}"
        return True, "Reiniciando en bootloader…"

    def task_bootloader_state(self):
        out = ""
        ok = True
        try:
            out += fastboot(["getvar", "unlocked"], timeout=30)
        except Exception as exc:
            ok = False
            out += f"getvar unlocked: {exc}\n"
        try:
            out += fastboot(["oem", "device-info"], timeout=30)
        except Exception as exc:
            ok = False
            out += f"oem device-info: {exc}\n"
        unlocked = "unlocked: yes" in out.lower() or "unlocked: true" in out.lower()
        markup = (
            '<span foreground="#4ade80"><b>Bootloader: DESBLOQUEADO</b></span>'
            if unlocked else
            '<span foreground="#fbbf24"><b>Bootloader: bloqueado o desconocido</b></span>'
        )
        GLib.idle_add(self.bootloader_label.set_markup, markup)
        return ok, out

    def _choose_file(self, title, pattern, folder=None):
        dialog = Gtk.FileChooserDialog(
            title=title,
            parent=self,
            action=Gtk.FileChooserAction.OPEN,
            buttons=("Cancelar", Gtk.ResponseType.CANCEL,
                     "Abrir", Gtk.ResponseType.OK),
        )
        flt = Gtk.FileFilter()
        flt.set_name(pattern)
        flt.add_pattern("*" + pattern)
        dialog.add_filter(flt)
        if folder:
            dialog.set_current_folder(str(folder))
        dialog.set_modal(True)
        response = dialog.run()
        path = dialog.get_filename() if response == Gtk.ResponseType.OK else None
        dialog.destroy()
        return path

    def install_magisk_apk(self, button=None):
        initial = TOOLS_DIR if MAGISK_APK.exists() else None
        path = self._choose_file("Selecciona el APK de Magisk", ".apk", initial)
        if path:
            if button:
                self.run_state_task(button, self.task_install_apk, path)
            else:
                self.run_task(lambda: self.task_install_apk(path))

    def task_install_apk(self, path):
        out = adb(["install", "-r", path], timeout=300)
        lower = out.lower()
        ok = "success" in lower or "successfully" in lower
        return ok, f"APK instalado: {path}\n{out}"

    def flash_patched_boot(self, button=None):
        path = self._choose_file("Selecciona el boot.img parcheado por Magisk", ".img")
        if path:
            if button:
                self.run_state_task(button, self.task_flash_boot, path)
            else:
                self.run_task(lambda: self.task_flash_boot(path))

    def task_flash_boot(self, path):
        devs = fastboot(["devices"], timeout=30)
        if not devs.strip():
            return False, "No hay dispositivo en modo fastboot. Reinicia a bootloader primero."
        out = fastboot(["flash", "boot", path], timeout=300)
        out += fastboot(["reboot"], timeout=60)
        return True, (f"Boot parcheado flasheado: {path}\n{out}\n"
                      "Tras el arranque, prueba el root con 'Probar root (su)'.")

    def task_download_magisk(self):
        """Descarga el último APK estable de Magisk desde GitHub."""
        api = "https://api.github.com/repos/topjohnwu/Magisk/releases/latest"
        TOOLS_DIR.mkdir(parents=True, exist_ok=True)
        try:
            with urllib.request.urlopen(api, timeout=30) as resp:
                data = json.load(resp)
            asset = next(
                a for a in data.get("assets", [])
                if a["name"].startswith("Magisk-") and a["name"].endswith(".apk")
            )
            url = asset["browser_download_url"]
            name = asset["name"]
        except Exception as exc:
            return False, f"No se pudo consultar GitHub: {exc}"

        try:
            tmp = TOOLS_DIR / (name + ".part")
            urllib.request.urlretrieve(url, tmp)
            tmp.replace(MAGISK_APK)
        except Exception as exc:
            return False, f"No se pudo descargar Magisk: {exc}"
        return True, f"Magisk descargado: {name}\nGuardado en: {MAGISK_APK}"

    def show_firmware_guide(self):
        """Abre una ventana con fuentes oficiales de firmware por fabricante."""
        dialog = Gtk.Dialog(
            title="Androtools — Fuentes de firmware oficiales",
            parent=self,
            flags=Gtk.DialogFlags.MODAL,
        )
        dialog.set_default_size(760, 520)
        dialog.add_button("Cerrar", Gtk.ResponseType.CLOSE)

        text = "\n".join(
            f"• <b>{brand}</b>: <a href='{url}'>{url}</a>"
            for brand, url in FIRMWARE_LINKS.items()
        )
        label = Gtk.Label()
        label.set_markup(
            '<span foreground="#38bdf8" font_size="16" weight="bold">'
            'Consigue el boot.img exacto de tu firmware</span>\n\n'
            'Magisk solo puede parchear el boot.img <b>correcto</b> para tu modelo, '
            'región, versión y build. Descárgalo de la fuente oficial y abre la app '
            'Magisk → <b>Instalar</b> → <b>Seleccionar y parchear un archivo</b>.\n\n'
            + text
        )
        label.set_line_wrap(True)
        label.set_selectable(True)
        content = dialog.get_content_area()
        content.set_border_width(20)
        content.set_spacing(10)
        content.pack_start(label, True, True, 0)
        dialog.show_all()
        dialog.run()
        dialog.destroy()

    # ---------------- Tareas ----------------
    def task_diagnostic(self):
        # El propio toolkit ya recoge modelo, Android, batería y temperaturas.
        return shell_tool(["--diagnostic"])

    def fill_diagnostic(self, data):
        """Muestra el informe en el panel visible de la pestaña Inicio."""
        text = data if isinstance(data, str) else str(data)
        clean = re.sub(r"\x1b\[[0-9;]*m", "", text)
        lines = clean.splitlines()

        android = ""
        for line in lines:
            if "Android detectado:" in line:
                android = line.split("Android detectado:", 1)[1].strip()
                break

        start = next((i for i, l in enumerate(lines)
                      if "Informe de diagn" in l), None)
        report = []
        if start is not None:
            for line in lines[start + 1:]:
                stripped = line.strip()
                if stripped and set(stripped) == {"="}:
                    break
                if stripped:
                    report.append(stripped)

        if not report:
            tail = "\n".join(lines[-10:]) or "Sin salida del dispositivo."
            self.diag_label.set_markup(
                f'<span foreground="{YELLOW}" weight="bold">'
                'No se pudo obtener el informe.</span>\n'
                + GLib.markup_escape_text(tail)
            )
            return

        out = []
        if android:
            out.append(
                f'<span foreground="{CYAN}" weight="bold">Android detectado:</span> '
                f'{GLib.markup_escape_text(android)}'
            )
        for line in report:
            if ":" in line:
                key, value = line.split(":", 1)
                color = YELLOW if ("Salud" in key or "WARN" in line) else GREEN
                out.append(
                    f'<span foreground="{color}" weight="bold">'
                    f'{GLib.markup_escape_text(key.strip())}:</span> '
                    f'{GLib.markup_escape_text(value.strip())}'
                )
            else:
                out.append(GLib.markup_escape_text(line))
        self.diag_label.set_markup("\n".join(out))
        self.append_log("Informe de diagnóstico mostrado en el panel Inicio.")

    # ---------------- Extras: herramientas de GitHub ----------------
    def _extras_env(self):
        """Entorno portable: JRE, ADB y scrcpy antes del PATH del sistema."""
        env = os.environ.copy()
        paths = [str(JRE.parent), str(ADB_DIR), str(SCRCPY.parent)]
        env["PATH"] = os.pathsep.join(paths + [env.get("PATH", "")])
        env["JAVA_HOME"] = str(JRE.parent.parent)
        return env

    def show_tools_text(self, data):
        """Vuelca el resultado al panel visible del menú principal."""
        _, text = self._as_result(data)
        clean = re.sub(r"\x1b\[[0-9;]*m", "", str(text))
        self.tools_buf.set_text(clean or "(sin salida)")

    def task_uad_list(self):
        self.report(0.2, "Consultando la base de UAD-ng…")
        out = run_external(
            [str(UAD), "list", "-s", "all"], timeout=180, env=self._extras_env()
        )
        self.report(0.9, "Lista recibida")
        return out.strip() or "UAD-ng no devolvió paquetes."

    def task_uad_update(self):
        self.report(0.2, "Actualizando listas de UAD-ng…")
        out = run_external([str(UAD), "update"], timeout=180, env=self._extras_env())
        return out.strip() or "Listas de UAD-ng actualizadas."

    def task_scrcpy(self):
        if not SCRCPY.exists():
            return False, "Falta el binario portable de scrcpy."
        self.report(0.3, "Iniciando scrcpy…")
        subprocess.Popen(
            [str(SCRCPY)], env=self._extras_env(),
            stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        return True, "scrcpy iniciado: mira la ventana del teléfono y prueba el tacto."

    def choose_apk(self, button, fn, ext=".apk"):
        dialog = Gtk.FileChooserDialog(
            title=f"Seleccionar archivo {ext}", parent=self,
            action=Gtk.FileChooserAction.OPEN,
        )
        dialog.add_buttons(
            "Cancelar", Gtk.ResponseType.CANCEL, "Abrir", Gtk.ResponseType.OK
        )
        filtro = Gtk.FileFilter()
        filtro.set_name(f"Archivos {ext}")
        filtro.add_pattern(f"*{ext}")
        dialog.add_filter(filtro)
        dialog.set_default_size(680, 480)
        resp = dialog.run()
        path = dialog.get_filename() if resp == Gtk.ResponseType.OK else None
        dialog.destroy()
        if not path:
            self.set_button_state(button, False, "Cancelado")
            self.status.push(self.ctx, "Selección cancelada")
            return
        self.run_state_task(button, fn, path, done=self.show_tools_text)

    def task_analyze_apk(self, path):
        """Androguard (manifiesto/firma) + Quark-Engine (comportamiento)."""
        apk = Path(path)
        if not apk.exists():
            return False, f"No existe el APK: {apk}"
        env = self._extras_env()

        self.report(0.1, "Leyendo el manifiesto con Androguard…")
        apkid = run_external(
            [str(ANDROGUARD), "apkid", str(apk)], timeout=180, env=env
        ).strip()
        manifest = run_external(
            [str(ANDROGUARD), "axml", "-i", str(apk)], timeout=180, env=env
        )
        sign = run_external(
            [str(ANDROGUARD), "sign", "-a", str(apk)], timeout=180, env=env
        ).strip()

        perms = sorted(set(re.findall(
            r'android:name="(android\.permission\.[^"]+)"', manifest
        )))
        partes = [
            "=== ANDROGUARD ===",
            apkid or "(sin datos)",
            "",
            f"Permisos declarados ({len(perms)}):",
            "\n".join("  " + p for p in perms[:60]) or "  ninguno",
            "",
            "Componentes: "
            + str(len(re.findall(r"<activity\b", manifest))) + " activities, "
            + str(len(re.findall(r"<service\b", manifest))) + " services, "
            + str(len(re.findall(r"<receiver\b", manifest))) + " receivers",
            "",
            "=== FIRMA ===",
            sign or "(sin firma)",
        ]

        self.report(0.6, "Analizando comportamiento con Quark-Engine…")
        qout = run_external(
            [str(QUARK), "-a", str(apk), "-s", "-r", str(QUARK_RULES),
             "--core-library", "androguard"],
            timeout=420, env=env,
        )
        qlines = [l.rstrip() for l in qout.splitlines()
                  if l.startswith("|") and "%" in l]
        altas = [l for l in qlines if " 100%" in l or " 80%" in l]
        partes += [
            "",
            "=== QUARK-ENGINE (alta confianza) ===",
            f"Reglas evaluadas: {len(qlines)} · de 80% o más: {len(altas)}",
            "\n".join(altas[:25]) or "Sin reglas de 80% o más.",
            f"APK analizado: {apk}",
        ]
        return "\n".join(partes)

    def task_apktool(self, path):
        apk = Path(path)
        fecha = datetime.now().strftime("%Y%m%d_%H%M")
        destino = BACKUP_BASE / "decode" / f"{apk.stem}_{fecha}"
        destino.mkdir(parents=True, exist_ok=True)
        self.report(0.2, "Decodificando con apktool…")
        out = run_external(
            [str(JRE), "-jar", str(APKTOOL), "d", str(apk),
             "-o", str(destino), "-f"],
            timeout=600, env=self._extras_env(),
        )
        return out.strip() + f"\nSalida: {destino}"

    def task_jadx(self, path):
        apk = Path(path)
        fecha = datetime.now().strftime("%Y%m%d_%H%M")
        destino = BACKUP_BASE / "decompile" / f"{apk.stem}_{fecha}"
        destino.mkdir(parents=True, exist_ok=True)
        self.report(0.2, "Descompilando con jadx…")
        out = run_external(
            [str(JADX), str(apk), "-d", str(destino), "-j", "2"],
            timeout=900, env=self._extras_env(),
        )
        generados = sum(1 for _ in destino.rglob("*.java"))
        if generados:
            # jadx suele avisar de errores en clases ofuscadas aunque genere código.
            return True, (
                f"jadx generó {generados} archivos Java\nSalida: {destino}\n"
                + out.strip()[-700:]
            )
        return False, out.strip()[-2000:] or "jadx no generó archivos."

    def task_install_extra_apk(self, apk_path):
        apk = Path(apk_path)
        if not apk.exists():
            return False, f"No existe el APK: {apk}"
        self.report(0.2, f"Instalando {apk.name}…")
        out = adb(["install", "-r", str(apk)], timeout=240)
        return out.strip() or f"Instalado {apk.name}"

    def task_adbutils(self):
        self.report(0.3, "Consultando dispositivos con adbutils…")
        out = run_external(
            [str(PYEXE), str(ADB_STATUS)], timeout=120, env=self._extras_env()
        )
        return out.strip() or "adbutils no devolvió datos."

    def task_quickadb(self):
        if not QUICKADB.exists():
            return False, "Falta QuickADB.AppImage."
        self.report(0.3, "Iniciando QuickADB…")
        subprocess.Popen(
            [str(QUICKADB), "--appimage-extract-and-run"],
            env=self._extras_env(),
            stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        return True, "QuickADB iniciado (ventana independiente)."

    def task_backup_media(self):
        return shell_tool(["--backup", "media"])

    def task_backup_whatsapp(self):
        return shell_tool(["--backup", "whatsapp"])

    def task_backup_telegram(self):
        return shell_tool(["--backup", "telegram"])

    def task_restore_media(self):
        return shell_tool(["--restore", "media"])

    def task_restore_whatsapp(self):
        return shell_tool(["--restore", "whatsapp"])

    def task_restore_telegram(self):
        return shell_tool(["--restore", "telegram"])

    def task_setup_tools(self):
        return shell_tool(["--setup-tools"])

    def task_tools_status(self):
        return shell_tool(["--tools-status"])

    # ---------------- Depuración por WiFi ----------------
    def _device_wifi_ip(self):
        try:
            out = adb(["shell", "ip", "-f", "inet", "addr", "show", "wlan0"], timeout=20)
        except Exception:
            out = ""
        m = re.search(r"inet\s+(\d+\.\d+\.\d+\.\d+)", out)
        if not m:
            try:
                out = adb(["shell", "ifconfig", "wlan0"], timeout=20)
                m = re.search(r"inet\s+(\d+\.\d+\.\d+\.\d+)", out)
            except Exception:
                m = None
        if not m:
            try:
                out = adb(["shell", "getprop", "dhcp.wlan0.ipaddress"], timeout=20)
                m = re.search(r"(\d+\.\d+\.\d+\.\d+)", out)
            except Exception:
                m = None
        return m.group(1) if m else ""

    def _set_wifi_label(self, text, ok=True):
        color = "#4ade80" if ok else "#fbbf24"
        GLib.idle_add(
            self.wifi_label.set_markup,
            f'<span foreground="{color}" weight="bold">WiFi ADB: {text}</span>'
        )

    def task_wifi_enable(self):
        out = adb(["tcpip", "5555"], timeout=30)
        ip = self._device_wifi_ip()
        if ip:
            GLib.idle_add(self.entry_wifi_ip.set_text, ip)
            out += adb(["connect", f"{ip}:5555"], timeout=30)
            self._set_wifi_label(f"activo en {ip}:5555")
        else:
            self._set_wifi_label("tcpip activo, pero no se detectó IP de wlan0", False)
            out += "\nNo se detectó IP. Introduce la IP manualmente y pulsa Conectar."
        return out + "\n" + adb(["devices"], timeout=20)

    def task_wifi_connect(self):
        ip = self.entry_wifi_ip.get_text().strip()
        port = self.entry_wifi_port.get_text().strip() or "5555"
        if not ip:
            self._set_wifi_label("falta la IP", False)
            return "Introduce la IP del teléfono."
        target = f"{ip}:{port}"
        out = adb(["connect", target], timeout=30)
        self._set_wifi_label(f"conectado a {target}")
        return out + "\n" + adb(["devices"], timeout=20)

    def task_wifi_pair(self):
        ip = self.entry_wifi_ip.get_text().strip() or self._device_wifi_ip()
        port = self.entry_pair_port.get_text().strip()
        code = self.entry_pair_code.get_text().strip()
        if not ip or not port or not code:
            self._set_wifi_label("faltan datos de vinculación", False)
            return "Necesitas IP, puerto de vinculación y código de 6 dígitos."
        target = f"{ip}:{port}"
        out = adb(["pair", target, code], timeout=30)
        self._set_wifi_label(f"vinculado con {target}; conecta en el puerto de conexión")
        return out + "\nAhora pulsa Conectar IP:Puerto con el puerto de conexión (no el de vinculación)."

    def wifi_pairing_assistant(self, button=None):
        """Asistente con los dos puertos distintos que usa Android 11+."""
        dialog = Gtk.Dialog(
            title="Androtools — Vincular WiFi (Android 11+)",
            parent=self,
            flags=Gtk.DialogFlags.MODAL,
        )
        dialog.set_default_size(620, 520)
        dialog.add_button("Cancelar", Gtk.ResponseType.CANCEL)
        ok = dialog.add_button("Vincular y conectar", Gtk.ResponseType.OK)
        ok.get_style_context().add_class("ok")

        info = Gtk.Label()
        info.set_markup(
            '<b>En el teléfono:</b> Ajustes → Opciones de desarrollador → '
            '<b>Depuración inalámbrica</b> → <b>Vincular dispositivo con código</b>.\n\n'
            'Aparece una pantalla con <b>IP:puerto_de_vinculación</b> y un código de '
            '6 dígitos. Después de vincular, vuelve a la pantalla anterior y copia '
            'el <b>puerto de conexión</b> (suele ser distinto).\n\n'
            '<span foreground="#fbbf24">No uses el mismo puerto para vincular y '
            'para conectar.</span>'
        )
        info.set_line_wrap(True)
        info.set_justify(Gtk.Justification.LEFT)

        grid = Gtk.Grid()
        grid.set_column_spacing(10)
        grid.set_row_spacing(8)

        e_ip = Gtk.Entry()
        e_ip.set_text(self.entry_wifi_ip.get_text().strip() or self._device_wifi_ip())
        e_pair_port = Gtk.Entry()
        e_pair_port.set_placeholder_text("Ej. 37023")
        e_code = Gtk.Entry()
        e_code.set_placeholder_text("123456")
        e_conn_port = Gtk.Entry()
        e_conn_port.set_text(self.entry_wifi_port.get_text().strip() or "5555")

        for row, (lbl, widget) in enumerate((
            ("IP del teléfono:", e_ip),
            ("Puerto de VINCULACIÓN:", e_pair_port),
            ("Código (6 dígitos):", e_code),
            ("Puerto de CONEXIÓN:", e_conn_port),
        )):
            lab = Gtk.Label(label=lbl)
            lab.set_xalign(0.0)
            grid.attach(lab, 0, row, 1, 1)
            widget.set_hexpand(True)
            grid.attach(widget, 1, row, 1, 1)

        content = dialog.get_content_area()
        content.set_border_width(20)
        content.set_spacing(12)
        content.pack_start(info, False, False, 0)
        content.pack_start(grid, False, False, 0)
        dialog.show_all()
        response = dialog.run()
        values = None
        if response == Gtk.ResponseType.OK:
            values = (
                e_ip.get_text().strip(),
                e_pair_port.get_text().strip(),
                e_code.get_text().strip(),
                e_conn_port.get_text().strip() or "5555",
            )
        dialog.destroy()
        if values:
            if button:
                self.run_state_task(button, self.task_wifi_pair_full, *values)
            else:
                self.run_task(lambda: self.task_wifi_pair_full(*values))

    def task_wifi_pair_full(self, ip, pair_port, code, conn_port):
        if not ip or not pair_port or not code:
            self._set_wifi_label("faltan datos de vinculación", False)
            GLib.idle_add(self.show_message, "Completa IP, puerto de vinculación y código.", "Androtools")
            return False, "Datos incompletos."

        pair_target = f"{ip}:{pair_port}"
        conn_target = f"{ip}:{conn_port}"

        pair_out = adb(["pair", pair_target, code], timeout=45)
        connect_out = adb(["connect", conn_target], timeout=30)
        devices = adb(["devices"], timeout=20)

        ok = conn_target in devices and "\tdevice" in devices
        if ok:
            self._set_wifi_label(f"vinculado y conectado en {conn_target}")
            GLib.idle_add(self.entry_wifi_ip.set_text, ip)
            GLib.idle_add(self.entry_wifi_port.set_text, conn_port)
        else:
            self._set_wifi_label("vinculación/conexión fallida", False)
            GLib.idle_add(
                self.show_message,
                f"No se pudo conectar.\n\nVINCULAR:\n{pair_out}\nCONECTAR:\n{connect_out}\n\n"
                f"Verifica que el puerto {conn_port} sea el que muestra la pantalla "
                f"'Depuración inalámbrica' (no el de vinculación).",
                "Androtools"
            )
        return ok, pair_out + "\n" + connect_out + "\n" + devices

    def task_wifi_status(self):
        ip = self._device_wifi_ip()
        out = adb(["devices"], timeout=20)
        if ip:
            GLib.idle_add(self.entry_wifi_ip.set_text, ip)
            self._set_wifi_label(f"IP detectada: {ip}")
        else:
            self._set_wifi_label("sin IP detectada", False)
        return out + f"\nIP wlan0: {ip or 'no detectada'}"

    def task_wifi_disconnect(self):
        ip = self.entry_wifi_ip.get_text().strip()
        port = self.entry_wifi_port.get_text().strip() or "5555"
        target = f"{ip}:{port}" if ip else None
        out = adb(["disconnect", target], timeout=20) if target else adb(["disconnect"], timeout=20)
        self._set_wifi_label("desconectado")
        return out + "\n" + adb(["devices"], timeout=20)

    def task_list_bloat(self):
        """Devuelve (paquete, estado, nivel/tipo) para la tabla visible."""
        pkgs = load_bloatware()
        try:
            installed = adb(["shell", "pm", "list", "packages"], timeout=30)
        except Exception:
            installed = ""
        try:
            system = adb(["shell", "pm", "list", "packages", "-s"], timeout=30)
        except Exception:
            system = ""

        def parse(txt):
            return {
                line.split(":", 1)[1].strip()
                for line in txt.splitlines()
                if line.startswith("package:") and ":" in line
            }

        inst, sys = parse(installed), parse(system)
        rows = []
        for i, pkg in enumerate(pkgs):
            if pkg in inst:
                kind = "Alto (sistema)" if pkg in sys else "Medio (usuario)"
                rows.append((pkg, "Instalada", kind))
            else:
                rows.append((pkg, "No instalada", "Bajo / ausente"))
            self.report((i + 1) / max(len(pkgs), 1), f"Revisando {pkg}")
        return rows

    def fill_bloat(self, rows):
        if isinstance(rows, str):
            self.append_log(rows)
            return
        self.bloat_store.clear()
        for row in rows:
            self.bloat_store.append((row[1] == "Instalada", *row))
        self.update_bloat_count()
        self.append_log(f"Bloatware: {len(rows)} candidatos listados; marca los que quieres eliminar.")

    def task_remove_bloat(self):
        # -y debe ir antes: el bucle CLI ejecuta cada opción al instante.
        return shell_tool(["-y", "--remove-bloat"])

    def task_show_exclusions(self):
        if not EXCLUDE_FILE.exists():
            return "No hay lista de exclusión todavía."
        return EXCLUDE_FILE.read_text(errors="replace")

    def task_sensors(self, force=False):
        """Lee la lista de sensores del dispositivo con sus capacidades."""
        try:
            out = adb(["shell", "dumpsys", "sensorservice"], timeout=40)
        except Exception as exc:
            return [("ERROR", str(exc), "", "")]

        rows = []
        for line in out.splitlines():
            mt = re.search(r"type=(\d+)", line)
            if not mt:
                continue
            mname = re.search(r"name=([^|]+)", line)
            mvendor = re.search(r"vendor=([^|]+)", line)
            mrange = re.search(r"maxRange=([^|]+)", line)
            mpower = re.search(r"power=([^|]+)", line)
            mres = re.search(r"resolution=([^|]+)", line)
            stype = int(mt.group(1))
            name = (mname.group(1).strip() if mname else "sensor")[:60]
            vendor = (mvendor.group(1).strip() if mvendor else "—")[:40]
            funcs = []
            if mrange:
                funcs.append(f"rango {mrange.group(1).strip()}")
            if mres:
                funcs.append(f"res {mres.group(1).strip()}")
            if mpower:
                funcs.append(f"{mpower.group(1).strip()} mA")
            if "wakeup=true" in line.lower() or "wake_up" in line.lower():
                funcs.append("despierta")
            funcs.append("continuo")
            rows.append((name, SENSOR_TYPES.get(stype, f"tipo {stype}"),
                         vendor, "; ".join(funcs)))

        if not rows:
            # Algunos fabricantes no usan 'type='; muestra las líneas de sensor.
            for line in out.splitlines():
                if "sensor" in line.lower():
                    rows.append((line.strip()[:80], "detectado", "", "ver log"))
                if len(rows) >= 30:
                    break

        if force:
            try:
                # El flag debe ir ANTES: el bucle CLI ejecuta cada opción al instante.
                shell_tool(["--force-sensor-restart", "--reactivate-sensors"])
            except Exception:
                pass

        if not rows:
            rows.append(("Sin sensores reportados", "", "", "revisa el log"))
        return rows

    def fill_sensors(self, rows):
        if isinstance(rows, str):
            self.append_log(rows)
            return
        self.sensor_store.clear()
        for row in rows:
            self.sensor_store.append(row)
        self.sensor_count_label.set_markup(
            f'<b>Sensores detectados:</b> {len(rows)} '
            '(tipo, fabricante y funciones en la tabla)'
        )
        self.append_log(f"Sensores listados: {len(rows)}")

    def task_list_apps(self):
        raw = adb(["shell", "pm", "list", "packages", "-3"])
        pkgs = [
            line.split(":", 1)[1].strip()
            for line in raw.splitlines()
            if line.startswith("package:") and ":" in line
        ]
        rows = [(p, "—", "", "En backup" if p not in read_exclusions() else "Excluida") for p in pkgs]
        return rows

    def task_detect_apps(self):
        raw = adb(["shell", "pm", "list", "packages", "-3"])
        pkgs = [
            line.split(":", 1)[1].strip()
            for line in raw.splitlines()
            if line.startswith("package:") and ":" in line
        ]
        bloat = set(load_bloatware())
        excl = read_exclusions()
        patterns = (
            "ad", "ads", "promo", "sponsor", "offer", "cash", "reward", "bonus",
            "lottery", "casino", "slot", "booster", "cleaner", "antivirus",
            "security", "unlock", "hack", "cheat", "loan", "dating", "scam"
        )
        dangerous = (
            "SEND_SMS", "READ_SMS", "READ_CONTACTS", "WRITE_CONTACTS",
            "SYSTEM_ALERT_WINDOW", "REQUEST_INSTALL_PACKAGES",
            "BIND_DEVICE_ADMIN", "BIND_ACCESSIBILITY_SERVICE"
        )

        rows = []
        flagged = []
        total = len(pkgs)
        for i, pkg in enumerate(pkgs):
            score = 0
            reasons = []
            low = pkg.lower()

            if pkg in bloat:
                score += 3
                reasons.append("bloatware conocido")
            if any(p in low for p in patterns):
                score += 2
                reasons.append("patrón ad/malware")

            try:
                perms = adb(["shell", "dumpsys", "package", pkg], timeout=30)
            except Exception:
                perms = ""
            found = [p for p in dangerous if p in perms]
            if found:
                score += 2
                reasons.append("permisos: " + ",".join(found[:2]))

            if score >= 4:
                level = "ALTO"
                flagged.append(pkg)
            elif score >= 2:
                level = "MEDIO"
                flagged.append(pkg)
            else:
                level = "BAJO"

            rows.append((pkg, level, "; ".join(reasons) or "sin señales",
                         "Excluida" if pkg in excl else "En backup"))
            self.report((i + 1) / max(total, 1), f"Analizando {pkg}")

        BACKUP_BASE.mkdir(parents=True, exist_ok=True)
        report_path = BACKUP_BASE / f"auditoria_apps_{datetime.now():%Y%m%d_%H%M}.txt"
        report_path.write_text(
            "\n".join(f"[{r[1]}] {r[0]} :: {r[2]}" for r in rows) + "\n",
            encoding="utf-8"
        )

        if flagged and self.chk_exclude.get_active():
            write_exclusions(set(flagged))
            msg = f"Excluidas {len(flagged)} apps en {EXCLUDE_FILE}. "
        else:
            msg = f"Marcadas {len(flagged)} apps sospechosas (no se excluyeron). "

        GLib.idle_add(self.append_log, msg + f"Informe: {report_path}")
        # Devolvemos las filas para que fill_apps pinte la tabla con checkboxes.
        return rows

    def task_backup_apps(self, selected=None):
        """Guarda los APKs seleccionados. Sin selección usa todas las apps del usuario."""
        if selected:
            # La selección manual manda: el usuario la marcó explícitamente.
            pkgs = [p.strip() for p in selected if p and p.strip()]
            origen = "seleccionadas"
        else:
            raw = adb(["shell", "pm", "list", "packages", "-3"])
            excl = read_exclusions()
            pkgs = [
                line.split(":", 1)[1].strip()
                for line in raw.splitlines()
                if line.startswith("package:") and ":" in line
                and line.split(":", 1)[1].strip() not in excl
            ]
            origen = "todas (excluidas omitidas)"

        if not pkgs:
            return False, "No hay apps seleccionadas para guardar."

        dst = BACKUP_BASE / f"apps_{datetime.now():%Y%m%d_%H%M}"
        dst.mkdir(parents=True, exist_ok=True)
        packages_file = dst / "packages.txt"
        guardadas = 0
        fallidas = []
        total = len(pkgs)

        with packages_file.open("w", encoding="utf-8") as fh:
            for i, pkg in enumerate(pkgs):
                try:
                    paths = adb(["shell", "pm", "path", pkg], timeout=30)
                    remotos = [
                        line.split(":", 1)[1].strip()
                        for line in paths.splitlines()
                        if line.startswith("package:")
                    ]
                    if not remotos:
                        raise RuntimeError("sin ruta APK")
                    pkgdir = dst / pkg
                    pkgdir.mkdir(parents=True, exist_ok=True)
                    for remote in remotos:
                        adb(["pull", remote, str(pkgdir / Path(remote).name)], timeout=180)
                    fh.write(pkg + "\n")
                    guardadas += 1
                except Exception as exc:
                    fallidas.append(f"{pkg} ({exc})")
                self.report((i + 1) / total, f"Guardada {pkg}")

        msg = (f"APKs guardadas: {guardadas} de {total} ({origen}) | "
               f"fallidas: {len(fallidas)} | destino: {dst}")
        if fallidas:
            msg += " | " + ", ".join(fallidas[:6])
        return (not fallidas, msg)

    def task_restore_apps(self):
        dirs = sorted(
            [d for d in BACKUP_BASE.glob("apps_*") if d.is_dir()],
            key=lambda p: p.stat().st_mtime, reverse=True
        )
        if not dirs:
            return "No hay backups de apps en ~/android_backups"
        src = dirs[0]
        packages_file = src / "packages.txt"
        if not packages_file.exists():
            return f"No se encontró packages.txt en {src}"

        adb(["shell", "mkdir", "-p", "/sdcard/agdala_apps"])
        installed = 0
        failed = 0
        pkgs = [p.strip() for p in packages_file.read_text(errors="replace").splitlines() if p.strip()]
        total = len(pkgs)

        for i, pkg in enumerate(pkgs):
            adb(["shell", "mkdir", "-p", f"/sdcard/agdala_apps/{pkg}"])
            adb(["push", str(src / pkg) + "/.", f"/sdcard/agdala_apps/{pkg}/"], timeout=180)
            listing = adb(["shell", "ls", f"/sdcard/agdala_apps/{pkg}/*.apk"], timeout=30)
            apks = [p.strip() for p in listing.splitlines() if p.strip().endswith(".apk")]
            if not apks:
                failed += 1
            else:
                try:
                    adb(["shell", "pm", "install-multiple", "-r"] + apks, timeout=180)
                    installed += 1
                except Exception:
                    failed += 1
            self.report((i + 1) / max(total, 1), f"Restaurada {pkg}")

        adb(["shell", "rm", "-rf", "/sdcard/agdala_apps"])
        return f"Apps instaladas: {installed} | fallidas: {failed} | origen: {src}"

    # ---------------- Selección de apps (backup / eliminación) ----------------
    def on_app_toggled(self, renderer, path):
        it = self.apps_store.get_iter(path)
        self.apps_store.set_value(it, 0, not self.apps_store.get_value(it, 0))
        self.update_apps_count()

    def update_apps_count(self):
        total = len(self.apps_store)
        sel = sum(1 for r in self.apps_store if r[0])
        self.apps_count_label.set_label(f"Seleccionadas: {sel} de {total}")

    def select_apps(self, value):
        for row in self.apps_store:
            row[0] = value
        self.update_apps_count()

    def selected_apps(self):
        return [row[1] for row in self.apps_store if row[0]]

    def backup_selected_apps(self, button):
        selected = self.selected_apps()
        if not selected:
            self.set_button_state(button, False, "No hay apps seleccionadas")
            self.status.push(self.ctx, "Marca apps antes de guardar los APKs")
            return
        self.run_state_task(button, self.task_backup_apps, selected)

    def on_bloat_toggled(self, renderer, path):
        it = self.bloat_store.get_iter(path)
        self.bloat_store.set_value(it, 0, not self.bloat_store.get_value(it, 0))
        self.update_bloat_count()

    def select_bloat(self, installed_only):
        for row in self.bloat_store:
            row[0] = bool(installed_only and row[2] == "Instalada")
        self.update_bloat_count()

    def selected_bloat(self):
        return [row[1] for row in self.bloat_store
                if row[0] and row[2] == "Instalada"]

    def update_bloat_count(self):
        rows = list(self.bloat_store)
        total = len(rows)
        installed = sum(1 for r in rows if r[2] == "Instalada")
        system = sum(1 for r in rows if r[3] == "Alto (sistema)")
        selected = sum(1 for r in rows if r[0] and r[2] == "Instalada")
        self.bloat_count_label.set_markup(
            f'<b>Nivel de bloatware:</b> {installed} de {total} candidatos instalados '
            f'· {system} de nivel alto (sistema) · <b>{selected} seleccionadas</b>'
        )

    def remove_selected_bloat(self, button):
        selected = self.selected_bloat()
        if not selected:
            self.set_button_state(button, False, "No hay bloatware seleccionado")
            self.status.push(self.ctx, "Marca apps instaladas antes de eliminar")
            return

        vista = "\n".join(selected[:15])
        if len(selected) > 15:
            vista += f"\n... y {len(selected) - 15} más"
        dialog = Gtk.MessageDialog(
            parent=self,
            flags=Gtk.DialogFlags.MODAL,
            type=Gtk.MessageType.WARNING,
            buttons=Gtk.ButtonsType.OK_CANCEL,
            message_format=(
                f"¿Eliminar {len(selected)} app(s) seleccionadas?\n\n{vista}\n\n"
                "Se ejecutará: pm uninstall -k --user 0"
            ),
        )
        respuesta = dialog.run()
        dialog.destroy()
        if respuesta != Gtk.ResponseType.OK:
            self.set_button_state(button, False, "Cancelado")
            self.status.push(self.ctx, "Eliminación cancelada")
            return

        self.run_state_task(
            button, self.task_remove_bloat_packages, selected,
            done=lambda data, sel=selected: self.mark_bloat_removed(sel, data)
        )

    def mark_bloat_removed(self, packages, data):
        for row in self.bloat_store:
            if row[1] in packages:
                row[0] = False
                row[2] = "No instalada"
                row[3] = "Bajo / ausente"
        self.update_bloat_count()

    def task_remove_bloat_packages(self, packages):
        ok = 0
        fallidas = []
        total = max(len(packages), 1)
        for i, pkg in enumerate(packages):
            try:
                out = adb(["shell", "pm", "uninstall", "-k", "--user", "0", pkg], timeout=60)
            except Exception as exc:
                out = str(exc)
            if "success" in out.lower():
                ok += 1
            else:
                fallidas.append(pkg)
            self.report((i + 1) / total, f"Procesando {pkg}")
        msg = f"Eliminadas: {ok} | fallidas: {len(fallidas)}"
        if fallidas:
            msg += " | " + ", ".join(fallidas[:8])
        return (not fallidas, msg)

    # ---------------- Callbacks UI ----------------
    def fill_apps(self, rows):
        self.apps_store.clear()
        if isinstance(rows, str):
            self.append_log(rows)
            self.update_apps_count()
            return
        excl = read_exclusions()
        for row in rows:
            self.apps_store.append((row[0] not in excl, *row))
        self.update_apps_count()
        self.status.push(self.ctx, f"{len(rows)} apps en la lista")


def main():
    win = Androtools()
    win.connect("destroy", Gtk.main_quit)

    def show_main():
        win.show_all()
        # Maximizar recién cuando la ventana ya está realizada evita que el
        # gestor recuerde una geometría inválida al restaurar.
        GLib.idle_add(win.maximize)
        # Solo estado de conexión; sin auto-diagnóstico.
        win.refresh_adb_label()
        GLib.timeout_add(5000, win.refresh_adb_label)

    # Primero la guía; recién después se abre la ventana principal.
    if not (BASE / ".first_run_done").exists():
        win.show_wizard(on_complete=show_main)
    else:
        show_main()

    Gtk.main()


if __name__ == "__main__":
    main()
