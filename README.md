<div align="center">

# ⬇️ YT Descargador

**Descarga videos de YouTube en MP4 (hasta 4K 60 fps) o MP3 (hasta 320 kbps), solo pegando el enlace.**

App local, gratuita, de código abierto y sin anuncios.

[⬇️ Descargar para Windows](https://github.com/brandonyt1211/AppYoutube/releases/latest/download/YT-Descargador-setup.exe) · [📦 Portable](https://github.com/brandonyt1211/AppYoutube/releases/latest/download/YT-Descargador-portable.zip) · [🌐 Página web](https://brandonyt1211.github.io/AppYoutube/)

![Captura de la app](docs/img/app-descargar.jpg)

</div>

## ✨ Funciones

- 🎬 **MP4 en todas las calidades del video**: 144p hasta 4K, incluyendo 60 fps, con el tamaño estimado de cada una
- 🎵 **MP3** a 320 / 256 / 192 / 128 kbps, con portada y metadatos incrustados
- ⚡ **Cola de descargas** en paralelo, con progreso, velocidad, tiempo restante, cancelar y reintentar
- 📂 **Elige la carpeta de descargas** con el selector nativo de tu sistema
- 🕘 **Historial** con búsqueda, filtros y botones para reproducir o abrir la carpeta
- ⚙️ **Ajustes**: formato y calidad predeterminados, incrustar miniatura, notificaciones
- 📱 **Úsala desde el celular**: activa el acceso en Ajustes y escanea el código QR desde cualquier dispositivo en tu Wi-Fi; lo que descargues ahí se guarda en ese dispositivo. Apagado por defecto y protegido con un código secreto
- 🌗 **Tema claro y oscuro**, animaciones y diseño adaptable a celular
- 🎯 Prefiere **H.264 + AAC** para que el MP4 se reproduzca en cualquier reproductor

## 🚀 Instalación (Windows, sin Python)

1. Descarga **[YT-Descargador-setup.exe](https://github.com/brandonyt1211/AppYoutube/releases/latest/download/YT-Descargador-setup.exe)**.
2. Ábrelo, elige la carpeta de instalación y, si quieres, el acceso directo en el escritorio. No pide permisos de administrador.
3. Abre **YT Descargador**: se abre en tu navegador y queda un ícono en la bandeja del sistema (junto al reloj) para abrirla otra vez o salir.

¿Prefieres no instalar nada? Usa la [versión portable](https://github.com/brandonyt1211/AppYoutube/releases/latest/download/YT-Descargador-portable.zip): descomprime y abre `YT Descargador.exe`.

> Windows SmartScreen puede avisar porque el programa no está firmado: pulsa **Más información → Ejecutar de todas formas**.

Los ajustes y el historial se guardan en `%APPDATA%\YT Descargador`.

## 🐍 Desde el código (Windows)

Con [Python 3.10+](https://www.python.org/downloads/) instalado, haz doble clic en **`Iniciar.bat`**: crea un entorno virtual, instala todo y actualiza yt-dlp en cada arranque.

## 🐧 macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

> En Linux necesitas `python3-tk` para el selector de carpetas.

## 🧩 Cómo funciona

| Pieza | Para qué |
|---|---|
| [yt-dlp](https://github.com/yt-dlp/yt-dlp) | Lee la información del video y descarga los formatos |
| ffmpeg (vía `imageio-ffmpeg`) | Une video y audio y convierte a MP3 |
| Deno (vía pip) | Motor JavaScript que YouTube exige para algunos formatos |
| Flask | Sirve la interfaz web local (`127.0.0.1:5123`; y `:5124` en la red si activas el acceso desde el celular) |
| segno | Genera el código QR para abrir la app desde el celular |

Desde el código, los ajustes y el historial se guardan en `data/`.

## 🛠️ Compilar el .exe

```powershell
powershell -ExecutionPolicy Bypass -File build.ps1
```

Genera `dist\YT Descargador\` y `release\YT-Descargador-portable.zip` con PyInstaller, más `release\YT-Descargador-setup.exe` si tienes [Inno Setup 6](https://jrsoftware.org/isinfo.php).

Para publicar una versión nueva tienes dos opciones:

- **En la nube:** pestaña **Actions → Compilar y publicar → Run workflow** ([release.yml](.github/workflows/release.yml)). Compila con el yt-dlp más reciente y crea la release.
- **Desde tu PC:** sube el número en `VERSION` de `app.py`, ejecuta `build.ps1` y luego:

  ```powershell
  gh release create v1.2.0 release\YT-Descargador-setup.exe release\YT-Descargador-portable.zip --title "YT Descargador 1.2.0"
  ```

## ⚖️ Aviso legal

Usa esta herramienta solo con contenido propio, de dominio público, con licencia que permita su descarga o con permiso del autor. Respeta los [Términos de servicio de YouTube](https://www.youtube.com/t/terms) y los derechos de autor. Este proyecto no está afiliado a YouTube ni a Google.

## 📄 Licencia

[MIT](LICENSE)
