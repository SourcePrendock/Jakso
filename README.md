# 🛡️ JAKSO Windows Maintenance Suite

**JAKSO** es una suite integral de escritorio para **Windows 10 y Windows 11**, desarrollada en **Python y PySide6 (Qt 6.12)**, diseñada para centralizar el diagnóstico de hardware, el mantenimiento preventivo, la limpieza profunda, la auditoría de licencias y la optimización del rendimiento del sistema operativo en una interfaz moderna, fluida y libre de congelamientos.

---

## 🎯 ¿Qué es y para qué sirve?

Con el uso diario, Windows acumula archivos temporales, cachés residuales de navegadores y actualizaciones, servicios innecesarios en segundo plano y entradas de inicio que degradan los tiempos de arranque y el consumo de memoria RAM. 

**JAKSO** unifica en una sola herramienta nativa todas las utilidades técnicas esenciales que normalmente requieren ejecutar múltiples comandos de consola, scripts dispersos o herramientas de terceros, garantizando operaciones seguras mediante puntos de restauración automáticos, copias de seguridad del registro y ejecución asíncrona en segundo plano.

---

## ✨ Características Principales

### 📊 Monitorización en Tiempo Real (`Inicio`)
* Supervisión continua y no bloqueante del uso de **CPU**, **Memoria RAM**, **Almacenamiento principal (`C:`)** y **Procesos activos**.
* Visualización directa de especificaciones clave del procesador, consumo de memoria y temperatura del sistema, junto con el estado de activación de Windows.

### 🧹 Mantenimiento Preventivo y Limpieza (`Mantenimiento`)
* **Mantenimiento Rápido:** Crea un punto de restauración preventivo, depura archivos temporales (`%TEMP%`, `Windows\Temp`, `CrashDumps`, `INetCache`, miniaturas y residuos de Windows Update), aplica saneamiento seguro del registro (`HKCU` con respaldo `.reg` automático) y vacía la papelera de reciclaje sin errores de sistema.
* **Mantenimiento Preventivo Completo:** Ejecuta de forma secuencial el punto de restauración, limpieza profunda, análisis y reparación de la imagen de Windows mediante **DISM** (`/ScanHealth` y `/RestoreHealth`) y verificación de integridad de archivos protegidos con **SFC** (`/scannow`).
* **Limpieza y Restablecimiento de Navegadores:** Detecta automáticamente los perfiles instalados de **Google Chrome, Brave, Microsoft Edge, Opera, Opera GX y Mozilla Firefox**, permitiendo purgar caché web/shaders, cookies temporales e historial sin comprometer contraseñas ni extensiones sincronizadas.
* **Herramientas Individuales:** Ejecución independiente y bajo demanda de cada módulo de limpieza o reparación.

### 🔧 Herramientas Avanzadas de Diagnóstico (`Herramientas`)
* **Diagnóstico de Licenciamiento (Windows + Office):** Identifica edición, compilación, estado de activación, canal (`Retail`, `OEM`, `Volume/KMS`), expiración y clave parcial tanto del sistema operativo Windows como de instalaciones de **Microsoft Office**.
* **Optimización y Diagnóstico de Red:** Verifica latencia a Internet, resolución DNS, puerta de enlace activa y permite ejecutar acciones de reparación (`flushdns`, reinicio de Winsock, restablecimiento TCP/IP, liberación/renovación de IP y reinicio de adaptadores físicos).
* **Diagnóstico de Batería:** Calcula el porcentaje de vida útil real (`1%` a `100%`), ciclos de carga acumulados, capacidad de diseño frente a capacidad actual (`mWh`), química y estado energético (con detección automática para equipos de escritorio sin batería).

### 🚀 Control de Arranque y Optimización de Memoria (`Inicio de Windows`)
* **Gestor de Aplicaciones de Inicio:** Lista, habilita o deshabilita programas residentes configurados en el registro (`HKCU\Run` y `HKLM\Run`) para acelerar el arranque del sistema.
* **Control de Inicio Rápido (`Hiberboot`):** Permite desactivar el apagado híbrido de Windows de forma silenciosa para garantizar apagados en frío reales y evitar conflictos de controladores o actualizaciones.
* **Optimización de RAM (`Mejorar RAM`):** Deshabilita el servicio `SysMain` (Superfetch) y `EnablePrefetcher` en el registro para liberar memoria en espera y reducir lecturas innecesarias en unidades SSD.

### 🖥️ Auditoría de Hardware y Trazabilidad (`Acerca de` e `Historial`)
* **Inventario Detallado del Equipo:** Muestra placa base, modelo exacto, CPU, frecuencia, RAM (capacidad, velocidad y tipo), GPU, VRAM, direcciones MAC físicas y estado de unidades de almacenamiento, con exportación rápida al portapapeles.
* **Historial y Auditoría Cronológica:** Registra cada tarea ejecutada por la suite con fecha, hora, duración, resultado (`OK`, `ADVERTENCIA`, `ERROR`) y detalle técnico, permitiendo exportar informes completos en formato `.txt`.

---

## ⚙️ Arquitectura y Tecnología

* **Lenguaje y Framework:** Python 3 + PySide6 (Qt 6.12 para Windows).
* **Arquitectura Asíncrona:** Implementación de **Carga Diferida (Lazy Loading)** por vista y ejecución multi-hilo mediante `QThread` y señales Qt para mantener una interfaz fluida (`< 16 ms`) durante consultas WMI, PowerShell y operaciones de disco.
* **Interfaz Adaptable:** Motor de estilos QSS personalizado con cambio instantáneo entre **Tema Oscuro** y **Tema Claro** desde la barra lateral.
* **Distribución Nativa:** Empaquetado en binario ejecutable de 64 bits con privilegios UAC elevados e instalador profesional para Windows.

---

## 📋 Requisitos del Sistema

* **Sistema Operativo:** Windows 10 / Windows 11 (Arquitectura de 64 bits).
* **Permisos:** Privilegios de Administrador (solicitados automáticamente al iniciar para tareas de mantenimiento, registro y servicios).
