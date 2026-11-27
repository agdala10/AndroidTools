#!/usr/bin/env python3
"""Construye paquetes de Androtools sin necesitar root.

Genera en dist/:
  androtools_<ver>_<arch>.deb    -> dpkg -i / doble clic en Ubuntu, Debian, Linux Mint...
  androtools-<ver>-1.<arch>.rpm  -> Fedora, RHEL, openSUSE, Rocky...
  Androtools-<ver>-x86_64.AppImage -> equivalente a un .dmg: se abre y se arrastra
                                      a ~/Applications; no instala nada en el sistema.

Uso: python3 empaquetar.py [--only deb|rpm|appimage] [--clean]
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

PROJECT = Path(__file__).resolve().parent
DIST = PROJECT / "dist"
BUILD = Path("/tmp/opencode/androtools-build")
VERSION = (PROJECT / "VERSION").read_text(encoding="utf-8").strip()
APP = "androtools"
SKIP = {"dist", "__pycache__", ".git", ".first_run_done", "build", "*.pyc"}

APPIMAGETOOL_URL = (
    "https://github.com/AppImage/AppImageKit/releases/download/continuous/"
    "appimagetool-x86_64.AppImage"
)
RPM_DEBS = [
    "rpm", "rpm-common", "librpm9t64", "librpmbuild9t64",
    "librpmio9t64", "librpmsign9t64", "liblua5.3-0",
]


def run(cmd, **kw):
    print("  $", " ".join(str(c) for c in cmd), flush=True)
    kw.setdefault("check", True)
    return subprocess.run([str(c) for c in cmd], **kw)


def arch():
    try:
        return subprocess.check_output(
            ["dpkg", "--print-architecture"], text=True
        ).strip()
    except Exception:
        return "amd64"


def copy_source(dst: Path):
    """Copia el proyecto a un staging limpio."""
    if dst.exists():
        shutil.rmtree(dst)
    def ignore(dirname, names):
        return {
            n for n in names
            if n in SKIP or n.endswith(".pyc") or n.endswith(".AppImage")
        }
    shutil.copytree(PROJECT, dst, ignore=ignore, symlinks=True)


def make_wrappers(target: Path):
    """Lanzadores de sistema (usados por .deb y .rpm)."""
    target.mkdir(parents=True, exist_ok=True)
    gui = target / "androtools"
    gui.write_text(
        "#!/bin/sh\n"
        f"# Androtools {VERSION} — Powered by Agdala 2026\n"
        "# Telegram: https://t.me/Agdala10\n"
        "exec python3 /opt/androtools/androtools_gui.py \"$@\"\n",
        encoding="utf-8",
    )
    cli = target / "androtools-cli"
    cli.write_text(
        "#!/bin/sh\n"
        f"# Androtools {VERSION} — Powered by Agdala 2026\n"
        "# Telegram: https://t.me/Agdala10\n"
        "exec /opt/androtools/androtools.sh \"$@\"\n",
        encoding="utf-8",
    )
    gui.chmod(0o755)
    cli.chmod(0o755)


def make_desktop(target: Path, exec_line: str) -> Path:
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        "[Desktop Entry]\n"
        "Version=1.0\n"
        "Type=Application\n"
        "Name=Androtools\n"
        "GenericName=Android Backup & Diagnostic Toolkit\n"
        "Comment=Powered by Agdala 2026 — Telegram: https://t.me/Agdala10\n"
        f"Exec={exec_line}\n"
        "Icon=androtools\n"
        "Terminal=false\n"
        "Categories=Utility;Development;System;\n"
        "Keywords=android;adb;backup;whatsapp;telegram;root;magisk;bloatware;\n"
        "StartupNotify=true\n"
        "Actions=terminal;\n"
        "\n"
        "[Desktop Action terminal]\n"
        "Name=Abrir en terminal\n"
        "Exec=" + exec_line + " --apps\n",
        encoding="utf-8",
    )
    return target


def make_appdata(target: Path) -> Path:
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n"
        "<component type=\"desktop-application\">\n"
        "  <id>androtools.desktop</id>\n"
        "  <metadata_license>CC0-1.0</metadata_license>\n"
        "  <project_license>MIT</project_license>\n"
        "  <name>Androtools</name>\n"
        "  <summary>Android backup, diagnosis and cleanup toolkit</summary>\n"
        "  <description>\n"
        "    <p>Powered by Agdala 2026 — Telegram: https://t.me/Agdala10</p>\n"
        "  </description>\n"
        "  <launchable type=\"desktop-id\">androtools.desktop</launchable>\n"
        "  <url type=\"homepage\">https://t.me/Agdala10</url>\n"
        "</component>\n",
        encoding="utf-8",
    )
    return target


def make_icons(icons_root: Path, name=APP):
    """Genera SVG + PNG con GdkPixbuf (ya disponible porque la GUI usa GTK3)."""
    import gi
    gi.require_version("GdkPixbuf", "2.0")
    from gi.repository import GdkPixbuf
    scalable = icons_root / "hicolor" / "scalable" / "apps"
    scalable.mkdir(parents=True, exist_ok=True)
    shutil.copy2(PROJECT / "androtools.svg", scalable / f"{name}.svg")
    for size in (16, 22, 24, 32, 48, 64, 96, 128, 256):
        folder = icons_root / "hicolor" / f"{size}x{size}" / "apps"
        folder.mkdir(parents=True, exist_ok=True)
        pix = GdkPixbuf.Pixbuf.new_from_file_at_size(
            str(PROJECT / "androtools.svg"), size, size
        )
        pix.savev(str(folder / f"{name}.png"), "png", [], [])
    return icons_root / "hicolor" / "256x256" / "apps" / f"{name}.png"


# ---------------------------------------------------------------------------
# .deb
# ---------------------------------------------------------------------------
def build_deb(stage: Path, a: str) -> Path:
    print("[1/3] Construyendo .deb…")
    root = BUILD / "deb" / APP
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True)

    opt = root / "opt" / APP
    shutil.copytree(stage, opt, symlinks=True)
    make_wrappers(root / "usr" / "bin")
    make_desktop(root / "usr" / "share" / "applications" / f"{APP}.desktop",
                 f"/usr/bin/{APP}")
    make_icons(root / "usr" / "share" / "icons")
    make_appdata(root / "usr" / "share" / "metainfo" / f"{APP}.appdata.xml")

    debctl = root / "DEBIAN"
    debctl.mkdir(parents=True)
    (debctl / "control").write_text(
        "Package: androtools\n"
        f"Version: {VERSION}\n"
        f"Architecture: {a}\n"
        "Maintainer: Agdala <agdala.sv@gmail.com>\n"
        "Installed-Size: 640000\n"
        "Depends: python3, python3-gi, gir1.2-gtk-3.0, bash, coreutils, "
        "findutils, procps\n"
        "Section: utils\n"
        "Priority: optional\n"
        "Homepage: https://t.me/Agdala10\n"
        "Description: Android backup, diagnosis and cleanup toolkit\n"
        " Androtools incluye ADB/Fastboot portables, backups separados de\n"
        " multimedia, WhatsApp, Telegram y APKs, detector de bloatware,\n"
        " herramientas de sensores, root y utilidades de GitHub.\n"
        " Contacto: https://t.me/Agdala10\n",
        encoding="utf-8",
    )
    for f in ("postinst", "prerm"):
        (debctl / f).write_text(
            "#!/bin/sh\nset -e\n"
            + ("gtk-update-icon-cache -f -t /usr/share/icons/hicolor >/dev/null 2>&1 || true\n"
               if f == "postinst" else "exit 0\n"),
            encoding="utf-8",
        )
        (debctl / f).chmod(0o755)

    out = DIST / f"androtools_{VERSION}_{a}.deb"
    run(["dpkg-deb", "--build", "--root-owner-group", root, out])
    return out


# ---------------------------------------------------------------------------
# .rpm
# ---------------------------------------------------------------------------
def ensure_rpmbuild():
    """Si no hay rpmbuild, descarga los .deb de Ubuntu y los extrae en /tmp."""
    if shutil.which("rpmbuild"):
        return {"bin": shutil.which("rpmbuild"), "env": os.environ.copy()}

    tools = BUILD / "rpmtools"
    bindir = tools / "usr" / "bin"
    if not (bindir / "rpmbuild").exists():
        print("  rpmbuild no está instalado: descargando herramienta portable…")
        dl = BUILD / "rpm-debs"
        dl.mkdir(parents=True, exist_ok=True)
        for pkg in RPM_DEBS:
            existing = list(dl.glob(f"{pkg}_*.deb"))
            if not existing:
                run(["apt-get", "download", pkg], cwd=dl)
            for deb in dl.glob(f"{pkg}_*.deb"):
                run(["dpkg-deb", "-x", deb, tools], check=False)
    libdirs = [
        tools / "usr" / "lib" / "x86_64-linux-gnu",
        tools / "lib" / "x86_64-linux-gnu",
        tools / "usr" / "lib64",
    ]
    env = os.environ.copy()
    env["RPM_CONFIGDIR"] = str(tools / "usr" / "lib" / "rpm")
    env["LD_LIBRARY_PATH"] = ":".join(
        [str(p) for p in libdirs if p.exists()]
        + ([env["LD_LIBRARY_PATH"]] if env.get("LD_LIBRARY_PATH") else [])
    )
    return {"bin": str(bindir / "rpmbuild"), "env": env}


def build_rpm(stage: Path, a: str) -> Path:
    print("[2/3] Construyendo .rpm…")
    rpm = ensure_rpmbuild()
    top = BUILD / "rpm"
    if top.exists():
        shutil.rmtree(top)
    for d in ("BUILD", "RPMS", "SOURCES", "SPECS", "SRPMS", "payload"):
        (top / d).mkdir(parents=True)

    payload = top / "payload"
    shutil.copytree(stage, payload / APP, symlinks=True)
    make_wrappers(payload / "bin")
    make_desktop(payload / "share" / "applications" / f"{APP}.desktop",
                 f"/usr/bin/{APP}")
    make_icons(payload / "share" / "icons")
    make_appdata(payload / "share" / "metainfo" / f"{APP}.appdata.xml")

    rpmarch = "x86_64" if a in ("amd64", "x86_64") else a
    spec = top / "SPECS" / f"{APP}.spec"
    spec.write_text(
        f"%global debug_package %{{nil}}\n"
        "%global __os_install_post %{nil}\n"
        "%global _build_id_links none\n"
        "%global __requires_exclude_from ^/opt/androtools/.*$\n"
        "%global __provides_exclude_from ^/opt/androtools/.*$\n"
        f"Name:       {APP}\n"
        f"Version:    {VERSION}\n"
        "Release:    1\n"
        "Summary:    Androtools — Android backup, diagnosis and cleanup\n"
        "License:    MIT\n"
        f"BuildArch:  {rpmarch}\n"
        "Requires:   python3, python3-gobject, gtk3, bash, coreutils, findutils\n"
        "URL:        https://t.me/Agdala10\n"
        "%description\n"
        "Herramienta Android portable con ADB/Fastboot, backups de multimedia,\n"
        "WhatsApp, Telegram y APKs, detector de bloatware y herramientas root.\n"
        "Powered by Agdala 2026 — Telegram: https://t.me/Agdala10\n"
        "%install\n"
        "mkdir -p %{buildroot}/opt\n"
        f"cp -a %{{_topdir}}/payload/{APP} %{{buildroot}}/opt/{APP}\n"
        "mkdir -p %{buildroot}%{_bindir} \\\n"
        "          %{buildroot}%{_datadir}/applications \\\n"
        "          %{buildroot}%{_datadir}/icons/hicolor\n"
        "install -m 0755 %{_topdir}/payload/bin/androtools %{buildroot}%{_bindir}/androtools\n"
        "install -m 0755 %{_topdir}/payload/bin/androtools-cli %{buildroot}%{_bindir}/androtools-cli\n"
        "install -m 0644 %{_topdir}/payload/share/applications/androtools.desktop \\\n"
        "    %{buildroot}%{_datadir}/applications/\n"
        "cp -a %{_topdir}/payload/share/icons/hicolor/. \\\n"
        "    %{buildroot}%{_datadir}/icons/hicolor/\n"
        "install -d %{buildroot}%{_datadir}/metainfo\n"
        "install -m 0644 %{_topdir}/payload/share/metainfo/androtools.appdata.xml \\\n"
        "    %{buildroot}%{_datadir}/metainfo/\n"
        "%files\n"
        "/opt/androtools\n"
        "%{_bindir}/androtools\n"
        "%{_bindir}/androtools-cli\n"
        "%{_datadir}/applications/androtools.desktop\n"
        "%{_datadir}/icons/hicolor\n"
        "%{_datadir}/metainfo/androtools.appdata.xml\n"
        "%changelog\n"
        "* Fri Nov 27 2026 Agdala <agdala.sv@gmail.com> - 5.3.1-1\n"
        "- Selección de apps, Telegram y paquetes.\n",
        encoding="utf-8",
    )
    run([
        rpm["bin"], "-bb", spec,
        "--define", f"_topdir {top}",
        "--define", f"_dbpath {top}/rpmdb",
    ], env=rpm["env"])

    rpms = list((top / "RPMS").rglob("*.rpm"))
    if not rpms:
        raise RuntimeError("rpmbuild no generó ningún .rpm")
    out = DIST / rpms[0].name
    shutil.copy2(rpms[0], out)
    return out


# ---------------------------------------------------------------------------
# AppImage (el "dmg" de Linux)
# ---------------------------------------------------------------------------
def ensure_appimagetool() -> Path:
    tool = BUILD / "appimagetool" / "squashfs-root" / "usr" / "bin" / "appimagetool"
    if tool.exists():
        return tool
    print("  Descargando appimagetool portable…")
    base = BUILD / "appimagetool"
    base.mkdir(parents=True, exist_ok=True)
    ai = base / "appimagetool.AppImage"
    if not ai.exists():
        urllib.request.urlretrieve(APPIMAGETOOL_URL, ai)
    ai.chmod(0o755)
    run([ai, "--appimage-extract"], cwd=base,
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return tool


def collect_libs(roots, dest: Path):
    """Copia librerías ELF y sus dependencias recursivamente."""
    dest.mkdir(parents=True, exist_ok=True)
    seen = set()
    todo = [Path(p) for p in roots if Path(p).exists()]
    while todo:
        src = todo.pop()
        real = src.resolve()
        if str(real) in seen:
            continue
        seen.add(str(real))
        target = dest / src.name
        if not target.exists():
            shutil.copy2(src, target, follow_symlinks=False)
        try:
            out = subprocess.check_output(
                ["ldd", str(real)], text=True, stderr=subprocess.DEVNULL
            )
        except Exception:
            continue
        for line in out.splitlines():
            m = re.search(r"=>\s+(/\S+)\s+\(0x", line)
            if not m:
                m = re.match(r"\s*(/\S+)\s+\(0x", line)
            if m:
                p = Path(m.group(1))
                if p.exists() and str(p.resolve()) not in seen:
                    todo.append(p)


def build_appimage(stage: Path) -> Path:
    print("[3/3] Construyendo AppImage (estilo .dmg)…")
    tool = ensure_appimagetool()
    appdir = BUILD / "appimage" / "Androtools.AppDir"
    if appdir.exists():
        shutil.rmtree(appdir)
    appdir.mkdir(parents=True)
    (appdir / "usr" / "share").mkdir(parents=True)

    shutil.copytree(stage, appdir / "usr" / "share" / APP, symlinks=True)

    # Python + módulos GTK del sistema, embebidos en el AppImage.
    py = Path(shutil.which("python3") or "/usr/bin/python3").resolve()
    bindir = appdir / "usr" / "bin"
    bindir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(py, bindir / "python3")
    ver = f"python{py.name.split('python')[-1][:4]}"  # python3.12
    if not (Path("/usr/lib") / ver).exists():
        ver = "python3.12"
    shutil.copytree(
        Path("/usr/lib") / ver, appdir / "usr" / "lib" / ver,
        ignore=lambda d, n: {"__pycache__", "site-packages", "test", "tests"}
        & set(n),
        symlinks=True,
    )
    for pkg in ("gi", "pycairo"):
        src = Path("/usr/lib/python3/dist-packages") / pkg
        if src.exists():
            dst = appdir / "usr" / "lib" / "python3" / "dist-packages" / pkg
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(src, dst, ignore=lambda d, n: {
                x for x in n if x == "__pycache__"
            }, symlinks=True)

    libs = [
        bindir / "python3",
        "/usr/lib/x86_64-linux-gnu/libgtk-3.so.0",
        "/usr/lib/x86_64-linux-gnu/libgirepository-1.0.so.1",
        "/usr/lib/x86_64-linux-gnu/libgdk_pixbuf-2.0.so.0",
        "/usr/lib/x86_64-linux-gnu/libcairo.so.2",
        "/usr/lib/x86_64-linux-gnu/librsvg-2.so.2",
    ]
    # _gi.so está dentro del árbol de python copiado.
    libs += [str(p) for p in (appdir / "usr" / "lib" / ver).rglob("_gi*.so")]
    libs += [str(p) for p in (appdir / "usr" / "lib" / "python3").rglob("*.so")]
    collect_libs(libs, appdir / "usr" / "lib")

    schemas = Path("/usr/share/glib-2.0/schemas")
    if schemas.exists():
        shutil.copytree(
            schemas, appdir / "usr" / "share" / "glib-2.0" / "schemas",
            dirs_exist_ok=True,
        )
    def no_dangling(src_dir, names):
        out = set()
        for n in names:
            p = Path(src_dir) / n
            if p.is_symlink() and not p.exists():
                out.add(n)
        return out

    for theme in ("Adwaita",):
        src = Path("/usr/share/icons") / theme
        if src.exists():
            shutil.copytree(
                src, appdir / "usr" / "share" / "icons" / theme,
                dirs_exist_ok=True, symlinks=True, ignore=no_dangling,
            )
    sett = Path("/usr/share/gtk-3.0/settings.ini")
    if sett.exists():
        target = appdir / "usr" / "share" / "gtk-3.0" / "settings.ini"
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(sett, target)

    icon = make_icons(appdir / "usr" / "share" / "icons")
    make_appdata(appdir / "usr" / "share" / "metainfo" / f"{APP}.appdata.xml")
    shutil.copy2(icon, appdir / "androtools.png")
    make_desktop(appdir / f"{APP}.desktop", "AppRun")

    apprun = appdir / "AppRun"
    apprun.write_text(
        "#!/bin/sh\n"
        f"# Androtools {VERSION} — Powered by Agdala 2026\n"
        "# Telegram: https://t.me/Agdala10\n"
        'HERE="$(dirname "$(readlink -f "$0")")"\n'
        'export APPDIR="$HERE"\n'
        'export PATH="$HERE/usr/bin:$PATH"\n'
        'export LD_LIBRARY_PATH="$HERE/usr/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"\n'
        'export PYTHONHOME="$HERE/usr"\n'
        f'export PYTHONPATH="$HERE/usr/lib/{ver}:$HERE/usr/lib/python3/dist-packages"\n'
        'export GSETTINGS_SCHEMA_DIR="$HERE/usr/share/glib-2.0/schemas"\n'
        'export XDG_DATA_DIRS="$HERE/usr/share:/usr/share:/usr/local/share"\n'
        'export GTK_DATA_PREFIX="$HERE/usr"\n'
        'export ANDROTOOLS_PORTABLE=1\n'
        'if [ "$#" -eq 0 ]; then\n'
        f'  exec "$HERE/usr/bin/python3" "$HERE/usr/share/{APP}/{APP}_gui.py"\n'
        'fi\n'
        f'exec "$HERE/usr/share/{APP}/{APP}.sh" "$@"\n',
        encoding="utf-8",
    )
    apprun.chmod(0o755)

    out = DIST / f"Androtools-{VERSION}-x86_64.AppImage"
    env = os.environ.copy()
    env["ARCH"] = "x86_64"
    # -n: el ID no es RDNS (androtools.desktop); el metadata se incluye igual.
    run([tool, "-n", str(appdir), str(out)], env=env)
    out.chmod(0o755)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--only", choices=("deb", "rpm", "appimage"))
    ap.add_argument("--clean", action="store_true", help="borra dist/ antes")
    args = ap.parse_args()

    DIST.mkdir(parents=True, exist_ok=True)
    if args.clean:
        for f in DIST.iterdir():
            if f.is_file():
                f.unlink()
    print(f"Androtools {VERSION} — empaquetando…")
    stage = BUILD / "source"
    copy_source(stage)
    made = []
    if args.only in (None, "deb"):
        made.append(build_deb(stage, arch()))
    if args.only in (None, "rpm"):
        made.append(build_rpm(stage, arch()))
    if args.only in (None, "appimage"):
        made.append(build_appimage(stage))
    print("\nListo:")
    for f in made:
        print(f"  {f}  ({f.stat().st_size / 1024 / 1024:.1f} MB)")


if __name__ == "__main__":
    main()
