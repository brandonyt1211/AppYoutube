<div align="center">

# ⬇️ YT Descargador

**Descarga videos de YouTube en MP4 (hasta 4K 60 fps) o MP3 (hasta 320 kbps), solo pegando el enlace.**

App local, gratuita, de código abierto y sin anuncios.

[🌐 Página web](https://brandonyt1211.github.io/AppYoutube/) · [⬇️ Descargar ZIP](https://github.com/brandonyt1211/AppYoutube/archive/refs/heads/main.zip)

![Captura de la app](docs/img/app-descargar.jpg)

</div>

## ✨ Funciones

- 🎬 **MP4 en todas las calidades del video**: 144p hasta 4K, incluyendo 60 fps, con el tamaño estimado de cada una
- 🎵 **MP3** a 320 / 256 / 192 / 128 kbps, con portada y metadatos incrustados
- ⚡ **Cola de descargas** en paralelo, con progreso, velocidad, tiempo restante, cancelar y reintentar
- 📂 **Elige la carpeta de descargas** con el selector nativo de tu sistema
- 🕘 **Historial** con búsqueda, filtros y botones para reproducir o abrir la carpeta
- ⚙️ **Ajustes**: formato y calidad predeterminados, incrustar miniatura, notificaciones
- 🌗 **Tema claro y oscuro**, animaciones y diseño adaptable a celular
- 🎯 Prefiere **H.264 + AAC** para que el MP4 se reproduzca en cualquier reproductor

## 🚀 Instalación (Windows)

1. Instala [Python 3.10+](https://www.python.org/downloads/) y marca **"Add python.exe to PATH"**.
2. Descarga el [ZIP](https://github.com/brandonyt1211/AppYoutube/archive/refs/heads/main.zip) y descomprímelo donde quieras.
3. Haz doble clic en **`Iniciar.bat`**.

La primera vez crea un entorno virtual e instala todo lo necesario (yt-dlp, Flask, ffmpeg y Deno). Después abre la app en tu navegador en `http://127.0.0.1:5123`.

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
| Flask | Sirve la interfaz web local |

Los ajustes y el historial se guardan en `data/`. `Iniciar.bat` actualiza yt-dlp en cada arranque, porque YouTube cambia seguido.

## ⚖️ Aviso legal

Usa esta herramienta solo con contenido propio, de dominio público, con licencia que permita su descarga o con permiso del autor. Respeta los [Términos de servicio de YouTube](https://www.youtube.com/t/terms) y los derechos de autor. Este proyecto no está afiliado a YouTube ni a Google.

## 📄 Licencia

[MIT](LICENSE)
