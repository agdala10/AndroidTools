#!/usr/bin/env bash
# ------------------------------------------------------------
# Androtools – Backup + Diagnostic + Remove
# Powered by Agdala Android App Backup and Remove
# v5 – ADB/Fastboot PORTABLE dentro de la carpeta del proyecto
# ------------------------------------------------------------

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TOOLS_DIR="${SCRIPT_DIR}/tools/platform-tools"

# Si ya existe la versión portable, la ponemos PRIMERO en el PATH.
if [[ -x "${TOOLS_DIR}/adb" ]]; then
    export PATH="${TOOLS_DIR}:${PATH}"
fi

ASSUME_YES=0
FORCE_SENSOR_RESTART=0
DEVICE_READY=0
BACKUP_BASE="${HOME}/android_backups"
MAGISK_APK="${SCRIPT_DIR}/tools/Magisk.apk"
EXTRAS_DIR="${SCRIPT_DIR}/tools/extras"

# JRE portable para apktool/jadx (no dependemos del sistema).
if [[ -x "${EXTRAS_DIR}/jre/bin/java" ]]; then
    export PATH="${EXTRAS_DIR}/jre/bin:${PATH}"
fi

# ---------- Colores ANSI ----------
RED=$'\033[1;31m'
GREEN=$'\033[1;32m'
YELLOW=$'\033[1;33m'
CYAN=$'\033[1;36m'
WHITE=$'\033[1;37m'
RESET=$'\033[0m'

# ---------- Helpers ----------
log()     { printf '%b\n' "${CYAN}[INFO]${RESET} $*"; }
success() { printf '%b\n' "${GREEN}[OK]${RESET} $*"; }
warn()    { printf '%b\n' "${YELLOW}[WARN]${RESET} $*"; }
error()   { printf '%b\n' "${RED}[ERROR]${RESET} $*" >&2; exit 1; }
pause()   { printf '%b\n' "\n${CYAN}Presiona Enter para volver al menú...${RESET}"; read -r _ || true; }

banner() {
    printf '%b\n' "${CYAN}==================================================================${RESET}"
    printf '%b\n' "${GREEN}  ANDROTOOLS${RESET}"
    printf '%b\n' "${YELLOW}  Powered by Agdala Android App Backup and Remove${RESET}"
    printf '%b\n' "${YELLOW}  Powered by Agdala 2026${RESET}"
    printf '%b\n' "${WHITE}  Invítame a una taza de café: agdala.sv@gmail.com${RESET}"
    printf '%b\n' "${CYAN}  Telegram: https://t.me/Agdala10${RESET}"
    printf '%b\n' "${CYAN}  Proyecto: ${SCRIPT_DIR}${RESET}"
    printf '%b\n' "${CYAN}  Tools portable: ${TOOLS_DIR}${RESET}"
    printf '%b\n' "${CYAN}==================================================================${RESET}"
}

adb_shell() { adb shell "$@" 2>/dev/null || true; }

# ---------- TOOLS PORTABLE ----------
platform_os() {
    case "$(uname -s)" in
        Linux*)   printf 'linux' ;;
        Darwin*)  printf 'darwin' ;;
        MINGW*|MSYS*|CYGWIN*) printf 'windows' ;;
        *) error "Sistema operativo no soportado para descarga automática." ;;
    esac
}

setup_tools() {
    local os url zip
    os=$(platform_os)

    case "$os" in
        linux)   url="https://dl.google.com/android/repository/platform-tools-latest-linux.zip" ;;
        darwin)  url="https://dl.google.com/android/repository/platform-tools-latest-darwin.zip" ;;
        windows) url="https://dl.google.com/android/repository/platform-tools-latest-windows.zip" ;;
    esac

    command -v curl >/dev/null 2>&1 || command -v wget >/dev/null 2>&1 || \
        error "Necesitas curl o wget para descargar platform-tools."
    command -v unzip >/dev/null 2>&1 || error "Necesitas unzip para extraer platform-tools."

    mkdir -p "${SCRIPT_DIR}/tools"
    zip="${SCRIPT_DIR}/tools/platform-tools-latest-${os}.zip"

    log "Descargando platform-tools (${os})..."
    log "URL: $url"
    if command -v curl >/dev/null 2>&1; then
        curl -fL --retry 3 -o "$zip" "$url"
    else
        wget -q -O "$zip" "$url"
    fi

    log "Extrayendo en ${SCRIPT_DIR}/tools ..."
    unzip -oq "$zip" -d "${SCRIPT_DIR}/tools"

    [[ -d "$TOOLS_DIR" ]] || error "No se encontró ${TOOLS_DIR} tras la extracción."

    find "$TOOLS_DIR" -maxdepth 1 -type f -exec chmod +x {} \; 2>/dev/null || true

    export PATH="${TOOLS_DIR}:${PATH}"

    log "Versión instalada:"
    "$TOOLS_DIR/adb" version | head -n1
    [[ -x "$TOOLS_DIR/fastboot" ]] && "$TOOLS_DIR/fastboot" version | head -n1 || true

    success "ADB y Fastboot portables listos en:"
    success "  ${TOOLS_DIR}/adb"
    success "  ${TOOLS_DIR}/fastboot"
    log "El ZIP se conservó en: $zip"
    log "Si tu CPU es ARM/Linux y el binario no arranca, instala una versión compilada para arm64."
}

download_magisk() {
    local api="https://api.github.com/repos/topjohnwu/Magisk/releases/latest"
    mkdir -p "${SCRIPT_DIR}/tools"
    log "Consultando último release de Magisk..."
    local info name url
    info=$(curl -fsSL "$api" 2>/dev/null || true)
    [[ -n "$info" ]] || error "No se pudo consultar GitHub."
    name=$(printf '%s' "$info" | python3 -c \
        'import json,sys; d=json.load(sys.stdin); print(next(a["name"] for a in d["assets"] if a["name"].startswith("Magisk-") and a["name"].endswith(".apk")))' 2>/dev/null || true)
    url=$(printf '%s' "$info" | python3 -c \
        'import json,sys; d=json.load(sys.stdin); print(next(a["browser_download_url"] for a in d["assets"] if a["name"].startswith("Magisk-") and a["name"].endswith(".apk")))' 2>/dev/null || true)
    [[ -n "$url" ]] || error "No se encontró el APK en el release."
    log "Descargando $name ..."
    curl -fL --retry 3 -o "${SCRIPT_DIR}/tools/${name}.part" "$url"
    mv "${SCRIPT_DIR}/tools/${name}.part" "$MAGISK_APK"
    success "Magisk guardado en: $MAGISK_APK"
}

tools_status() {
    if [[ -x "${TOOLS_DIR}/adb" ]]; then
        printf '%b\n' "${GREEN}[OK]${RESET} ADB portable: ${TOOLS_DIR}/adb"
        "$TOOLS_DIR/adb" version | head -n1 || true
    else
        printf '%b\n' "${YELLOW}[--]${RESET} ADB portable NO instalado. Usa opción 9 o --setup-tools."
    fi
}

# ---------- Dispositivo ----------
device_list() { adb devices 2>/dev/null | awk '$2 == "device" {print $1}' || true; }

require_device() {
    if ! command -v adb >/dev/null 2>&1; then
        warn "ADB no encontrado. Ejecuta la opción 9 del menú o: $0 --setup-tools"
        return 1
    fi
    local devices
    devices=$(device_list)
    if [[ -z "$devices" ]]; then
        warn "No hay dispositivo autorizado. Activa Depuración USB y acepta el permiso RSA."
        return 1
    fi
    log "Dispositivo conectado: $devices"
}

check_adb() { require_device || error "No se puede continuar sin un dispositivo Android conectado."; }

need_device() {
    if [[ $DEVICE_READY -eq 0 ]]; then
        check_adb
        DEVICE_READY=1
    fi
}

# ---------- Depuración por WiFi ----------
wifi_ip() {
    local out ip
    out=$(adb_shell ip -f inet addr show wlan0 2>/dev/null || true)
    ip=$(printf '%s\n' "$out" | grep -o 'inet [0-9][0-9.]*' | awk '{print $2}' | head -n1 || true)
    [[ -n "$ip" ]] || {
        out=$(adb_shell ifconfig wlan0 2>/dev/null || true)
        ip=$(printf '%s\n' "$out" | grep -o 'inet [0-9][0-9.]*' | awk '{print $2}' | head -n1 || true)
    }
    [[ -n "$ip" ]] || {
        ip=$(adb_shell getprop dhcp.wlan0.ipaddress 2>/dev/null | tr -d '\r' || true)
    }
    printf '%s\n' "$ip"
}

wifi_enable() {
    need_device
    log "Reiniciando adbd en TCP/IP puerto 5555..."
    adb tcpip 5555 || error "No se pudo activar adb tcpip."
    sleep 1
    local ip
    ip=$(wifi_ip)
    if [[ -z "$ip" ]]; then
        warn "No se detectó la IP de wlan0. Conecta manualmente con: $0 --wifi-connect IP:5555"
        return 0
    fi
    log "IP detectada: $ip"
    log "Conectando por WiFi..."
    adb connect "${ip}:5555" || warn "No se pudo conectar a ${ip}:5555"
    adb devices
    success "Depuración por WiFi activada en ${ip}:5555"
}

wifi_connect() {
    local target="${1:-}"
    [[ -n "$target" ]] || error "Uso: $0 --wifi-connect IP:PUERTO  (ej. 192.168.1.25:5555)"
    log "Conectando a $target ..."
    adb connect "$target" || error "No se pudo conectar a $target"
    adb devices
    success "Conectado por WiFi: $target"
}

wifi_pair() {
    local target="${1:-}" code="${2:-}"
    [[ -n "$target" && -n "$code" ]] || error "Uso: $0 --wifi-pair IP:PUERTO CODIGO"
    log "Vinculando con $target (Android 11+)..."
    adb pair "$target" "$code" || error "No se pudo vincular. Revisa el código y el puerto de vinculación."
    success "Vinculado con $target"
    log "Ahora conecta con: $0 --wifi-connect IP:PUERTO_CONEXION"
}

wifi_disconnect() {
    local target="${1:-}"
    if [[ -n "$target" ]]; then
        adb disconnect "$target" || true
    else
        adb disconnect || true
    fi
    success "Desconectado por WiFi."
}

wifi_status() {
    log "Dispositivos ADB:"
    adb devices
    local ip
    ip=$(wifi_ip 2>/dev/null || true)
    [[ -n "$ip" ]] && log "IP actual del teléfono (wlan0): $ip"
}

# ---------- Modelo ----------
detect_model() {
    local manu model
    manu=$(adb_shell getprop ro.product.manufacturer | tr -d '\r')
    model=$(adb_shell getprop ro.product.model | tr -d '\r')
    printf '%s %s\n' "$manu" "$model" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//'
}

# ---------- Utilidad backups ----------
latest_backup() {
    local prefix="$1"
    find "$BACKUP_BASE" -mindepth 1 -maxdepth 1 -type d -name "${prefix}_*" \
        -printf '%T@\t%p\n' 2>/dev/null | sort -nr | head -n1 | cut -f2- || true
}

# Un .ab de menos de 512 bytes es un archivo vacío generado por adb backup bloqueado
ab_size_ok() {
    local f="$1" s
    [[ -f "$f" ]] || return 1
    s=$(wc -c < "$f" | tr -d '[:space:]')
    (( s > 512 ))
}

remote_dir_exists() {
    local out
    out=$(adb shell "test -d \"$1\" && echo yes" 2>/dev/null || true)
    [[ "$out" == *yes* ]]
}

# Rutas reales de WhatsApp según versión de Android / almacenamiento scoped
WHATSAPP_PATHS=(
    "/sdcard/Android/media/com.whatsapp/WhatsApp"
    "/sdcard/WhatsApp"
    "/storage/emulated/0/Android/media/com.whatsapp/WhatsApp"
    "/storage/emulated/0/WhatsApp"
)

# Rutas reales de Telegram y Telegram X (Android 11+ usa almacenamiento scoped)
TELEGRAM_PATHS=(
    "/sdcard/Telegram"
    "/storage/emulated/0/Telegram"
    "/sdcard/Android/data/org.telegram.messenger/files/Telegram"
    "/storage/emulated/0/Android/data/org.telegram.messenger/files/Telegram"
    "/sdcard/Android/media/org.telegram.messenger/Telegram"
    "/sdcard/Android/data/org.thunderdog.challegram/files/Telegram"
)

# ADB con su (solo si el dispositivo está rooteado)
adb_su() {
    local cmd="$1"
    if command -v timeout >/dev/null 2>&1; then
        timeout 8 adb shell "su -c '$cmd'" 2>/dev/null || true
    else
        adb shell "su -c '$cmd'" 2>/dev/null || true
    fi
}

has_root() {
    local out
    out=$(adb_su "id")
    [[ "$out" == *"uid=0"* ]]
}

# ---------- Apps del usuario ----------
EXCLUDE_FILE="${BACKUP_BASE}/apps_exclude.txt"

third_party_packages() {
    local raw
    raw=$(adb shell pm list packages -3 2>/dev/null || true)
    printf '%s\n' "$raw" | sed 's/^package://' | tr -d '\r' | sort
}

is_excluded() {
    local pkg="$1"
    [[ -f "$EXCLUDE_FILE" ]] || return 1
    grep -Fxq -- "$pkg" "$EXCLUDE_FILE"
}

app_permissions() {
    local pkg="$1" raw
    raw=$(adb shell dumpsys package "$pkg" 2>/dev/null || true)
    printf '%s\n' "$raw" | grep -o 'android\.permission\.[A-Z_]*' | sort -u || true
}

# ---------- Bloatware ----------
_in_pm_list() {
    local flag="$1" pkg="$2" list line
    list=$(adb shell pm list packages $flag 2>/dev/null || true)
    while IFS= read -r line; do
        [[ "$line" == "package:${pkg}" ]] && return 0
    done <<< "$list"
    return 1
}

is_installed() { _in_pm_list "" "$1"; }
is_system()    { _in_pm_list "-s" "$1"; }

BLOATWARE=(
    "com.facebook.katana"
    "com.facebook.services"
    "com.google.android.apps.youtube.kids"
    "com.google.android.apps.wellbeing"
    "com.samsung.android.app.spage"
    "com.samsung.android.game.gametools"
    "com.huawei.android.tips"
    "com.oppo.quicksearchbox"
    "com.miui.analytics"
    "com.miui.bugreport"
)

# ---------- Diagnóstico ----------
diagnostic() {
    need_device
    log "Detectando modelo automáticamente..."
    local model android sdk
    model=$(detect_model)
    android=$(adb_shell getprop ro.build.version.release | tr -d '\r')
    sdk=$(adb_shell getprop ro.build.version.sdk | tr -d '\r')
    log "Modelo detectado: ${GREEN}${model}${RESET}"
    log "Android detectado: ${GREEN}${android}${RESET} (SDK ${sdk})"

    log "Leyendo batería, thermal, cámara, audio y sensores..."
    local battery thermal cameras_out audio_out sensors_out
    battery=$(adb_shell dumpsys battery)
    thermal=$(adb_shell dumpsys thermalservice)
    cameras_out=$(adb_shell dumpsys media.camera)
    audio_out=$(adb_shell dumpsys audio)
    sensors_out=$(adb_shell dumpsys sensorservice)

    local bat_level bat_temp screen_temp device_temp charge_usb charge_ac charge_wireless
    bat_level=$(awk '/^[[:space:]]*level:/{print $2; exit}' <<< "$battery")
    bat_temp=$(awk '/^[[:space:]]*temperature:/{print $2; exit}' <<< "$battery")
    bat_level=${bat_level:-0}
    bat_temp=${bat_temp:-0}

    screen_temp=$(printf '%s\n' "$thermal" | grep -i 'display' | head -n1 | grep -o '[0-9]\+' | head -n1 || true)
    device_temp=$(printf '%s\n' "$thermal" | grep -o '[0-9]\+' | head -n1 || true)
    charge_usb=$(awk '/USB powered:/{print $3; exit}' <<< "$battery")
    charge_ac=$(awk '/AC powered:/{print $3; exit}' <<< "$battery")
    charge_wireless=$(awk '/Wireless powered:/{print $3; exit}' <<< "$battery")
    charge_usb=${charge_usb:-false}
    charge_ac=${charge_ac:-false}
    charge_wireless=${charge_wireless:-false}

    local cam_count sensor_count speaker_line
    cam_count=$(printf '%s\n' "$cameras_out" | grep -c -i 'Camera ID' || true)
    sensor_count=$(printf '%s\n' "$sensors_out" | grep -c -i 'sensor' || true)
    speaker_line=$(printf '%s\n' "$audio_out" | grep -i -m1 'speaker' | head -n1 || true)

    printf '%b\n' "\n${CYAN}=== Informe de diagnóstico (${model}) ===${RESET}"
    printf '%b\n' "${GREEN}Android:${RESET}              ${android:-desconocido} (SDK ${sdk:-?})"
    printf '%b\n' "${GREEN}Nivel de batería:${RESET}     ${bat_level} %"
    printf '%b\n' "${GREEN}Temp. batería:${RESET}        $((bat_temp / 10)).$((bat_temp % 10)) °C"
    printf '%b\n' "${YELLOW}Salud de batería:${RESET}     no disponible vía ADB (Android no expone ciclos/salud)"
    if [[ -n "$screen_temp" ]]; then
        printf '%b\n' "${GREEN}Temp. pantalla:${RESET}       ${screen_temp} °C"
    elif [[ -n "$device_temp" ]]; then
        printf '%b\n' "${GREEN}Temp. dispositivo:${RESET}    ${device_temp} °C (thermal)"
    else
        printf '%b\n' "${YELLOW}Temp. dispositivo:${RESET}    no reportada por este modelo"
    fi
    printf '%b\n' "${GREEN}Carga USB:${RESET}             ${charge_usb}"
    printf '%b\n' "${GREEN}Carga AC:${RESET}              ${charge_ac}"
    printf '%b\n' "${GREEN}Carga inalámbrica:${RESET}     ${charge_wireless}"
    printf '%b\n' "${GREEN}Cámaras detectadas:${RESET}    ${cam_count}"
    printf '%b\n' "${GREEN}Sensores reportados:${RESET}   ${sensor_count}"
    printf '%b\n' "${GREEN}Audio (speaker):${RESET}       ${speaker_line:-sin dato}"

    (( bat_temp > 450 )) && warn "Batería caliente (>45 °C): revisa cargador y apps en segundo plano."
    (( bat_level > 0 && bat_level < 15 )) && warn "Batería baja (<15 %)."
    [[ "$charge_usb" == "false" && "$charge_ac" == "false" && "$charge_wireless" == "false" ]] && \
        warn "No se detecta carga activa. Prueba otro cable/cargador/puerto."
    (( cam_count == 0 )) && warn "No se listaron cámaras: revisa permisos o fallo de cámara."
    (( sensor_count == 0 )) && warn "No se listaron sensores: posible fallo tras cambio de pantalla."

    printf '%b\n' "${CYAN}============================================================${RESET}"
}

# ---------- BACKUP 1: multimedia ----------
backup_media() {
    need_device
    mkdir -p "$BACKUP_BASE"
    local ts="${1:-$(date +%Y%m%d_%H%M)}"
    local dst="${BACKUP_BASE}/media_${ts}"
    mkdir -p "$dst/photos" "$dst/videos" "$dst/music" "$dst/sms"

    log "[MEDIA] Destino: $dst"

    log "[MEDIA] Respaldando fotos..."
    adb pull "/sdcard/DCIM/Camera/." "$dst/photos/" >/dev/null 2>&1 || warn "Sin fotos en DCIM/Camera."
    log "[MEDIA] Respaldando vídeos..."
    adb pull "/sdcard/Movies/." "$dst/videos/" >/dev/null 2>&1 || warn "Sin vídeos en Movies."
    log "[MEDIA] Respaldando música..."
    adb pull "/sdcard/Music/." "$dst/music/" >/dev/null 2>&1 || warn "Sin música en Music."

    log "[MEDIA] Respaldando SMS/MMS..."
    local tmp_sms="${dst}/sms/messaging.ab.tmp"
    rm -f "$tmp_sms" "$dst/sms/messaging.ab"
    if adb backup -f "$tmp_sms" -noapk -nosystem com.android.messaging >/dev/null 2>&1 && ab_size_ok "$tmp_sms"; then
        mv "$tmp_sms" "$dst/sms/messaging.ab"
        success "[MEDIA] Backup de mensajes guardado (messaging.ab)."
    else
        rm -f "$tmp_sms" "$dst/sms/messaging.ab"
        warn "[MEDIA] adb backup no disponible o vacío (Android 12+). Guardando consulta de texto."
        adb_shell content query --uri content://sms/ > "$dst/sms/sms.txt" 2>/dev/null || \
            warn "[MEDIA] No se pudo consultar content://sms/."
    fi

    success "[MEDIA] Backup completado en: $dst"
}

# ---------- BACKUP 2: WhatsApp ----------
backup_whatsapp() {
    need_device
    mkdir -p "$BACKUP_BASE"
    local ts="${1:-$(date +%Y%m%d_%H%M)}"
    local dst="${BACKUP_BASE}/whatsapp_${ts}"
    mkdir -p "$dst/files"

    log "[WHATSAPP] Destino: $dst"

    log "[WHATSAPP] Buscando ruta real de multimedia..."
    local wa_path="" p
    for p in "${WHATSAPP_PATHS[@]}"; do
        if remote_dir_exists "$p"; then
            wa_path="$p"
            break
        fi
    done

    if [[ -n "$wa_path" ]]; then
        log "[WHATSAPP] Origen encontrado: $wa_path"
        adb pull "${wa_path}/." "$dst/files/" >/dev/null 2>&1 || warn "[WHATSAPP] Falló al copiar desde $wa_path"
        printf '%s\n' "$wa_path" > "$dst/origin.txt"
    else
        warn "[WHATSAPP] No se encontró carpeta multimedia en rutas conocidas:"
        printf '%s\n' "${WHATSAPP_PATHS[@]}" | sed 's/^/    /'
    fi

    log "[WHATSAPP] Buscando copia local cifrada (msgstore*.crypt12/14/15)..."
    local crypt_count
    crypt_count=$(find "$dst/files" -type f -name 'msgstore*.crypt*' 2>/dev/null | wc -l | tr -d '[:space:]')
    if (( crypt_count > 0 )); then
        success "[WHATSAPP] $crypt_count copia(s) cifrada(s) incluida(s) en Databases/."
    else
        warn "[WHATSAPP] No hay copia local cifrada. Actívala en WhatsApp → Ajustes → Chats → Copia de seguridad local."
    fi

    log "[WHATSAPP] Intentando adb backup de la app..."
    local tmp_wa="${dst}/whatsapp.ab.tmp"
    rm -f "$tmp_wa" "$dst/whatsapp.ab"
    if adb backup -f "$tmp_wa" -noapk -nosystem com.whatsapp >/dev/null 2>&1 && ab_size_ok "$tmp_wa"; then
        mv "$tmp_wa" "$dst/whatsapp.ab"
        success "[WHATSAPP] Base de datos guardada (whatsapp.ab)."
    else
        rm -f "$tmp_wa" "$dst/whatsapp.ab"
        warn "[WHATSAPP] adb backup bloqueado/vacío (normal en Android 12+). Se usan las rutas alternativas."
    fi

    log "[WHATSAPP] Verificando root para copiar la DB sin cifrar por adb..."
    if has_root; then
        mkdir -p "$dst/root_databases"
        adb_su "mkdir -p /sdcard/agdala_wa_root"
        adb_su "cp /data/data/com.whatsapp/databases/msgstore.db /sdcard/agdala_wa_root/msgstore.db"
        adb_su "cp /data/data/com.whatsapp/databases/wa.db /sdcard/agdala_wa_root/wa.db"
        adb pull "/sdcard/agdala_wa_root/." "$dst/root_databases/" >/dev/null 2>&1 || \
            warn "[WHATSAPP] Falló el pull de DBs root."
        adb_su "rm -rf /sdcard/agdala_wa_root"
        local root_count
        root_count=$(find "$dst/root_databases" -type f 2>/dev/null | wc -l | tr -d '[:space:]')
        (( root_count > 0 )) && success "[WHATSAPP] $root_count DB(s) sin cifrar copiadas vía adb+su."
    else
        log "[WHATSAPP] Sin root: no se puede leer /data/data/com.whatsapp por adb."
    fi

    local file_count
    file_count=$(find "$dst/files" -type f 2>/dev/null | wc -l | tr -d '[:space:]')
    if (( file_count > 0 )) || [[ -f "$dst/whatsapp.ab" ]]; then
        success "[WHATSAPP] Backup con datos en: $dst (archivos: $file_count, cifradas: $crypt_count)"
    else
        warn "[WHATSAPP] ATENCIÓN: el backup quedó vacío. Activa la copia local en WhatsApp o usa un dispositivo rooteado."
    fi
}

backup_all() {
    local ts
    ts=$(date +%Y%m%d_%H%M)
    backup_media "$ts"
    backup_whatsapp "$ts"
}

# ---------- RESTAURACIÓN 1: multimedia ----------
restore_media() {
    need_device
    mkdir -p "$BACKUP_BASE"
    local src
    src=$(latest_backup "media")

    if [[ -z "$src" ]]; then
        warn "[MEDIA] No hay backups de multimedia en $BACKUP_BASE"
        return 0
    fi

    log "[MEDIA] Restaurando desde: $src"
    adb_shell mkdir -p /sdcard/DCIM/Camera /sdcard/Movies /sdcard/Music

    log "[MEDIA] Restaurando fotos..."
    adb push "$src/photos/." "/sdcard/DCIM/Camera/" >/dev/null 2>&1 || warn "Falló fotos."
    log "[MEDIA] Restaurando vídeos..."
    adb push "$src/videos/." "/sdcard/Movies/" >/dev/null 2>&1 || warn "Falló vídeos."
    log "[MEDIA] Restaurando música..."
    adb push "$src/music/." "/sdcard/Music/" >/dev/null 2>&1 || warn "Falló música."

    if [[ -f "$src/sms/messaging.ab" ]]; then
        log "[MEDIA] Restaurando mensajes..."
        adb restore "$src/sms/messaging.ab" >/dev/null 2>&1 || warn "Falló restore de mensajes (acepta el prompt en el teléfono)."
    else
        warn "[MEDIA] No existe messaging.ab; revisa $src/sms/sms.txt como respaldo alternativo."
    fi

    success "[MEDIA] Restauración terminada desde: $src"
}

# ---------- RESTAURACIÓN 2: WhatsApp ----------
restore_whatsapp() {
    need_device
    mkdir -p "$BACKUP_BASE"
    local src
    src=$(latest_backup "whatsapp")

    if [[ -z "$src" ]]; then
        warn "[WHATSAPP] No hay backups de WhatsApp en $BACKUP_BASE"
        return 0
    fi

    log "[WHATSAPP] Restaurando desde: $src"

    local origin="/sdcard/WhatsApp"
    if [[ -f "$src/origin.txt" ]]; then
        origin=$(head -n1 "$src/origin.txt" | tr -d '\r')
        [[ -n "$origin" ]] || origin="/sdcard/WhatsApp"
    fi

    local file_count
    file_count=$(find "$src/files" -type f 2>/dev/null | wc -l | tr -d '[:space:]')

    if (( file_count == 0 )) && ! ab_size_ok "$src/whatsapp.ab"; then
        warn "[WHATSAPP] El backup está vacío (0 archivos y sin whatsapp.ab válido). No hay nada que restaurar."
        warn "[WHATSAPP] Usa la copia local de WhatsApp en el teléfono para recuperar los chats."
        return 0
    fi

    log "[WHATSAPP] Destino original: $origin"
    adb_shell mkdir -p "$origin"

    if (( file_count > 0 )); then
        log "[WHATSAPP] Restaurando $file_count archivos multimedia..."
        adb push "$src/files/." "${origin}/" >/dev/null 2>&1 || warn "Falló multimedia de WhatsApp."
    fi

    if ab_size_ok "$src/whatsapp.ab"; then
        warn "[WHATSAPP] Acepta el diálogo 'Restaurar' en el teléfono y ten WhatsApp instalado."
        adb restore "$src/whatsapp.ab" >/dev/null 2>&1 || warn "Falló restore de WhatsApp."
    else
        warn "[WHATSAPP] No hay whatsapp.ab válido: solo se restauraron archivos multimedia."
    fi

    local crypt_count
    crypt_count=$(find "$src/files" -type f -name 'msgstore*.crypt*' 2>/dev/null | wc -l | tr -d '[:space:]')
    if (( crypt_count > 0 )); then
        warn "[WHATSAPP] Hay $crypt_count copia(s) cifrada(s) en $origin/Databases/."
        warn "[WHATSAPP] Para recuperar los chats: WhatsApp → Ajustes → Chats → Copia de seguridad → Restaurar."
    fi

    log "[WHATSAPP] Verificando root para restaurar DB sin cifrar..."
    if has_root && [[ -d "$src/root_databases" ]]; then
        adb_su "mkdir -p /sdcard/agdala_wa_restore"
        adb push "$src/root_databases/." "/sdcard/agdala_wa_restore/" >/dev/null 2>&1 || \
            warn "[WHATSAPP] Falló el push de DBs root."
        if [[ -f "$src/root_databases/msgstore.db" ]]; then
            adb_su "cat /sdcard/agdala_wa_restore/msgstore.db > /data/data/com.whatsapp/databases/msgstore.db"
            adb_su "chmod 660 /data/data/com.whatsapp/databases/msgstore.db"
            success "[WHATSAPP] msgstore.db restaurada vía adb+su."
        fi
        if [[ -f "$src/root_databases/wa.db" ]]; then
            adb_su "cat /sdcard/agdala_wa_restore/wa.db > /data/data/com.whatsapp/databases/wa.db"
            adb_su "chmod 660 /data/data/com.whatsapp/databases/wa.db"
            success "[WHATSAPP] wa.db restaurada vía adb+su."
        fi
        adb_su "rm -rf /sdcard/agdala_wa_restore"
        warn "[WHATSAPP] Reinicia WhatsApp para que cargue la base restaurada."
    else
        log "[WHATSAPP] Sin root o sin DBs root en el backup; se omite restauración directa."
    fi

    success "[WHATSAPP] Restauración terminada desde: $src"
}

# ---------- BACKUP 3: Telegram ----------
backup_telegram() {
    need_device
    mkdir -p "$BACKUP_BASE"
    local ts="${1:-$(date +%Y%m%d_%H%M)}"
    local dst="${BACKUP_BASE}/telegram_${ts}"
    mkdir -p "$dst/media" "$dst/root_databases"

    log "[TELEGRAM] Destino: $dst"

    local tg_path="" p
    for p in "${TELEGRAM_PATHS[@]}"; do
        if remote_dir_exists "$p"; then
            tg_path="$p"
            break
        fi
    done

    if [[ -n "$tg_path" ]]; then
        log "[TELEGRAM] Origen encontrado: $tg_path"
        adb pull "${tg_path}/." "$dst/media/" >/dev/null 2>&1 || \
            warn "[TELEGRAM] Falló al copiar multimedia desde $tg_path"
        printf '%s\n' "$tg_path" > "$dst/origin.txt"
    else
        warn "[TELEGRAM] No se encontró carpeta multimedia en rutas conocidas:"
        printf '%s\n' "${TELEGRAM_PATHS[@]}" | sed 's/^/    /'
    fi

    log "[TELEGRAM] Intentando adb backup de org.telegram.messenger..."
    local tmp_tg="${dst}/telegram.ab.tmp"
    rm -f "$tmp_tg" "$dst/telegram.ab"
    if adb backup -f "$tmp_tg" -noapk -nosystem org.telegram.messenger >/dev/null 2>&1 && ab_size_ok "$tmp_tg"; then
        mv "$tmp_tg" "$dst/telegram.ab"
        success "[TELEGRAM] Backup de app guardado (telegram.ab)."
    else
        rm -f "$tmp_tg" "$dst/telegram.ab"
        warn "[TELEGRAM] adb backup bloqueado/vacío (normal en Android 12+)."
    fi

    log "[TELEGRAM] Verificando root para copiar cache4.db..."
    if has_root; then
        adb_su "mkdir -p /sdcard/agdala_tg_root"
        adb_su "cp /data/data/org.telegram.messenger/files/cache4.db /sdcard/agdala_tg_root/cache4.db"
        adb_su "cp /data/data/org.telegram.messenger/shared_prefs/userconf.xml /sdcard/agdala_tg_root/userconf.xml"
        adb pull "/sdcard/agdala_tg_root/." "$dst/root_databases/" >/dev/null 2>&1 || \
            warn "[TELEGRAM] Falló el pull de datos root."
        adb_su "rm -rf /sdcard/agdala_tg_root"
        local root_count
        root_count=$(find "$dst/root_databases" -type f 2>/dev/null | wc -l | tr -d '[:space:]')
        (( root_count > 0 )) && success "[TELEGRAM] $root_count archivo(s) de datos copiados vía adb+su."
    else
        log "[TELEGRAM] Sin root: no se puede leer /data/data/org.telegram.messenger."
    fi

    local file_count
    file_count=$(find "$dst/media" -type f 2>/dev/null | wc -l | tr -d '[:space:]')
    if (( file_count > 0 )) || [[ -f "$dst/telegram.ab" ]]; then
        success "[TELEGRAM] Backup completado en: $dst (archivos: $file_count)"
    else
        warn "[TELEGRAM] ATENCIÓN: backup sin datos. Telegram no genera copia local cifrada como WhatsApp."
    fi
}

# ---------- RESTAURACIÓN 3: Telegram ----------
restore_telegram() {
    need_device
    mkdir -p "$BACKUP_BASE"
    local src
    src=$(latest_backup "telegram")

    if [[ -z "$src" ]]; then
        warn "[TELEGRAM] No hay backups de Telegram en $BACKUP_BASE"
        return 0
    fi

    log "[TELEGRAM] Restaurando desde: $src"

    local origin="/sdcard/Telegram"
    if [[ -f "$src/origin.txt" ]]; then
        origin=$(head -n1 "$src/origin.txt" | tr -d '\r')
        [[ -n "$origin" ]] || origin="/sdcard/Telegram"
    fi

    local file_count
    file_count=$(find "$src/media" -type f 2>/dev/null | wc -l | tr -d '[:space:]')

    if (( file_count == 0 )) && ! ab_size_ok "$src/telegram.ab"; then
        warn "[TELEGRAM] El backup está vacío. No hay nada que restaurar."
        return 0
    fi

    log "[TELEGRAM] Destino original: $origin"
    adb_shell mkdir -p "$origin"

    if (( file_count > 0 )); then
        log "[TELEGRAM] Restaurando $file_count archivos multimedia..."
        adb push "$src/media/." "${origin}/" >/dev/null 2>&1 || warn "Falló multimedia de Telegram."
    fi

    if ab_size_ok "$src/telegram.ab"; then
        warn "[TELEGRAM] Acepta el diálogo 'Restaurar' en el teléfono (ten Telegram instalado)."
        adb restore "$src/telegram.ab" >/dev/null 2>&1 || warn "Falló restore de Telegram."
    else
        warn "[TELEGRAM] No hay telegram.ab válido: solo se restauró multimedia."
    fi

    if has_root && [[ -d "$src/root_databases" ]]; then
        log "[TELEGRAM] Restaurando datos vía adb+su..."
        adb_su "am force-stop org.telegram.messenger"
        adb_su "mkdir -p /sdcard/agdala_tg_restore"
        adb push "$src/root_databases/." "/sdcard/agdala_tg_restore/" >/dev/null 2>&1 || \
            warn "[TELEGRAM] Falló el push de datos root."
        if [[ -f "$src/root_databases/cache4.db" ]]; then
            adb_su "cat /sdcard/agdala_tg_restore/cache4.db > /data/data/org.telegram.messenger/files/cache4.db"
            adb_su "chmod 660 /data/data/org.telegram.messenger/files/cache4.db"
            success "[TELEGRAM] cache4.db restaurada vía adb+su."
        fi
        if [[ -f "$src/root_databases/userconf.xml" ]]; then
            adb_su "cat /sdcard/agdala_tg_restore/userconf.xml > /data/data/org.telegram.messenger/shared_prefs/userconf.xml"
            adb_su "chmod 660 /data/data/org.telegram.messenger/shared_prefs/userconf.xml"
        fi
        adb_su "rm -rf /sdcard/agdala_tg_restore"
        warn "[TELEGRAM] Reinicia Telegram para cargar los datos restaurados."
    fi

    success "[TELEGRAM] Restauración terminada desde: $src"
}

backup_all() {
    local ts
    ts=$(date +%Y%m%d_%H%M)
    backup_media "$ts"
    backup_whatsapp "$ts"
    backup_telegram "$ts"
}

restore_all() {
    restore_media
    restore_whatsapp
    restore_telegram
}

# ---------- Apps instaladas manualmente ----------
list_user_apps() {
    need_device
    local pkgs count=0
    pkgs=$(third_party_packages)
    printf '%b\n' "\n${CYAN}=== Apps instaladas manualmente (pm list packages -3) ===${RESET}"
    for pkg in $pkgs; do
        count=$((count + 1))
        if is_excluded "$pkg"; then
            printf '%b\n' "${YELLOW} %2d) %-55s [EXCLUIDA del backup]${RESET}" "$count" "$pkg"
        else
            printf '%b\n' "${GREEN} %2d) %-55s${RESET}" "$count" "$pkg"
        fi
    done
    printf '%b\n' "${CYAN}Total: $count${RESET}"
}

detect_apps() {
    need_device
    mkdir -p "$BACKUP_BASE"
    local report="${BACKUP_BASE}/auditoria_apps_$(date +%Y%m%d_%H%M).txt"
    local pkgs pkg lower score reasons perms p level output=""
    local -a flagged=()

    pkgs=$(third_party_packages)
    local total_apps
    total_apps=$(printf '%s\n' "$pkgs" | grep -c . || true)
    log "Analizando $total_apps apps instaladas manualmente..."

    for pkg in $pkgs; do
        score=0
        reasons=""
        lower=$(printf '%s' "$pkg" | tr '[:upper:]' '[:lower:]')

        for b in "${BLOATWARE[@]}"; do
            if [[ "$pkg" == "$b" ]]; then
                score=$((score + 3))
                reasons="$reasons bloatware-conocido"
            fi
        done

        case "$lower" in
            *ad*|*ads*|*promo*|*sponsor*|*offer*|*cash*|*reward*|*bonus*|*lottery*|*casino*|*slot*|*booster*|*cleaner*|*antivirus*|*security*|*unlock*|*hack*|*cheat*|*mod*|*loan*|*dating*|*scam*)
                score=$((score + 2))
                reasons="$reasons patron-ad/malware"
                ;;
        esac

        perms=$(app_permissions "$pkg")
        for p in SEND_SMS READ_SMS READ_CONTACTS WRITE_CONTACTS SYSTEM_ALERT_WINDOW \
                 REQUEST_INSTALL_PACKAGES BIND_DEVICE_ADMIN BIND_ACCESSIBILITY_SERVICE; do
            if grep -q "$p" <<< "$perms"; then
                score=$((score + 2))
                reasons="$reasons permisos-sensibles"
                break
            fi
        done

        if (( score >= 4 )); then
            level="${RED}ALTO${RESET}"
            flagged+=("$pkg")
        elif (( score >= 2 )); then
            level="${YELLOW}MEDIO${RESET}"
            flagged+=("$pkg")
        else
            level="${GREEN}BAJO${RESET}"
        fi

        output+=$(printf '%b\n' "  [$level] $pkg ::${reasons:- sin señales}")
        output+=$'\n'
    done

    printf '%b\n' "\n${CYAN}=== Detector: malware / bloatware / ads ===${RESET}"
    printf '%b' "$output"
    printf '%b' "$output" > "$report"
    log "Informe guardado en: $report"

    if (( ${#flagged[@]} > 0 )); then
        printf '%b\n' "\n${YELLOW}¿Añadir ${#flagged[@]} app(s) marcada(s) a la lista de exclusión del backup? (s/n)${RESET}"
        local ans
        read -r ans || true
        if [[ "$ans" == "s" || "$ans" == "S" ]]; then
            : > "$EXCLUDE_FILE"
            local pkg2
            for pkg2 in "${flagged[@]}"; do
                printf '%s\n' "$pkg2" >> "$EXCLUDE_FILE"
            done
            success "Lista de exclusión actualizada: $EXCLUDE_FILE"
        else
            log "No se modificó la lista de exclusión."
        fi
    else
        log "No se detectaron apps sospechosas con las reglas actuales."
    fi
}

backup_one_app() {
    local pkg="$1" dst="$2" paths base name
    paths=$(adb shell pm path "$pkg" 2>/dev/null | sed 's/^package://' | tr -d '\r' || true)
    [[ -n "$paths" ]] || { warn "[APPS] Sin ruta APK para $pkg"; return 1; }

    mkdir -p "$dst/$pkg"
    while IFS= read -r base; do
        [[ -z "$base" ]] && continue
        name=$(basename "$base")
        adb pull "$base" "$dst/$pkg/$name" >/dev/null 2>&1 || \
            warn "[APPS] Falló pull: $base"
    done <<< "$paths"

    printf '%s\n' "$pkg" >> "$dst/packages.txt"
    return 0
}

# Uso: backup_apps [pkg1 pkg2 ...]. Sin argumentos guarda todas menos excluidas.
backup_apps() {
    need_device
    mkdir -p "$BACKUP_BASE"
    local ts dst pkg count=0 skipped=0
    ts=$(date +%Y%m%d_%H%M)
    dst="${BACKUP_BASE}/apps_${ts}"
    mkdir -p "$dst"
    : > "$dst/packages.txt"

    if (( $# > 0 )); then
        log "[APPS] Guardando APKs SELECCIONADAS en: $dst"
        for pkg in "$@"; do
            if backup_one_app "$pkg" "$dst"; then
                count=$((count + 1))
            else
                skipped=$((skipped + 1))
            fi
        done
    else
        log "[APPS] Guardando todas las APKs en: $dst"
        while IFS= read -r pkg; do
            [[ -z "$pkg" ]] && continue
            if is_excluded "$pkg"; then
                warn "[APPS] Omitida (excluida): $pkg"
                skipped=$((skipped + 1))
                continue
            fi
            if backup_one_app "$pkg" "$dst"; then
                count=$((count + 1))
            else
                skipped=$((skipped + 1))
            fi
        done < <(third_party_packages)
    fi

    success "[APPS] APKs guardadas: $count | omitidas/fallidas: $skipped | destino: $dst"
}

select_apps_for_backup() {
    need_device
    local -a pkgs=() sel=() parts=()
    local pkg choice i=1 p
    while IFS= read -r pkg; do
        [[ -n "$pkg" ]] && pkgs+=("$pkg")
    done < <(third_party_packages)

    if (( ${#pkgs[@]} == 0 )); then
        warn "[APPS] No hay apps de usuario instaladas."
        return 0
    fi

    printf '%b\n' "\n${CYAN}=== ELIGE APPS PARA BACKUP ===${RESET}"
    for pkg in "${pkgs[@]}"; do
        printf '%b\n' "${GREEN} ${i})${RESET} $pkg"
        i=$((i + 1))
    done
    printf '%b\n' "${CYAN}Escribe números separados por coma (ej: 1,3,7), 'todo' o 'cancelar':${RESET}"
    read -r choice || return 0
    choice=$(printf '%s' "$choice" | tr -d ' ')

    case "$choice" in
        todo|TODO|t|T|Todo) backup_apps ;;
        cancelar|Cancelar|CANCELAR|c|C) warn "[APPS] Cancelado." ;;
        *)
            IFS=',' read -r -a parts <<< "$choice"
            for p in "${parts[@]}"; do
                if [[ "$p" =~ ^[0-9]+$ ]] && (( p >= 1 && p <= ${#pkgs[@]} )); then
                    sel+=("${pkgs[p-1]}")
                else
                    warn "[APPS] Selección no válida: $p"
                fi
            done
            if (( ${#sel[@]} > 0 )); then
                backup_apps "${sel[@]}"
            else
                warn "[APPS] No se seleccionó ninguna app."
            fi
            ;;
    esac
}

restore_apps() {
    need_device
    mkdir -p "$BACKUP_BASE"
    local src
    src=$(latest_backup "apps")
    if [[ -z "$src" ]]; then
        warn "[APPS] No hay backups de apps en $BACKUP_BASE"
        return 0
    fi

    log "[APPS] Restaurando desde: $src"
    adb_shell mkdir -p /sdcard/agdala_apps

    local pkg apks installed=0 failed=0
    while IFS= read -r pkg; do
        [[ -z "$pkg" ]] && continue
        adb_shell mkdir -p "/sdcard/agdala_apps/$pkg"
        adb push "$src/$pkg/." "/sdcard/agdala_apps/$pkg/" >/dev/null 2>&1 || {
            warn "[APPS] Falló push de $pkg"
            failed=$((failed + 1))
            continue
        }
        apks=$(adb shell "ls /sdcard/agdala_apps/$pkg/*.apk" 2>/dev/null | tr -d '\r' || true)
        if [[ -z "$apks" ]]; then
            warn "[APPS] No hay APK para $pkg"
            failed=$((failed + 1))
            continue
        fi
        if adb shell pm install-multiple -r $apks >/dev/null 2>&1; then
            installed=$((installed + 1))
        else
            warn "[APPS] Falló instalación de $pkg"
            failed=$((failed + 1))
        fi
    done < "$src/packages.txt"

    adb_shell rm -rf /sdcard/agdala_apps
    success "[APPS] Instaladas: $installed | fallidas: $failed"
}

show_exclusions() {
    if [[ -f "$EXCLUDE_FILE" ]]; then
        printf '%b\n' "\n${CYAN}=== Apps excluidas del backup de APKs ===${RESET}"
        cat "$EXCLUDE_FILE"
        printf '%b\n' "${CYAN}===========================================${RESET}"
    else
        warn "No hay lista de exclusión todavía. Usa el detector para crearla."
    fi
}

apps_menu() {
    local choice
    while true; do
        clear 2>/dev/null || true
        banner
        printf '%b\n' "${CYAN}+------------------------------------------------------------------+${RESET}"
        printf '%b\n' "${CYAN}|${RESET} ${WHITE}APPS INSTALADAS MANUALMENTE${RESET}                                  ${CYAN}|${RESET}"
        printf '%b\n' "${CYAN}+------------------------------------------------------------------+${RESET}"
        printf '%b\n' "${GREEN}  1)${RESET} Listar apps del usuario"
        printf '%b\n' "${GREEN}  2)${RESET} Detector de malware / bloatware / ads"
        printf '%b\n' "${GREEN}  3)${RESET} Guardar APKs SELECCIONADAS (por número)"
        printf '%b\n' "${GREEN}  4)${RESET} Guardar APKs de TODAS (respeta exclusiones)"
        printf '%b\n' "${GREEN}  5)${RESET} Restaurar APKs"
        printf '%b\n' "${GREEN}  6)${RESET} Ver lista de exclusión"
        printf '%b\n' "${GREEN}  7)${RESET} Volver al menú principal"
        printf '%b\n' "${CYAN}+------------------------------------------------------------------+${RESET}"
        printf '%b\n' "${YELLOW}  Elige una opción [1-7]:${RESET}"
        read -r choice || return 0

        case "$choice" in
            1) require_device || { pause; continue; }; list_user_apps ;;
            2) require_device || { pause; continue; }; detect_apps ;;
            3) require_device || { pause; continue; }; select_apps_for_backup ;;
            4) require_device || { pause; continue; }; backup_apps ;;
            5) require_device || { pause; continue; }; restore_apps ;;
            6) show_exclusions ;;
            7) return 0 ;;
            *) warn "Opción no válida: $choice" ;;
        esac
        pause
    done
}

# ---------- Bloatware ----------
list_bloat() {
    need_device
    printf '%b\n' "\n${CYAN}=== Apps candidatas a bloatware (${#BLOATWARE[@]}) ===${RESET}"
    printf '%b\n' "${CYAN}Leyenda: [X] instalada  [ ] no instalada  (SYS)=app del sistema${RESET}"
    for pkg in "${BLOATWARE[@]}"; do
        if is_installed "$pkg"; then
            local kind="USER"
            is_system "$pkg" && kind="SYS"
            printf '%b\n' "${GREEN}[X]${RESET} $pkg ${YELLOW}(${kind})${RESET}"
        else
            printf '%b\n' "${YELLOW}[ ]${RESET} $pkg"
        fi
    done
    printf '%b\n' "${CYAN}===============================================${RESET}"
}

remove_one_bloat() {
    local pkg="$1"
    log "Desinstalando $pkg ..."
    if adb shell pm uninstall -k --user 0 "$pkg" >/dev/null 2>&1; then
        success "Eliminada: $pkg"
        return 0
    fi
    warn "No se pudo eliminar $pkg (puede ser protegida por el fabricante)."
    return 1
}

# Uso: remove_bloat [pkg1 pkg2 ...]. Sin argumentos elimina TODAS las instaladas.
remove_bloat() {
    need_device

    if (( $# > 0 )); then
        log "Eliminando bloatware SELECCIONADA: $*"
        local pkg ok=0 fail=0
        for pkg in "$@"; do
            if remove_one_bloat "$pkg"; then ok=$((ok + 1)); else fail=$((fail + 1)); fi
        done
        success "Seleccionadas: eliminadas $ok | fallidas $fail"
        return 0
    fi

    list_bloat
    if [[ $ASSUME_YES -eq 0 ]]; then
        printf '%b\n' "\n${YELLOW}¿Eliminar TODAS las marcadas [X]? (s/n)${RESET}"
        local answer
        read -r answer || true
        [[ "$answer" == "s" || "$answer" == "S" ]] || { warn "Operación cancelada."; return 0; }
    fi

    local pkg
    for pkg in "${BLOATWARE[@]}"; do
        if is_installed "$pkg"; then
            remove_one_bloat "$pkg" || true
        fi
    done
    success "Limpieza de bloatware terminada."
}

select_bloat_for_removal() {
    need_device
    local -a installed=() sel=() parts=()
    local pkg choice i=1 p
    for pkg in "${BLOATWARE[@]}"; do
        is_installed "$pkg" && installed+=("$pkg")
    done

    if (( ${#installed[@]} == 0 )); then
        warn "[BLOAT] No hay candidatas instaladas en esta lista."
        return 0
    fi

    printf '%b\n' "\n${CYAN}=== ELIGE BLOATWARE PARA ELIMINAR ===${RESET}"
    for pkg in "${installed[@]}"; do
        printf '%b\n' "${GREEN} ${i})${RESET} $pkg"
        i=$((i + 1))
    done
    printf '%b\n' "${YELLOW}Esto puede anular la garantía. Escribe números (ej: 2,5), 'todo' o 'cancelar':${RESET}"
    read -r choice || return 0
    choice=$(printf '%s' "$choice" | tr -d ' ')

    case "$choice" in
        todo|TODO|t|T|Todo)
            [[ $ASSUME_YES -eq 1 ]] || {
                printf '%b\n' "${YELLOW}¿Confirmas eliminar TODAS? (s/n)${RESET}"
                read -r p || true
                [[ "$p" == "s" || "$p" == "S" ]] || { warn "Cancelado."; return 0; }
            }
            remove_bloat ;;
        cancelar|Cancelar|CANCELAR|c|C) warn "[BLOAT] Cancelado." ;;
        *)
            IFS=',' read -r -a parts <<< "$choice"
            for p in "${parts[@]}"; do
                if [[ "$p" =~ ^[0-9]+$ ]] && (( p >= 1 && p <= ${#installed[@]} )); then
                    sel+=("${installed[p-1]}")
                else
                    warn "[BLOAT] Selección no válida: $p"
                fi
            done
            if (( ${#sel[@]} > 0 )); then
                printf '%b\n' "${YELLOW}Se eliminarán ${#sel[@]} app(s). ¿Continuar? (s/n)${RESET}"
                read -r p || true
                [[ "$p" == "s" || "$p" == "S" ]] && remove_bloat "${sel[@]}" || warn "Cancelado."
            else
                warn "[BLOAT] No se seleccionó ninguna app."
            fi
            ;;
    esac
}

# ---------- Sensores ----------
reactivate_sensors() {
    need_device
    log "Inspeccionando sensores y subsistema táctil..."
    local sensors_out input_out
    sensors_out=$(adb_shell dumpsys sensorservice)
    input_out=$(adb_shell dumpsys input)

    printf '%b\n' "${GREEN}Touch / input reportado:${RESET}"
    printf '%s\n' "$input_out" | grep -i -m5 -E 'touch|display|Virtual' | head -n5 || \
        warn "El servicio de entrada no reporta calibración táctil."

    printf '%b\n' "${GREEN}Sensores reportados:${RESET}"
    printf '%s\n' "$sensors_out" | grep -i -m5 'sensor' | head -n5 || \
        warn "No se listaron sensores."

    warn "Después de cambiar la pantalla, el tacto depende del driver/kernel."
    warn "ADB no puede recalibrar el panel de forma fiable por sí solo."

    if [[ $FORCE_SENSOR_RESTART -eq 1 ]]; then
        warn "Reiniciando framework (stop/start). ADB puede desconectarse unos segundos..."
        adb_shell stop
        adb_shell start
        success "Framework reiniciado. Si persiste, usa calibración del fabricante o revisa el flex."
    else
        log "Intento inocuo: reinicio del servicio de entrada si el dispositivo lo permite..."
        adb_shell input keyevent 0 >/dev/null 2>&1 || true
        log "Para un reinicio completo usa la opción del menú 'Forzar reinicio'."
        success "Revisión completada sin cambios destructivos."
    fi
}

sensor_menu() {
    need_device
    local ans
    printf '%b\n' "\n${YELLOW}¿Forzar reinicio del framework (stop/start)? (s/n)${RESET}"
    read -r ans || true
    if [[ "$ans" == "s" || "$ans" == "S" ]]; then
        FORCE_SENSOR_RESTART=1
        reactivate_sensors
        FORCE_SENSOR_RESTART=0
    else
        reactivate_sensors
    fi
}

# ---------- Herramientas avanzadas (en el MENÚ PRINCIPAL) ----------
tool_uad_list() {
    [[ -x "${EXTRAS_DIR}/uad-cli" ]] || { warn "[UAD-ng] Falta uad-cli en tools/extras"; return 0; }
    log "[UAD-ng] Listando paquetes con base de datos comunitaria..."
    "${EXTRAS_DIR}/uad-cli" list -s all || warn "[UAD-ng] No se pudo listar. Revisa la conexión."
}

tool_uad_update() {
    [[ -x "${EXTRAS_DIR}/uad-cli" ]] || { warn "[UAD-ng] Falta uad-cli en tools/extras"; return 0; }
    log "[UAD-ng] Actualizando listas..."
    "${EXTRAS_DIR}/uad-cli" update || warn "[UAD-ng] No se pudieron actualizar las listas."
}

tool_scrcpy() {
    [[ -x "${EXTRAS_DIR}/scrcpy/scrcpy" ]] || { warn "[scrcpy] Falta el binario portable"; return 0; }
    log "[scrcpy] Abriendo ventana del teléfono..."
    ( cd "${EXTRAS_DIR}/scrcpy" && nohup ./scrcpy >/dev/null 2>&1 & ) || \
        warn "[scrcpy] No se pudo iniciar."
}

tool_analyze_apk() {
    local apk
    printf '%b\n' "${CYAN}Ruta completa del APK a analizar:${RESET}"
    read -r apk || return 0
    apk=$(printf '%s' "$apk" | tr -d '"')
    [[ -f "$apk" ]] || { warn "[Analizar] No existe el archivo: $apk"; return 0; }

    log "[Androguard] Leyendo $apk"
    "${EXTRAS_DIR}/venv/bin/androguard" apkid "$apk" || true
    "${EXTRAS_DIR}/venv/bin/androguard" axml -i "$apk" 2>/dev/null | head -n 40 || true
    "${EXTRAS_DIR}/venv/bin/androguard" sign -a "$apk" 2>/dev/null || true

    log "[Quark-Engine] Buscando comportamientos de riesgo..."
    "${EXTRAS_DIR}/venv/bin/quark" -a "$apk" -s \
        -r "${EXTRAS_DIR}/quark-rules/rules" --core-library androguard 2>/dev/null \
        | grep -E '\| (80|100)%' | head -n 25 || true
    success "[Analizar] Revisión terminada."
}

tool_install_extra_apk() {
    local label="$1" apk="$2"
    [[ -f "$apk" ]] || { warn "[$label] Falta el APK: $apk"; return 0; }
    log "[$label] Instalando en el teléfono..."
    adb install -r "$apk" || warn "[$label] No se pudo instalar. Acepta los permisos en el teléfono."
}

tool_neo_install() {
    tool_install_extra_apk "Neo Backup" "${EXTRAS_DIR}/NeoBackup.apk"
}

tool_shizuku_install() {
    tool_install_extra_apk "Shizuku" "${EXTRAS_DIR}/Shizuku.apk"
}

tool_apktool() {
    local apk dest
    printf '%b\n' "${CYAN}Ruta completa del APK a decodificar:${RESET}"
    read -r apk || return 0
    apk=$(printf '%s' "$apk" | tr -d '"')
    [[ -f "$apk" ]] || { warn "[apktool] No existe el archivo: $apk"; return 0; }
    dest="${BACKUP_BASE}/decode/$(basename "${apk%.*}")_$(date +%Y%m%d_%H%M)"
    mkdir -p "$dest"
    java -jar "${EXTRAS_DIR}/apktool.jar" d "$apk" -o "$dest" -f || \
        warn "[apktool] Terminó con avisos; revisa la salida."
    success "[apktool] Salida: $dest"
}

tool_jadx() {
    local apk dest
    printf '%b\n' "${CYAN}Ruta completa del APK a descompilar:${RESET}"
    read -r apk || return 0
    apk=$(printf '%s' "$apk" | tr -d '"')
    [[ -f "$apk" ]] || { warn "[jadx] No existe el archivo: $apk"; return 0; }
    dest="${BACKUP_BASE}/decompile/$(basename "${apk%.*}")_$(date +%Y%m%d_%H%M)"
    mkdir -p "$dest"
    "${EXTRAS_DIR}/jadx/bin/jadx" "$apk" -d "$dest" -j 2 >/dev/null 2>&1 || \
        warn "[jadx] Terminó con avisos en clases ofuscadas."
    success "[jadx] Salida: $dest"
}

tool_adbutils() {
    [[ -f "${EXTRAS_DIR}/adb_status.py" ]] || { warn "[adbutils] Falta adb_status.py"; return 0; }
    "${EXTRAS_DIR}/venv/bin/python" "${EXTRAS_DIR}/adb_status.py" || \
        warn "[adbutils] No se pudo consultar el dispositivo."
}

tool_quickadb() {
    [[ -f "${EXTRAS_DIR}/QuickADB.AppImage" ]] || { warn "[QuickADB] Falta el AppImage"; return 0; }
    log "[QuickADB] Abriendo interfaz independiente..."
    nohup "${EXTRAS_DIR}/QuickADB.AppImage" --appimage-extract-and-run \
        >/dev/null 2>&1 &
    disown 2>/dev/null || true
}

# ---------- Ayuda ----------
help_text() {
    cat <<EOF
${CYAN}Androtools${RESET}
${YELLOW}Powered by Agdala Android App Backup and Remove${RESET}
${YELLOW}Powered by Agdala 2026${RESET}
${WHITE}Invítame a una taza de café: agdala.sv@gmail.com${RESET}
${CYAN}Telegram: https://t.me/Agdala10${RESET}

REQUISITOS (TODO PORTABLE):
  • Activar "Opciones de desarrollador" (7 taps en Número de compilación).
  • Activar "Depuración USB" y aceptar el permiso RSA en el teléfono.
  • Conectar el teléfono por cable de DATOS a la PC.
  • NO necesitas instalar adb en el sistema: la herramienta usa su propia
    copia en ${TOOLS_DIR}
  • Si aún no está, abre el menú y elige opción 9, o ejecuta:
        $0 --setup-tools
    Descarga oficial de Google (platform-tools: adb, fastboot y herramientas).
  • Compatible con Samsung, Honor, Motorola, Pixel, Xiaomi, Huawei, OPPO y otros.

BACKUPS SEPARADOS:
  • media_YYYYmmdd_HHMM    → fotos, vídeos, música y SMS/MMS
  • whatsapp_YYYYmmdd_HHMM → archivos de WhatsApp + whatsapp.ab
  • telegram_YYYYmmdd_HHMM → multimedia de Telegram + telegram.ab + DB root
  • apps_YYYYmmdd_HHMM     → APKs de apps instaladas manualmente
  La restauración elige automáticamente el más reciente de cada tipo.

HERRAMIENTAS AVANZADAS EN EL MENÚ PRINCIPAL (14-23):
  UAD-ng, scrcpy, Androguard + Quark, Neo Backup, Shizuku, apktool, jadx,
  adbutils y QuickADB. Todas portables en tools/extras; no se instala nada.

APPS (menú opción 11):
  • Lista las apps del usuario (pm list packages -3).
  • Detector heurístico de malware / bloatware / ads con niveles ALTO/MEDIO/BAJO.
  • Las apps marcadas se pueden añadir a apps_exclude.txt y NO se guardan.
  • Los APKs se restauran con 'pm install-multiple -r'.

MODO INTERACTIVO:
  Ejecuta el script SIN argumentos (o con --menu) para abrir el menú en ventanas.

USO POR COMANDOS:
  $0 [opciones]

  --setup-tools           Descarga/actualiza ADB y Fastboot en ./tools
  --tools-status          Muestra el estado de la copia portable
  --download-magisk       Descarga el último APK de Magisk a ./tools
  --wifi-enable           Activa depuración TCP por USB y conecta por WiFi
  --wifi-connect IP:PUERTO  Conecta a un dispositivo por WiFi
  --wifi-pair IP:PUERTO CODIGO  Vincula Android 11+ por código
  --wifi-status           Muestra dispositivos e IP del teléfono
  --wifi-disconnect [IP:PUERTO]  Desconecta por WiFi
  --model                 Detecta y muestra fabricante + modelo
  --diagnostic            Informe de batería, temperatura, carga, cámaras,
                          audio y sensores
  --backup media          Fotos, vídeos, música y SMS
  --backup whatsapp       WhatsApp (multimedia + base de datos)
  --backup telegram       Telegram (multimedia + telegram.ab + DB root)
  --backup all            Los tres backups con el mismo timestamp
  --restore media         Restaura el último backup multimedia
  --restore whatsapp      Restaura el último backup de WhatsApp
  --restore telegram      Restaura el último backup de Telegram
  --restore all           Restaura los tres
  --apps                  Abre el submenú de apps del usuario
  --list-apps             Lista apps instaladas manualmente
  --detect-apps           Detector malware / bloatware / ads
  --backup-apps           Guarda APKs de todas (omite las excluidas)
  --backup-apps-selected pkg1 pkg2 ...
                          Guarda APKs SOLO de los paquetes indicados
  --restore-apps          Restaura el último backup de APKs
  --list-bloat            Lista apps preinstaladas/innecesarias (SYS o USER)
  --remove-bloat          Elimina TODAS las bloatware (pide confirmación)
  --remove-bloat-selected pkg1 pkg2 ...
                          Elimina SOLO los paquetes indicados
  --reactivate-sensors    Revisa/reactiva sensores tras cambio de pantalla
  --force-sensor-restart  Reinicia el framework (stop/start)
  --tool-uad-list         UAD-ng: lista paquetes con base de datos
  --tool-uad-update       UAD-ng: actualiza listas
  --tool-scrcpy           Abre scrcpy (pantalla del teléfono)
  --tool-analyze-apk      Analiza un APK con Androguard + Quark
  --tool-neo              Instala Neo Backup en el teléfono
  --tool-shizuku          Instala Shizuku en el teléfono
  --tool-apktool          Decodifica un APK
  --tool-jadx             Descompila un APK
  --tool-adbutils         Estado avanzado con adbutils
  --tool-quickadb         Abre QuickADB
  --menu                  Abre el menú interactivo explícitamente
  -y, --yes               No pedir confirmación para --remove-bloat
  -h, --help              Muestra esta ayuda

EJEMPLOS:
  $0                              → menú interactivo
  $0 --setup-tools
  $0 --tools-status
  $0 --backup media
  $0 --backup whatsapp
  $0 --backup telegram
  $0 --restore whatsapp
  $0 --restore telegram
  $0 --tool-uad-list
  $0 --apps
  $0 --detect-apps
  $0 --backup-apps
  $0 --backup-apps-selected com.foo.app com.bar.app
  $0 --remove-bloat-selected com.foo.bloat

NOTAS:
  • Los backups reales de WhatsApp/SMS usan 'adb backup'; en Android 12+
    puede estar desactivado. Guardamos multimedia y consulta SMS como respaldo.
  • En Android 11+ la multimedia de WhatsApp vive en
    /sdcard/Android/media/com.whatsapp/WhatsApp (el script la detecta sola).
   • Telegram no guarda copia local cifrada como WhatsApp: sin root se
     respalda la multimedia; con root se copia cache4.db y userconf.xml.
  • Los .ab de 0 bytes se descartan para no crear backups vacíos.
  • VÍAS ADB PARA CHATS (y Telegram con root):
      1) Sin root: se copian las copias locales cifradas msgstore*.crypt*
         desde WhatsApp/Databases. La restauración se termina desde la app.
      2) Con root: si 'su' funciona, se copian msgstore.db y wa.db desde
         /data/data/com.whatsapp/databases y se restauran con adb+su.
      3) 'adb backup' se intenta, pero Android 12+ lo bloquea (0 bytes).
  • Quitar apps del sistema puede anular la garantía o romper funciones.
EOF
}

show_help() { help_text; exit 0; }

# ---------- Menú interactivo ----------
run_menu_option() {
    case "$1" in
        1) require_device || { pause; return; }; detect_model; diagnostic ;;
        2) require_device || { pause; return; }; backup_media ;;
        3) require_device || { pause; return; }; backup_whatsapp ;;
        4) require_device || { pause; return; }; restore_media ;;
        5) require_device || { pause; return; }; restore_whatsapp ;;
        6) require_device || { pause; return; }; list_bloat ;;
        7) require_device || { pause; return; }; select_bloat_for_removal ;;
        8) require_device || { pause; return; }; sensor_menu ;;
        9) setup_tools ;;
        10) tools_status ;;
        11) apps_menu ;;
        12) require_device || { pause; return; }; backup_telegram ;;
        13) require_device || { pause; return; }; restore_telegram ;;
        14) tool_uad_list ;;
        15) tool_uad_update ;;
        16) require_device || { pause; return; }; tool_scrcpy ;;
        17) tool_analyze_apk ;;
        18) require_device || { pause; return; }; tool_neo_install ;;
        19) require_device || { pause; return; }; tool_shizuku_install ;;
        20) tool_apktool ;;
        21) tool_jadx ;;
        22) tool_adbutils ;;
        23) tool_quickadb ;;
        24) require_device || { pause; return; }; remove_bloat ;;
        0) success "Saliendo de Androtools..."; exit 0 ;;
        *) warn "Opción no válida: $1" ;;
    esac
    pause
}

draw_custom_menu() {
    clear 2>/dev/null || true
    banner
    printf '%b\n' "${CYAN}+------------------------------------------------------------------+${RESET}"
    printf '%b\n' "${CYAN}|${RESET} ${WHITE}MENÚ PRINCIPAL${RESET}                                              ${CYAN}|${RESET}"
    printf '%b\n' "${CYAN}+------------------------------------------------------------------+${RESET}"
    printf '%b\n' "${GREEN}  1)${RESET} Ver modelo y diagnóstico"
    printf '%b\n' "${GREEN}  2)${RESET} BACKUP multimedia (fotos, vídeos, música, SMS)"
    printf '%b\n' "${GREEN}  3)${RESET} BACKUP de WhatsApp"
    printf '%b\n' "${GREEN}  4)${RESET} RESTAURAR multimedia"
    printf '%b\n' "${GREEN}  5)${RESET} RESTAURAR WhatsApp"
    printf '%b\n' "${GREEN}  6)${RESET} Listar bloatware"
    printf '%b\n' "${GREEN}  7)${RESET} Eliminar bloatware SELECCIONADAS (por número)"
    printf '%b\n' "${GREEN}  8)${RESET} Reactivar sensores / pantalla táctil"
    printf '%b\n' "${YELLOW}  9)${RESET} Instalar/actualizar ADB portable (sin sudo)"
    printf '%b\n' "${CYAN} 10)${RESET} Estado de herramientas portable"
    printf '%b\n' "${GREEN} 11)${RESET} APPS: backup / restaurar / detector"
    printf '%b\n' "${CYAN}--- Telegram + herramientas avanzadas (portables) ---${RESET}"
    printf '%b\n' "${GREEN} 12)${RESET} BACKUP de Telegram"
    printf '%b\n' "${GREEN} 13)${RESET} RESTAURAR Telegram"
    printf '%b\n' "${GREEN} 14)${RESET} UAD-ng: listar paquetes (bloatware real)"
    printf '%b\n' "${GREEN} 15)${RESET} UAD-ng: actualizar listas"
    printf '%b\n' "${GREEN} 16)${RESET} scrcpy: ver pantalla y probar tacto"
    printf '%b\n' "${GREEN} 17)${RESET} Analizar APK (Androguard + Quark)"
    printf '%b\n' "${GREEN} 18)${RESET} Instalar Neo Backup en el teléfono"
    printf '%b\n' "${GREEN} 19)${RESET} Instalar Shizuku en el teléfono"
    printf '%b\n' "${GREEN} 20)${RESET} apktool: decodificar APK"
    printf '%b\n' "${GREEN} 21)${RESET} jadx: descompilar APK"
    printf '%b\n' "${GREEN} 22)${RESET} adbutils: estado avanzado"
    printf '%b\n' "${GREEN} 23)${RESET} QuickADB: interfaz ADB/Fastboot"
    printf '%b\n' "${GREEN} 24)${RESET} Eliminar TODA la bloatware (confirmar)"
    printf '%b\n' "${GREEN}  0)${RESET} Salir"
    printf '%b\n' "${WHITE}  Powered by Agdala 2026 | Telegram: https://t.me/Agdala10${RESET}"
    printf '%b\n' "${CYAN}+------------------------------------------------------------------+${RESET}"
    printf '%b\n' "${YELLOW}  Elige una opción [1-24, 0]:${RESET}"
}

custom_menu() {
    local choice
    while true; do
        draw_custom_menu
        read -r choice || exit 0
        run_menu_option "$choice"
    done
}

whiptail_menu() {
    local choice
    choice=$(whiptail \
        --backtitle "Powered by Agdala 2026 | Telegram: https://t.me/Agdala10" \
        --title "Androtools" \
        --menu "Selecciona la acción deseada:" 28 78 16 \
        "1" "Ver modelo y diagnóstico" \
        "2" "BACKUP multimedia (fotos, vídeos, música, SMS)" \
        "3" "BACKUP de WhatsApp" \
        "4" "RESTAURAR multimedia" \
        "5" "RESTAURAR WhatsApp" \
        "6" "Listar bloatware" \
        "7" "Eliminar bloatware SELECCIONADAS" \
        "8" "Reactivar sensores / táctil" \
        "9" "Instalar/actualizar ADB portable" \
        "10" "Estado de herramientas portable" \
        "11" "APPS: backup / restaurar / detector" \
        "12" "BACKUP de Telegram" \
        "13" "RESTAURAR Telegram" \
        "14" "UAD-ng: listar paquetes" \
        "15" "UAD-ng: actualizar listas" \
        "16" "scrcpy: ver pantalla" \
        "17" "Analizar APK (Androguard + Quark)" \
        "18" "Instalar Neo Backup" \
        "19" "Instalar Shizuku" \
        "20" "apktool: decodificar APK" \
        "21" "jadx: descompilar APK" \
        "22" "adbutils: estado avanzado" \
        "23" "QuickADB: interfaz ADB/Fastboot" \
        "24" "Eliminar TODA la bloatware (confirmar)" \
        "0" "Salir" \
        3>&1 1>&2 2>&3) || { success "Saliendo..."; exit 0; }
    run_menu_option "$choice"
}

interactive_menu() {
    banner
    if command -v whiptail >/dev/null 2>&1; then
        while true; do whiptail_menu; done
    else
        log "whiptail no está instalado; uso menú en color nativo."
        log "Instálalo con: sudo apt-get install whiptail   (opcional)"
        sleep 1
        custom_menu
    fi
}

# ---------- Pre-scan ayuda ----------
for arg in "$@"; do
    case "$arg" in
        -h|--help) show_help ;;
    esac
done

[[ $# -eq 0 ]] && interactive_menu

# ---------- Parser CLI ----------
banner

valid_target() {
    case "$1" in
        media|whatsapp|telegram|all) return 0 ;;
        *) return 1 ;;
    esac
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --setup-tools) setup_tools; shift ;;
        --tools-status) tools_status; shift ;;
        --download-magisk) download_magisk; shift ;;
        --wifi-enable) wifi_enable; shift ;;
        --wifi-connect)
            [[ $# -ge 2 ]] || error "Uso: $0 --wifi-connect IP:PUERTO"
            wifi_connect "$2"; shift 2 ;;
        --wifi-pair)
            [[ $# -ge 3 ]] || error "Uso: $0 --wifi-pair IP:PUERTO CODIGO"
            wifi_pair "$2" "$3"; shift 3 ;;
        --wifi-status) wifi_status; shift ;;
        --wifi-disconnect)
            wifi_disconnect "${2:-}"; shift; [[ $# -gt 0 ]] && shift ;;
        --menu) interactive_menu; shift ;;
        --model) need_device; log "Modelo detectado: ${GREEN}$(detect_model)${RESET}"; shift ;;
        --diagnostic) diagnostic; shift ;;
        --backup|--restore)
            mode="$1"
            shift
            if [[ $# -eq 0 ]] || ! valid_target "${1:-}"; then
                error "Uso: $0 ${mode} media|whatsapp|telegram|all"
            fi
            target="$1"
            case "$mode:$target" in
                --backup:media)    backup_media ;;
                --backup:whatsapp) backup_whatsapp ;;
                --backup:telegram) backup_telegram ;;
                --backup:all)      backup_all ;;
                --restore:media)   restore_media ;;
                --restore:whatsapp) restore_whatsapp ;;
                --restore:telegram) restore_telegram ;;
                --restore:all)     restore_all ;;
            esac
            shift
            ;;
        --apps) apps_menu; shift ;;
        --list-apps) list_user_apps; shift ;;
        --detect-apps) detect_apps; shift ;;
        --backup-apps) backup_apps; shift ;;
        --backup-apps-selected)
            shift
            (( $# > 0 )) || error "Uso: $0 --backup-apps-selected pkg1 pkg2 ..."
            backup_apps "$@"
            shift $# ;;
        --restore-apps) restore_apps; shift ;;
        --list-bloat) list_bloat; shift ;;
        --remove-bloat) remove_bloat; shift ;;
        --remove-bloat-selected)
            shift
            (( $# > 0 )) || error "Uso: $0 --remove-bloat-selected pkg1 pkg2 ..."
            remove_bloat "$@"
            shift $# ;;
        --reactivate-sensors) reactivate_sensors; shift ;;
        --force-sensor-restart) FORCE_SENSOR_RESTART=1; shift ;;
        --tool-uad-list) tool_uad_list; shift ;;
        --tool-uad-update) tool_uad_update; shift ;;
        --tool-scrcpy) tool_scrcpy; shift ;;
        --tool-analyze-apk) tool_analyze_apk; shift ;;
        --tool-neo) tool_neo_install; shift ;;
        --tool-shizuku) tool_shizuku_install; shift ;;
        --tool-apktool) tool_apktool; shift ;;
        --tool-jadx) tool_jadx; shift ;;
        --tool-adbutils) tool_adbutils; shift ;;
        --tool-quickadb) tool_quickadb; shift ;;
        -y|--yes) ASSUME_YES=1; shift ;;
        *) error "Opción desconocida: $1  (usa -h para ver la ayuda)" ;;
    esac
done

printf '%b\n' "\n${GREEN}--- Ejecutado con éxito ---${RESET}"
