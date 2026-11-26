# AETHER-X

**Tus juegos móviles. Potencia de escritorio.**

AETHER-X es un emulador profesional de Android para PC diseñado con una interfaz moderna *Dark Mode Gamer*, motor de virtualización x86_64, soporte directo para paquetes `.apk` y `.xapk`, mapeo avanzado de teclado y ratón (incluyendo **Mira Libre 360° con `F1`** para Shooters) y herramientas integradas estilo escritorio.

---

## Características Principales

- **Instalación Instantánea de `.apk` y `.xapk`**: Arrastra y suelta cualquier paquete sobre la ventana principal para extraer automáticamente su icono oficial, nombre de aplicación e instalarlo en tu biblioteca.
- **Keymapper Visual Teclado + Ratón**: Joystick `WASD`, botones táctiles personalizables y modo **Mira Libre (`F1`)** que convierte el movimiento del ratón en cámara 360° y el clic izquierdo en disparo.
- **Barra Lateral Android**: Accesos rápidos para agitar pantalla (*Shake*), volumen, rotación Horizontal/Vertical, capturas de pantalla, carpeta compartida PC-Android y navegación (`Atrás`, `Inicio`, `Multitarea`).
- **Ajustes de Rendimiento Virtual**: Configura de 1 a 8 núcleos de CPU, de 2 GB a 16 GB de RAM, límite de FPS (`60`, `90`, `120`, `240 FPS`) y perfil de dispositivo (`build.prop` virtual).
- **Instalador Oficial para Windows**: Compilación automatizada mediante GitHub Actions, PyInstaller e Inno Setup.

---

## Descarga Rápida (Windows x64)

1. Ve a la pestaña **Releases** de este repositorio.
2. Descarga **`Setup_AetherX_v1.0.exe`** desde la versión **v1.0.0**.
3. Ejecuta el asistente de instalación y abre **AETHER-X** desde tu escritorio.

---

## Ejecución y Uso Rápido desde Código Fuente

### Requisitos
- Python 3.11+
- Windows 10/11 x64 (recomendado para aceleración ADB / QEMU / XInput)

### Pasos
```bash
pip install -r requirements.txt
python setup_project.py
python main.py
```

### Controles Rápidos en Juego
- **`W A S D`**: Movimiento mediante joystick táctil virtual.
- **`F1`**: Activa o desactiva la **Mira Libre 360°** con bloqueo de cursor.
- **`Clic Izquierdo`**: Disparo táctil (en Modo Mira Libre) o toque directo en pantalla.
- **Barra Lateral Derecha**: Abre el **Editor Keymapper** para arrastrar o reasignar cualquier tecla sobre la pantalla del juego.

---

## Compilación Local del Instalador

Para compilar `dist/AETHER-X.exe` y generar `release/Setup_AetherX_v1.0.exe` localmente en Windows (con Inno Setup 6 instalado):

```bat
build_all.bat
```
