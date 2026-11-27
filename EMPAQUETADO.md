# Empaquetado de Androtools 5.3.1

Genera los tres formatos sin permisos de root:

```bash
cd ~/androtools
python3 empaquetar.py            # los tres
python3 empaquetar.py --only deb # solo .deb
python3 empaquetar.py --only rpm # solo .rpm
python3 empaquetar.py --only appimage
```

Los archivos quedan en `~/androtools/dist/`.

| Archivo | Para | Instalación |
|---|---|---|
| `androtools_5.3.1_amd64.deb` | Ubuntu, Debian, Linux Mint, Pop!_OS, Zorin… | `sudo dpkg -i androtools_5.3.1_amd64.deb` o doble clic |
| `androtools-5.3.1-1.x86_64.rpm` | Fedora, RHEL, Rocky, Alma, openSUSE | `sudo dnf install androtools-5.3.1-1.x86_64.rpm` |
| `Androtools-5.3.1-x86_64.AppImage` | **Cualquier distro x86_64** | Ver siguiente sección |

Los tres instalan ADB/Fastboot portables, el entorno de análisis (JRE,
apktool, jadx, Quark, scrcpy, QuickADB…), la GUI y la CLI. No instalan nada
en el sistema excepto los lanzadores; los binarios de Android viven en
`/opt/androtools` (deb/rpm) o dentro del propio AppImage.

## El equivalente a un `.dmg` de Mac

En Linux no existe `.dmg`, pero **AppImage** hace exactamente lo que pides:

1. Descarga `Androtools-5.3.1-x86_64.AppImage`.
2. Dale permiso de ejecución (`chmod +x`, o en el gestor de archivos:
   *Propiedades → Permisos → Permitir ejecutar*).
3. **Doble clic** → se abre la app. No pregunta nada, no instala nada.
4. Si quieres que quede como en Mac, arrástralo a `~/Applications` y ejecuta:

   ```bash
   ~/androtools/instalar-appimage.sh
   ```

   Eso lo deja en `~/Applications/Androtools.AppImage` y crea el icono en el
   menú de aplicaciones. Sin root.

También puedes arrastrarlo directamente al dock (GNOME, Cinnamon, KDE,
XFCE…). Opcionalmente instala `AppImageLauncher` para que, al abrirlo, te
ofrezca integrarlo automáticamente en el menú.

Si tu distro no monta AppImages (FUSE), ejecuta:

```bash
./Androtools-5.3.1-x86_64.AppImage --appimage-extract-and-run
```

Dentro del AppImage se incluyen Python 3.12, GTK3, los esquemas GSettings,
las librerías necesarias y todo el proyecto. Probado: la CLI `--help` funciona
y `import gi / Gtk 3.24` carga sin depender del sistema.

## Contacto

Powered by Agdala 2026 — Telegram: https://t.me/Agdala10 —
Invítame a una taza de café: agdala.sv@gmail.com
