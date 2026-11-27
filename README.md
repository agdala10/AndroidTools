# Androtools

[![Versión](https://img.shields.io/badge/version-5.3.1-39ff88?style=for-the-badge)](https://github.com/agdala10/AndroidTools/releases/latest)
[![Plataforma](https://img.shields.io/badge/platform-Linux%20x86__64-0f9d58?style=for-the-badge)](https://github.com/agdala10/AndroidTools)
[![Licencia](https://img.shields.io/badge/license-MIT-39ff88?style=for-the-badge)](LICENSE)

**Web:** [agdala10.github.io/AndroidTools](https://agdala10.github.io/AndroidTools/) ·
**Guía paso a paso:** [COMO_FUNCIONA.md](COMO_FUNCIONA.md) ·
**Empaquetado:** [EMPAQUETADO.md](EMPAQUETADO.md) ·
**Textos para redes:** [REDES_SOCIALES.md](REDES_SOCIALES.md)

**Powered by Agdala 2026** — Invítame a una taza de café: **agdala.sv@gmail.com**
**Telegram:** [https://t.me/Agdala10](https://t.me/Agdala10)

Herramienta para Android con dos interfaces, ambas llamadas **Androtools**:

| Interfaz | Archivo | Cómo abrir |
|---|---|---|
| Terminal (menú con ventanas `whiptail`) | `androtools.sh` | `./androtools.sh` |
| Gráfica (GTK3, botones y barra de carga) | `androtools_gui.py` | `./lanzar-androtools.sh` |

## Estructura

```
/home/master/androtools/
├── androtools.sh            → versión terminal (CLI + menú)
├── androtools_gui.py        → versión gráfica GTK3
├── lanzar-androtools.sh     → lanzador de la GUI
├── androtools.desktop       → entrada para el menú de aplicaciones
├── androtools.svg           → icono (SVG, se convierte a PNG al instalar)
├── instalar-androtools.sh   → instalador adaptable a cada escritorio
├── tools/Magisk.apk         → Último APK estable de Magisk (v31.1)
├── tools/platform-tools/    → ADB y Fastboot PORTABLES (adb, fastboot, sqlite3…)
└── tools/extras/            → 9 herramientas de GitHub (ver Menú principal)
```

Herramientas host descargadas y listas para usar:

- `adb` y `fastboot` (platform-tools de Google).
- `Magisk.apk` (descargado desde el release oficial de GitHub).
- `uad-cli`, `scrcpy`, JRE portable, `apktool.jar`, `jadx`, entorno Python
  aislado (Androguard + Quark + adbutils), reglas de Quark y 2 APKs.
- Selector de `boot.img` parcheado y fuentes oficiales de firmware por marca.

**No es posible descargar `boot.img` para “todos los Android”**: cada modelo,
región, build y parche de seguridad tiene un boot distinto. Androtools abre las
fuentes oficiales y ejecuta el flujo, pero el archivo correcto debe venir del
firmware exacto del teléfono.

## Requisitos

1. Teléfono con **Opciones de desarrollador** y **Depuración USB** activadas.
2. Cable de datos y aceptar el permiso RSA en el teléfono.
3. Para la GUI: Python 3 + GTK3 (`python3-gi`, `gir1.2-gtk-3.0`).  
   En este equipo ya están disponibles.
4. ADB/Fastboot portables ya descargados en `tools/platform-tools/`.

Si faltan las herramientas:

```bash
./androtools.sh --setup-tools
```

o pulsa **Instalar ADB** en la ventana gráfica.

## Instalador (se adapta a tu escritorio)

```bash
./instalar-androtools.sh             # instalación de usuario (recomendada)
./instalar-androtools.sh --system    # para todos los usuarios (pide sudo)
./instalar-androtools.sh --desktop-icon
./instalar-androtools.sh --uninstall --user
```

Detecta automáticamente **GNOME, KDE Plasma, Cinnamon, XFCE, MATE, LXQt, LXDE,
Budgie, Deepin, Pantheon, Unity** u otro escritorio XDG y, según corresponda:

- Copia la app a `~/.local/share/androtools` (o `/opt/androtools` con `--system`).
- Registra `androtools.desktop` con **Icon=androtools** y acciones extra
  (*Abrir en terminal* con el emulator detectado y *Abrir carpeta de backups*).
- Genera el icono en SVG y PNG (16, 22, 24, 32, 48, 64, 96, 128 y 256 px).
- Crea los comandos `androtools` (GUI) y `androtools-cli` (terminal).
- Actualiza `update-desktop-database`, `gtk-update-icon-cache` y, en KDE,
  `kbuildsycoca5`/`kbuildsycoca6`.

En este equipo detectó **Cinnamon** y la instalación quedó verificada.

## Menú principal (todo junto, sin pestaña Extras)

La pestaña **Inicio** es el menú principal: botones **cuadrados con icono y
esquinas redondeadas**. Incluye diagnóstico, backups/restauraciones (ahora también
**Telegram**), gestión de apps y, debajo, las 9 herramientas avanzadas. En la
terminal son las opciones **12 a 23** del menú principal.

### Backups y restauraciones

| Tipo | Carpeta | GUI | Terminal |
|---|---|---|---|
| Multimedia | `media_AAAAMMDD_HHMM` | BACKUP / REST. MULTIMEDIA | `--backup/--restore media` |
| WhatsApp | `whatsapp_AAAAMMDD_HHMM` | BACKUP / REST. WHATSAPP | `--backup/--restore whatsapp` |
| **Telegram** | `telegram_AAAAMMDD_HHMM` | **BACKUP / REST. TELEGRAM** | `--backup/--restore telegram` |
| APKs | `apps_AAAAMMDD_HHMM` | Pestaña Apps | `--backup-apps / --restore-apps` |

Telegram sin root guarda la multimedia detectada en rutas reales
(`/sdcard/Telegram`, `Android/data/org.telegram.messenger/...` y Telegram X); con
root copia `cache4.db` y `userconf.xml`. Telegram **no** genera copia local
cifrada como WhatsApp.

### 4 recomendadas + 5 complementos en el mismo menú

| Botón | Herramienta | Para qué sirve |
|---|---|---|
| UAD listar / UAD update | **UAD-ng** | Base de datos comunitaria de bloatware con niveles (*Recommended*, *Advanced*, *Expert*). |
| Ver pantalla | **scrcpy** | Mira y controla el teléfono; ideal para probar el tacto. |
| Analizar APK | **Androguard + Quark-Engine** | Permisos, componentes, firma y scoring con 281 reglas. |
| Neo Backup | **Neo Backup** | Backup de APK **+ datos** con root real. |
| Shizuku | **Shizuku** | Permisos de sistema vía ADB sin root permanente. |
| apktool | **apktool** | Decodifica recursos y manifiesto (JRE incluido). |
| jadx | **jadx** | Genera Java en `~/android_backups/decompile/`. |
| adbutils | **adbutils** | Serial, modelo, Android, SDK, batería y apps del usuario. |
| QuickADB | **QuickADB** | GUI ADB/Fastboot independiente (AppImage sin FUSE). |

El resultado de UAD, adbutils y análisis de APK se muestra en el panel
**Resultado de herramientas** del propio Inicio; `apktool` y `jadx` escriben en
`~/android_backups/decode/` y `/decompile/`. Todo es portable y se reinicia con
`./instalar-androtools.sh --user`.

**Licencias:** UAD-ng, Quark, Magisk y mtkclient son GPL; Neo Backup es AGPL.
Para distribuir Androtools con estos binarios hay que publicar el código y
respetar esas licencias. Para uso personal no hay restricción.

## Uso rápido

### Terminal

```bash
cd /home/master/androtools
./androtools.sh                 # menú interactivo
./androtools.sh --model
./androtools.sh --diagnostic
./androtools.sh --backup media
./androtools.sh --backup whatsapp
./androtools.sh --restore media
./androtools.sh --restore whatsapp
./androtools.sh --apps          # submenú de apps
./androtools.sh --detect-apps
./androtools.sh --backup-apps
./androtools.sh --restore-apps
./androtools.sh --wifi-enable
./androtools.sh --wifi-connect 192.168.1.25:5555
./androtools.sh --wifi-pair 192.168.1.25:37023 123456
./androtools.sh --wifi-status
./androtools.sh --wifi-disconnect
```

### Gráfica

```bash
cd /home/master/androtools
./lanzar-androtools.sh
```

Antes de abrir cualquier otra ventana, al primer inicio se muestra el
**asistente**, que primero pregunta el **método de depuración**:

- **Cable USB**: modo desarrollador → depuración USB → conectar cable → permiso
  RSA → probar conexión.
- **WiFi (inalámbrica)**: modo desarrollador → depuración inalámbrica → vincular
  con código (dos puertos) → alternativa `adb tcpip` por cable → probar conexión.

Según la opción elegida, el asistente muestra **solo los pasos correspondientes**.
El método se preselecciona con el dispositivo ya conectado y se muestra en el
estado superior (`ADB: OK · Cable (USB)` o `ADB: OK · WiFi`). La ventana principal
aparece recién después de cerrar el asistente. Se puede volver a abrir desde
**Asistente** en la barra superior.

Al pulsar **💬 BACKUP WHATSAPP** aparece primero una **guía específica** con los
pasos previos (copia local en WhatsApp, rutas cifradas, limitaciones de Android
12+ y cómo se restaura). Si cancelas, no se ejecuta el backup.

La consola inferior está **oculta por defecto**; el botón **Mostrar log / Ocultar
log** la despliega. Durante cualquier tarea aparece una **barra verde de 0% a
100%** que se cierra al terminar. La ventana se abre maximizada y usa los
**botones nativos del sistema** (minimizar / maximizar / cerrar) en la barra
de título; no hay un botón propio de maximizar. El maximize se aplica recién
después de realizar la ventana para evitar que el gestor recuerde una geometría
inválida al restaurar.

Orden de la barra superior: **Asistente → Estado ADB → Instalar ADB** a la
izquierda; **Mostrar log → 📂 Backups** a la derecha.

También hay un botón **📂 Backups** (barra superior y pestaña Inicio) que abre
`~/android_backups` con el gestor de archivos del sistema.

Pestañas:

- **Inicio**: diagnóstico, backups y restauraciones.
- **Apps**: lista, detector de malware/bloatware/ads, guardar/restaurar APKs.
- **Bloatware**: tabla visible con paquete, estado y **nivel** (alto = sistema,
  medio = usuario, bajo = ausente), contador `N de M instalados` y botón de
  eliminación.
- **Sensores**: tabla visible con cada sensor, su tipo, fabricante y **funciones**
  (rango, resolución, consumo, despierta pantalla, continuo), más el reinicio del
  framework.
- **Herramientas**: estado/instalación de ADB, exclusiones y **depuración por WiFi**
  (activar por USB, conectar IP:Puerto, vincular Android 11+ con código, estado y
  desconectar). Para Android 11+ usa **Asistente vinculación**: pide por separado
  el **puerto de vinculación** y el **puerto de conexión**, que son distintos.
- **Root / Avanzado**: probar `su`, activar `adb root` (root superficial),
  backup completo de WhatsApp con root, bloatware con root, conceder/revocar
  permisos avanzados y flujo **Magisk / bootloader** sem automático
  (descargar Magisk, guía de firmware por marca, reiniciar a bootloader,
  consultar estado, instalar APK, flashear boot parcheado).

El root **no es universal**: no existe un exploit único que funcione en cualquier
modelo/versión. Magisk requiere desbloquear el bootloader (borra el teléfono),
conseguir el `boot.img` exacto del firmware, parchearlo con la app Magisk y
flashearlo. Androtools ejecuta y guía esos pasos, pero no puede generar un
`boot.img` válido ni garantizar el resultado.

La barra de progreso se actualiza durante el análisis y el copiado de APKs.

**Feedback visual en todos los botones de acción:** al ejecutar cualquier tarea
aparece la barra verde de 0% a 100%; al terminar, el botón se pinta de **verde**
si la operación tuvo éxito o de **rojo** si falló (el tooltip indica
`Resultado: OK` o `Resultado: falló`). Aplica a Inicio, Apps, Bloatware,
Sensores, Herramientas, WiFi y a todos los botones de **Root / Avanzado**,
incluido **Activar adb root (superficial)**: si `adb root` se activa queda verde
y si no, rojo.

El botón **DIAGNÓSTICO** muestra el informe completo en un **panel visible** de
la pestaña Inicio (modelo, Android/SDK, batería, temperaturas, carga, cámaras y
sensores), además del resumen en la barra de estado. No depende de tener el log
desplegado.

**No hay auto-diagnóstico al abrir.** Solo se muestra el estado de conexión en
la parte superior: `ADB: OK` en **verde** cuando hay un dispositivo conectado,
tanto por **cable** como por **WiFi** (depuración inalámbrica); `ADB: sin
dispositivo` en amarillo si no hay ninguno, y `ADB: falta` en rojo si no está el
ADB portable. El estado se actualiza solo cada 5 segundos.

El diagnóstico completo (modelo, Android/SDK, batería, temperatura, estado de
carga) se ejecuta **solo si pulsas el botón DIAGNÓSTICO**. La salud/ciclos de
batería se informa como no disponible: Android no la expone por ADB.

## Backups

```
~/android_backups/
├── media_YYYYmmdd_HHMM/     → fotos, vídeos, música, SMS
├── whatsapp_YYYYmmdd_HHMM/  → multimedia + whatsapp.ab + copias cifradas
├── telegram_YYYYmmdd_HHMM/  → multimedia + telegram.ab + DB si hay root
├── apps_YYYYmmdd_HHMM/      → APKs de las apps seleccionadas
├── apps_exclude.txt         → apps que NO se guardan por defecto
└── auditoria_apps_*.txt     → informe del detector
```

## Selección de apps (backup y eliminación)

Ambas interfaces permiten elegir **qué apps exactas** se procesan.

### GUI

- **Apps**: pulsa *Listar apps* o *Detectar…*. La tabla tiene una columna `✓`.
  Marca las apps deseadas y pulsa **Guardar APKs seleccionadas**. También hay
  *Seleccionar todas* y *Quitar selección*. La selección manual manda sobre
  `apps_exclude.txt`.
- **Bloatware**: pulsa *Listar y medir nivel*, marca solo las instaladas que
  quieres quitar y pulsa **Eliminar seleccionadas**. Aparece un diálogo de
  confirmación con los paquetes; al terminar, las eliminadas pasan a
  *No instalada* en la tabla. Hay un botón para seleccionar todas las
  instaladas y otro para quitar la selección.

### Terminal

- Menú **Apps** opción **3**: *Guardar APKs seleccionadas* (por números, `todo`
  o `cancelar`); opción **4** guarda todas respetando exclusiones.
- Menú principal opción **7**: *Eliminar bloatware seleccionadas* (por números);
  opción **24** elimina toda la bloatware con confirmación.
- CLI: `--backup-apps-selected pkg1 pkg2 ...` y
  `--remove-bloat-selected pkg1 pkg2 ...`.

Las eliminaciones usan `pm uninstall -k --user 0`; las apps protegidas por el
fabricante se reportan como fallidas y no afectan al resto.

## Paquetes e instalación

- `.deb` para Ubuntu/Debian/Mint: `sudo dpkg -i dist/androtools_5.3.1_amd64.deb`.
- `.rpm` para Fedora/RHEL/openSUSE: `sudo dnf install dist/androtools-5.3.1-1.x86_64.rpm`.
- **AppImage** (equivalente a un `.dmg`): `dist/Androtools-5.3.1-x86_64.AppImage`,
  doble clic y se abre sin instalar. Para que quede en el menú como en Mac:
  `./instalar-appimage.sh` (lo copia a `~/Applications` y crea el lanzador).
- Generarlos: `python3 empaquetar.py`. Detalles en `EMPAQUETADO.md`.
- La GUI tiene un botón **📨 Telegram** y la CLI muestra el contacto en el banner.

## Notas

- `adb backup` está bloqueado en Android 12+: se descartan los `.ab` vacíos.
- Sin root se copian las copias cifradas de WhatsApp (`msgstore*.crypt*`); la
  restauración final se hace desde la app de WhatsApp.
- Con root (`su`) se copian/restauran `msgstore.db` y `wa.db` por ADB.
- Quitar apps del sistema puede anular la garantía.
