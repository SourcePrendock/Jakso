# JAKSO - Windows Maintenance Suite

<div align="center">
  <img src="assets/logo/jakso.png" width="128" height="128" alt="Jakso Logo" />
  <h3>Suite Profesional de Mantenimiento, Optimización y Diagnóstico para Windows</h3>
  <p>Construida con Python 3.13+, PySide6, psutil y APIs nativas del sistema operativo Windows.</p>
</div>

---



## 📜 Licencia

🔒 **Licencia de Código Disponible No Comercial (Source-Available Non-Commercial)** — Copyright © 2026 **Daniel Venegas (Prendock)**.

Este proyecto se publica bajo una licencia personalizada que equilibra el aprendizaje abierto con la protección comercial de la obra:

* 👀 **Código visible y estudiable:** Cualquier persona puede ver, descargar, auditar y estudiar el código fuente libremente.
* 💻 **Uso personal y educativo permitido:** Puedes usar y modificar el software en tus propios equipos o con fines de aprendizaje sin costo alguno.
* 🚫 **Uso comercial prohibido:** Queda estrictamente prohibida su venta, alquiler, distribución monetizada o incorporación en productos/servicios comerciales sin la autorización expresa y por escrito del autor.
* 🏷️ **Atribución obligatoria:** Toda copia o mejora compartida debe conservar los créditos originales de **Daniel Venegas / Prendock**, el enlace a este repositorio y estas mismas condiciones de licencia.

Consulta el archivo **[LICENSE](LICENSE)** para leer los términos legales completos.

---

## 🛡️ Descripción General

**JAKSO (Jakso Windows Maintenance Suite)** es una aplicación de escritorio nativa diseñada para administradores de sistemas, entusiastas y usuarios que requieren un control riguroso, seguro y profesional del rendimiento y la integridad de su sistema operativo Windows (10 y 11).

Inspirada visualmente en herramientas de vanguardia como **Microsoft PC Manager** y suites de telemetría moderna, JAKSO ofrece operaciones reales sobre el sistema, sin métricas simuladas, sin optimizaciones destructivas y con registro permanente de auditoría.

---

## ✨ Identidad Visual

- **Nombre:** Jakso.
- **Inspiración del Isotipo:** Armadura fantástica morada inspirada en *Jak'Sho* (League of Legends).
- **Paleta de Color:** Morado profundo (`#7B2FBE`), violeta brillante (`#9B59B6`), púrpura oscuro (`#5B1F9E`) y acentos lavanda (`#C084FC`).
- **Temas:** Tema Oscuro (Dark Slate / Deep Purple) y Tema Claro (Clean Slate) completamente diseñados y funcionales.
- **Iconografía:** SVGs puros renderizados en tiempo real mediante `QSvgRenderer`, sin dependencias externas en tiempo de ejecución.

---

## 🚀 Características y Módulos

### 1. Inicio (Dashboard)
- **Métricas en tiempo real:** Uso porcentual de procesador (CPU), memoria RAM, uso de almacenamiento de la unidad de sistema (`C:\`) y conteo de procesos activos.
- **Telemetría de Hardware:** Modelo de CPU con núcleos e hilos, RAM usada vs total, y temperatura de sensores cuando estén disponibles vía ACPI.
- **Badge de Licenciamiento:** Estado y canal de activación de Windows en el encabezado.
- **Acciones Rápidas:** Botón **PC Boost** para optimización de memoria inmediata y botón de acceso a **Mantenimiento Completo**.
- **Tarjetas de Acceso Directo:** Navegación instantánea a cada subsistema de la suite.

### 2. Protección y Mantenimiento
- **Mantenimiento Preventivo Completo:** Ejecución secuencial y segura en segundo plano con control de hilos (`QThread`):
  1. Comprobación de privilegios de Administrador.
  2. Creación de punto de restauración del sistema (*Checkpoint-Computer*).
  3. Limpieza de archivos temporales seguros (`%TEMP%`, `%WINDIR%\Temp`, `LocalAppData\Temp`).
  4. Limpieza de cachés seguras (Windows Update download cache, INetCache, WER error reports).
  5. Vaciado de papelera de reciclaje (con autorización previa del usuario).
  6. Comprobación de almacén de componentes DISM (`ScanHealth`).
  7. Reparación de almacén de componentes DISM (`RestoreHealth`).
  8. Comprobador de archivos de sistema SFC (`sfc /scannow`).
  9. Informe final con tiempo transcurrido, errores y detalles.
- **Herramientas Individuales:** Ejecución independiente de cada operación con registro y confirmación previa.
- **Saneamiento Preventivo del Registro:** Análisis seguro de referencias huérfanas en `HKCU` (MuiCache, desinstaladores de usuario rotos) con respaldo `.reg` obligatorio antes de cualquier modificación.

### 3. Herramientas de Windows
- **Diagnóstico y Licenciamiento:**
  - Consulta directa mediante `slmgr.vbs /xpr`, `slmgr.vbs /dlv` y `SoftwareLicensingProduct`.
  - Clasificación rigurosa en: **OEM**, **RETAIL**, **VOLUME: KMS**, **MAK**, **SIN LICENCIA / NO ACTIVADO** y **DESCONOCIDO**.
  - Muestra edición, versión, build, descripción, expiración y activación permanente.
  - Protección de seguridad: **Nunca muestra ni almacena claves de producto completas**.
- **Restablecimiento y Diagnóstico de Red:**
  - Limpieza de caché DNS (`ipconfig /flushdns`).
  - Restablecimiento de catálogo Winsock (`netsh winsock reset`).
  - Restablecimiento de pila TCP/IP (`netsh int ip reset`).
  - Liberación y renovación de IP (`ipconfig /release` y `/renew`).
  - Reinicio selectivo de adaptadores de red físicos (Ethernet / Wi-Fi).
  - Diagnóstico de conectividad: Puerta de enlace, servidores DNS, resolución de nombres y prueba de latencia (ping a 8.8.8.8).
  - Restablecimiento completo de la red de Windows.
- **Control de Inicio Rápido (Fast Startup):**
  - Consulta y modificación del valor `HiberbootEnabled` en el Registro.
  - Permite activar o desactivar el apagado completo de Windows sin deshabilitar la hibernación estándar del sistema.

### 4. Administrador de Procesos
- Visualización de procesos activos con PID, Nombre, CPU %, Memoria RAM, Estado y Etiqueta de Protección.
- Ordenación por memoria, CPU, nombre o PID.
- Búsqueda y filtrado en tiempo real.
- Finalización segura de procesos con confirmación.
- **Lista de procesos protegidos del sistema:** Previene la terminación accidental de procesos críticos del núcleo (`System`, `csrss.exe`, `lsass.exe`, `services.exe`, `dwm.exe`, `explorer.exe`, etc.).

### 5. Programas de Inicio
- Análisis de aplicaciones configuradas para iniciar con el sistema en `HKCU\Run`, `HKLM\Run` y carpetas de Inicio de Shell.
- Detección precisa de estado habilitado/deshabilitado mediante `StartupApproved\Run`.
- Permite habilitar o deshabilitar elementos de forma no destructiva.

### 6. Limpieza Profunda
- Análisis categorizado con cálculo exacto del espacio recuperable:
  - Temporales de usuario y sistema.
  - Caché de descargas de Windows Update.
  - Informes de error de Windows (WER).
  - Caché de red (INetCache).
  - Caché de miniaturas del Explorador.
  - Optimización de distribución.
- Selección personalizada de categorías antes de ejecutar la limpieza.
- **Protección de privacidad:** No toca archivos personales, documentos, descargas ni información de navegadores (cookies, contraseñas, historial y sesiones quedan intactas).

### 7. Acerca de / Información del Equipo
- **Procesador (CPU):** Nombre comercial completo, fabricante, núcleos físicos, hilos y frecuencia base.
- **Memoria RAM:** Capacidad total, disponible, en uso, velocidad de reloj (MHz) y tecnología (DDR4, DDR5, etc.).
- **Almacenamiento:** Unidades físicas detectadas, modelo, tecnología (SSD / HDD / NVMe), espacio total, ocupado y libre.
- **Gráficos (GPU):** Modelo de tarjeta de video, fabricante, memoria dedicada (VRAM) y versión del controlador.
- **Información del Equipo:** Fabricante, modelo exacto, número de serie (Serial Number), nombre del equipo y arquitectura.
- **Direcciones MAC Físicas:** Identificación exclusiva de adaptadores físicos de Ethernet y Wi-Fi (ignora adaptadores virtuales, VPNs, WSL y Hyper-V). Muestra exactamente `Sin Mac` si no existen y `No Disponible` si no es recuperable el número de serie.
- **Función de copia:** Botón para copiar todas las especificaciones formateadas al portapapeles.

### 8. Registro de Actividades (Historial)
- Historial cronológico con fecha/hora, operación, resultado (OK/ERROR), duración en segundos y mensaje de detalle.
- Opción de exportar el informe completo a archivo de texto (`.txt`).
- Limpieza manual del historial.

### 9. Configuración
- Selector entre **Tema Oscuro** y **Tema Claro**.
- Iniciar minimizado en la bandeja del sistema.
- Iniciar automáticamente con Windows (configuración segura en registro de usuario).
- Habilitar o deshabilitar notificaciones.
- Restaurar configuración a valores predeterminados.
- Persistencia de configuración en formato JSON en `%APPDATA%\Jakso` (o en carpeta local `jakso_data` en modo portable).

---

## 📁 Estructura del Proyecto

```
Jakso/
├── main.py                     # Punto de entrada de la aplicación
├── requirements.txt            # Dependencias de Python
├── build_dist.py               # Script automatizado de compilación con PyInstaller
├── README.md                   # Documentación técnica y de usuario
├── assets/
│   ├── logo/                   # Isotipo y logotipos (SVG, PNG, ICO)
│   └── screenshots/            # Capturas de pantalla de la interfaz
├── app/
│   ├── config/
│   │   ├── constants.py        # Constantes, paleta de colores y rutas
│   │   └── settings_manager.py # Persistencia de preferencias en JSON
│   ├── core/
│   │   ├── process_manager.py  # Gestión y filtrado de procesos con protección
│   │   └── startup_manager.py  # Gestión de programas de inicio
│   ├── hardware/
│   │   └── hardware_info.py    # Detección de CPU, RAM, GPU, Discos, BIOS y MACs
│   ├── licensing/
│   │   └── license_detector.py # Diagnóstico de licencia vía slmgr y WMI
│   ├── maintenance/
│   │   ├── restore_point.py    # Puntos de restauración de Windows
│   │   ├── temp_cleaner.py     # Limpieza de archivos temporales y cachés
│   │   ├── recycle_bin.py      # Operaciones con papelera vía Shell32 API
│   │   ├── registry_health.py  # Saneamiento seguro del registro con respaldo
│   │   ├── dism_service.py     # DISM ScanHealth y RestoreHealth
│   │   ├── sfc_service.py      # Comprobador de archivos de sistema (SFC)
│   │   ├── pc_boost.py         # Motor de optimización de memoria real
│   │   └── maintenance_runner.py # Ejecutor secuencial en segundo plano
│   ├── network/
│   │   ├── dns_tools.py        # Limpieza de caché DNS
│   │   ├── network_reset.py    # Winsock, TCP/IP y restablecimiento de red
│   │   ├── connectivity.py     # Diagnóstico de IP, DNS, Gateway y latencia
│   │   └── adapter_manager.py  # Detección y reinicio de adaptadores físicos
│   ├── services/
│   │   └── fast_startup.py     # Control del registro HiberbootEnabled
│   ├── themes/
│   │   └── theme_engine.py     # Hojas de estilo completas (Tema Oscuro y Claro)
│   ├── ui/
│   │   ├── main_window.py      # Ventana principal y navegación por pestañas
│   │   ├── pages/              # Páginas individuales de la suite
│   │   └── widgets/            # Tarjetas, botones, métricas y badges
│   └── utils/
│       ├── activity_log.py     # Registro persistente de operaciones
│       ├── admin_check.py      # Comprobación y elevación UAC
│       ├── helpers.py          # Formateo de bytes, duraciones y utilidades
│       └── workers.py          # Hilos de ejecución en segundo plano (QThread)
├── tests/
│   └── test_jakso.py           # Pruebas funcionales y de integración automatizadas
└── installer/
    └── jakso_installer.iss     # Script para compilador Inno Setup
```

---

## 🛠️ Requisitos de Ejecución y Desarrollo

- **Sistema Operativo:** Windows 10 o Windows 11 (64-bit recomendado).
- **Python:** 3.12 o superior.
- **Bibliotecas:**
  ```bash
  pip install -r requirements.txt
  ```

---

## 🚀 Ejecución desde Código Fuente

Para iniciar JAKSO directamente con Python:

```powershell
python main.py
```

Para ejecutar las pruebas funcionales automatizadas:

```powershell
python tests/test_jakso.py
```

---

## 📦 Compilación y Distribución

### Modalidad A: Versión Portable
La versión portable genera una carpeta autocontenida que no requiere instalación y puede ejecutarse directamente desde una memoria USB sin depender de Python:

```powershell
python build_dist.py
```
El ejecutable y sus bibliotecas quedan compilados en `dist\Jakso\Jakso.exe`.

### Modalidad B: Instalador de Windows (Inno Setup)
El archivo `installer/jakso_installer.iss` compila el instalador formal para Windows:
1. Abrir `installer/jakso_installer.iss` con **Inno Setup Compiler**.
2. Presionar **Compile** (`Ctrl + F9`).
3. El instalador `Jakso_Setup_v1.0.0.exe` se generará en `installer/output/` con soporte para creación de accesos directos, desinstalador y permisos de elevación de Administrador.

---

## 🔒 Seguridad y Buenas Prácticas

- **Sin telemetría ni publicidad.**
- **Sin descargas adicionales durante la ejecución:** Todos los iconos, estilos y herramientas son locales e independientes.
- **Protección contra daños:** Copias de seguridad automáticas antes de tocar el registro, comprobación de integridad en cada comando y protección de procesos críticos de Windows.

## 📜 Licencia

⚖️ Este proyecto (**Jakso Suite**) se distribuye bajo la **Licencia MIT**, autoría de **Daniel Venegas**.

🔓 Puedes usar, copiar, modificar, fusionar, publicar, distribuir y/o sublicenciar el software libremente, siempre que se incluya el aviso de copyright y el texto completo de la licencia. Consulta el archivo **[LICENSE](LICENSE)** para ver los términos completos.
- **Rendimiento real:** PC Boost interactúa con APIs de gestión de memoria del núcleo de Windows (`EmptyWorkingSet`), reportando valores fidedignos antes y después de cada optimización.

