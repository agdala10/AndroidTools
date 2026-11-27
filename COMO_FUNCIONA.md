# Cómo funciona Androtools (paso a paso)

**Powered by Agdala 2026** · Telegram: https://t.me/Agdala10 · Café: agdala.sv@gmail.com

Androtools es una herramienta portable para Linux que habla con tu Android
mediante ADB/Fastboot incluidos. Tiene dos caras del mismo motor:

- **GUI** (`androtools_gui.py`): interfaz GTK3 con pestañas Inicio, Apps,
  Bloatware, Sensores, Herramientas y Root / Avanzado.
- **CLI** (`androtools.sh`): menú de colores o `whiptail`, con los mismos
  comandos y opciones `--flags`.

No instala nada en el sistema: los binarios y las herramientas viven dentro del proyecto.

---

## 1. Instalar

### Opción A: AppImage (la más fácil, estilo `.dmg`)

```bash
chmod +x Androtools-5.3.1-x86_64.AppImage
./Androtools-5.3.1-x86_64.AppImage        # doble clic también funciona
```

Para dejarlo en el menú como en Mac:

```bash
~/androtools/instalar-appimage.sh
# lo copia a ~/Applications/Androtools.AppImage y crea el lanzador
```

Si tu distro no monta AppImages: `./Androtools-5.3.1-x86_64.AppImage --appimage-extract-and-run`.

### Opción B: paquete nativo

```bash
sudo dpkg -i androtools_5.3.1_amd64.deb            # Ubuntu/Debian/Mint
sudo dnf install androtools-5.3.1-1.x86_64.rpm     # Fedora/RHEL/openSUSE
```

Crea los comandos `androtools` (GUI) y `androtools-cli` (terminal); el motor
queda en `/opt/androtools`.

### Opción C: desde el código

```bash
git clone https://github.com/agdala10/AndroidTools.git
cd AndroidTools
./instalar-androtools.sh --user
```

Genera los paquetes tú mismo con `python3 empaquetar.py`. Detalles en
`EMPAQUETADO.md`.

---

## 2. Conectar el teléfono

1. En el Android: **Ajustes → Información del teléfono → Toca 7 veces "Número de compilación"**.
2. **Opciones de desarrollador → Depuración USB** (y *Depuración inalámbrica* si usarás WiFi).
3. Conecta el cable y acepta el diálogo **"Permitir depuración USB"** (huella RSA).
4. En Androtools pulsa **Asistente** y elige:
   - **Cable**: verifica `adb devices`.
   - **WiFi / Android 11+**: `adb pair IP:PUERTO_PAIR` y luego
     `adb connect IP:PUERTO_CONNECT` (son puertos distintos).

La cabecera muestra `ADB: OK` en verde **solo si hay un dispositivo
autorizado**. No hay auto-diagnóstico al abrir: el diagnóstico completo
(modelo, Android/SDK, batería, temperatura) se ejecuta al pulsar **DIAGNÓSTICO**.

---

## 3. Hacer un backup

En la pestaña **Inicio** elige el tipo; cada copia es independiente:

| Tipo | Qué guarda |
|---|---|
| Multimedia | Fotos, vídeos, música y SMS |
| WhatsApp | Multimedia, copias cifradas `msgstore*.crypt*` y `whatsapp.ab` si no está vacío |
| Telegram | Multimedia de `Android/data/org.telegram.messenger/files/Telegram`; con root también `cache4.db` y `userconf.xml` |
| APKs | Los paquetes que selecciones, con `packages.txt` y las APKs originales |

Destino: `~/android_backups/<tipo>_YYYYmmdd_HHMM/`.

### Elegir apps concretas

- **GUI → Apps**: *Listar apps* o *Detectar…* → marca la columna **✓** →
  **Guardar APKs seleccionadas**. Hay *Seleccionar todas* y *Quitar selección*.
  La selección manual manda sobre `apps_exclude.txt`.
- **Terminal → menú Apps opción 3**: escribe números (`1,3,7`), `todo` o `cancelar`.
- **CLI**:

```bash
androtools-cli --backup-apps-selected com.whatsapp org.telegram.messenger
```

Los `.ab` de 0 bytes se descartan: Android 12+ bloquea `adb backup`, así que
se prefiere la copia de los archivos cifrados.

---

## 4. Restaurar

Cada tipo tiene su propio botón / comando:

```bash
androtools-cli --restore-media
androtools-cli --restore-whatsapp
androtools-cli --restore-telegram
androtools-cli --restore-apps
```

Se elige la carpeta con fecha más reciente. WhatsApp sin root termina la
restauración desde la propia app de WhatsApp; con root se copian
`msgstore.db` y `wa.db` a `/data/data/com.whatsapp/databases`.

---

## 5. Detectar bloatware / malware / ads

Es una **heurística**, no un antivirus de firmas:

```bash
androtools-cli --detect-apps
```

Genera `~/android_backups/auditoria_apps_*.txt` con niveles **ALTO / MEDIO /
BAJO** y motivos. En la GUI se pinta la tabla con esos niveles.

### Eliminar solo lo marcado

- **GUI → Bloatware**: *Listar y medir nivel*, marca las instaladas, pulsa
  **🗑 Eliminar seleccionadas** y confirma en el diálogo. Las eliminadas pasan
  a *No instalada*.
- **Terminal → menú principal opción 7**: selección por números.
- **CLI**:

```bash
androtools-cli --remove-bloat-selected com.foo.bloat com.bar.ads
```

Se usa `pm uninstall -k --user 0`. Las apps protegidas por el fabricante se
reportan como fallidas y no detienen el resto. La opción **24** del menú (o
`--remove-bloat`) elimina TODA la lista conocida y pide confirmación.

---

## 6. Sensores táctiles

Pestaña **Sensores** → *Listar sensores* muestra
`Sensor | Tipo | Fabricante | Funciones`. Si tras cambiar pantalla/digitizador
el tacto falla, pulsa **Reiniciar framework**. Desde CLI:

```bash
androtools-cli --force-sensor-restart --reactivate-sensors
```

El orden importa: el flag va **antes** de la acción.

---

## 7. Root y avanzado

El root **no es universal**: depende de modelo, región, build y estado del
bootloader. El flujo es semiautomático con Magisk:

1. Obtén el `boot.img` exacto de tu firmware.
2. Párchelo con Magisk y flashing por Fastboot.
3. Verifica `su -c id` → `uid=0`.

Con root disponible la GUI habilita: backup/root de WhatsApp, bloatware en
`/data`, `pm grant/revoke`, bootloader y el asistente de Magisk.

---

## 8. Herramientas integradas (menú principal, no pestaña Extras)

Cuatro recomendadas: **UAD-ng**, **scrcpy**, **Androguard + Quark** y
**Neo Backup**. Cinco complementos: **Shizuku**, **apktool**, **jadx**,
**adbutils** y **QuickADB**.

```bash
androtools-cli --tool-uad-list
androtools-cli --tool-scrcpy
androtools-cli --tool-analyze-apk
androtools-cli --tool-neo
androtools-cli --tool-shizuku
androtools-cli --tool-apktool
androtools-cli --tool-jadx
androtools-cli --tool-adbutils
androtools-cli --tool-quickadb
```

Todas son portables y viven en `tools/extras/`. `adb_status.py` lo comparten
GUI y terminal.

---

## 9. Feedback visual

- Barra verde de **0 a 100 %** que se cierra al terminar.
- Botones con borde verde (éxito) o rojo (fallo) y texto explicativo.
- Consola inferior ocultable con **Mostrar log**.
- Cada tarea deja un resumen en la barra de estado.

---

## 10. Problemas frecuentes

| Síntoma | Solución |
|---|---|
| `ADB: sin dispositivo` | Acepta la huella RSA y comprueba `adb devices`. |
| `adb backup` crea 0 bytes | Normal en Android 12+; se usan las copias cifradas. |
| Una app no se desinstala | Protegida por el fabricante; se marca como fallida. |
| No abre la GUI | Instala `python3-gi` y `gir1.2-gtk-3.0`. |
| AppImage no monta | `--appimage-extract-and-run`. |

---

¿Dudas? Escríbeme por **https://t.me/Agdala10**.
