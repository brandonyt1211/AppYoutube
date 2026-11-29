"""YT Descargador - app local para descargar videos de YouTube en MP4 o MP3."""
import hmac
import io
import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import time
import uuid
import webbrowser
from pathlib import Path

from flask import Flask, Response, abort, jsonify, render_template, request, send_file
from werkzeug.serving import make_server
import yt_dlp

APP_NAME = "YT Descargador"
VERSION = "1.2.0"
FROZEN = getattr(sys, "frozen", False)          # True dentro del .exe de PyInstaller
BASE_DIR = Path(__file__).resolve().parent
RES_DIR = Path(getattr(sys, "_MEIPASS", BASE_DIR))  # recursos empaquetados (templates, bin)
BIN_DIR = RES_DIR / "bin"
if FROZEN:
    # La carpeta de instalación puede no tener permisos de escritura: los datos van a %APPDATA%.
    DATA_DIR = Path(os.environ.get("APPDATA", Path.home())) / APP_NAME
else:
    DATA_DIR = BASE_DIR / "data"
CONFIG_FILE = DATA_DIR / "config.json"
HISTORY_FILE = DATA_DIR / "history.json"
PORT = 5123          # solo este PC (127.0.0.1)
LAN_PORT = 5124      # acceso desde otros dispositivos de la red, si se activa

DEFAULT_CONFIG = {
    "lan_access": False,         # permitir abrir la app desde el celular / la red local
    "lan_token": "",             # código secreto que va en el QR
    "download_dir": str(Path.home() / "Downloads" / "YT Descargador"),
    "default_type": "mp4",       # mp4 | mp3
    "default_video": "best",     # best | 2160 | 1440 | 1080 | 720 | 480 | 360
    "default_audio": "320",      # 320 | 256 | 192 | 128
    "embed_thumbnail": True,
    "theme": "system",           # system | dark | light
    "notify": True,
}

app = Flask(__name__, template_folder=str(RES_DIR / "templates"))
app.config["TEMPLATES_AUTO_RELOAD"] = not FROZEN
jobs = {}            # id -> estado de la descarga
lock = threading.Lock()

# ---------------------------------------------------------------- acceso desde la red
LOOPBACK = {"127.0.0.1", "::1"}
# Rutas que actúan sobre el PC (abrir archivos/carpetas, cambiar ajustes): solo desde el propio PC.
PC_ONLY = {"choose_folder", "open_item", "reveal_item", "open_folder", "lan_get", "lan_set",
           "lan_regenerate", "lan_qr"}


def is_remote():
    return request.remote_addr not in LOOPBACK


@app.before_request
def guard_remote():
    if not is_remote():
        return None
    cfg = get_config()
    token = cfg.get("lan_token") or ""
    given = request.args.get("k") or request.cookies.get("lan_k") or ""
    if not (cfg.get("lan_access") and token and hmac.compare_digest(given, token)):
        return Response(
            "<meta name=viewport content='width=device-width'><body style='font:16px system-ui;padding:24px;"
            "background:#0b0b12;color:#eee'><h2>Acceso no autorizado</h2><p>Escanea el código QR que aparece "
            "en YT Descargador, en tu PC: <b>Ajustes → Usar desde el celular</b>.</p></body>",
            status=403, mimetype="text/html")
    if request.endpoint in PC_ONLY:
        abort(403)
    return None


@app.after_request
def remember_token(resp):
    # Si entró con ?k=... desde el QR, se guarda en una cookie para no tener que repetirlo.
    if is_remote() and request.args.get("k"):
        resp.set_cookie("lan_k", request.args["k"], max_age=365 * 86400, httponly=True, samesite="Lax")
    return resp


def lan_ip():
    """IP de este PC en la red local (la que usaría para salir a internet)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


lan = {"server": None, "error": None}


def lan_url():
    return f"http://{lan_ip()}:{LAN_PORT}/?k={get_config()['lan_token']}"


def lan_start():
    if lan["server"]:
        return
    try:
        srv = make_server("0.0.0.0", LAN_PORT, app, threaded=True)
    except OSError as e:
        lan["error"] = f"No se pudo abrir el puerto {LAN_PORT}: {e.strerror or e}"
        return
    lan.update(server=srv, error=None)
    threading.Thread(target=srv.serve_forever, daemon=True).start()


def lan_stop():
    srv = lan["server"]
    if srv:
        lan["server"] = None
        srv.shutdown()
        srv.server_close()


# ---------------------------------------------------------------- persistencia
def load_json(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def save_json(path, data):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def get_config():
    return {**DEFAULT_CONFIG, **load_json(CONFIG_FILE, {})}


def get_history():
    return load_json(HISTORY_FILE, [])


# ---------------------------------------------------------------- ffmpeg / yt-dlp
def ensure_ffmpeg():
    """Usa ffmpeg de ./bin (o el empaquetado), el del sistema, o copia el de imageio-ffmpeg."""
    exe = "ffmpeg.exe" if os.name == "nt" else "ffmpeg"
    if (BIN_DIR / exe).exists() or FROZEN:
        return str(BIN_DIR)
    if shutil.which("ffmpeg"):
        return None
    import imageio_ffmpeg
    BIN_DIR.mkdir(exist_ok=True)
    shutil.copy(imageio_ffmpeg.get_ffmpeg_exe(), BIN_DIR / exe)
    return str(BIN_DIR)


FFMPEG_LOCATION = ensure_ffmpeg()
# Deno: en el .exe va en bin/; instalado por pip vive junto a python.exe del entorno virtual.
os.environ["PATH"] = os.pathsep.join([str(BIN_DIR), os.path.dirname(sys.executable), os.environ.get("PATH", "")])


def base_opts():
    opts = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        # YouTube necesita un motor JavaScript; se usa Deno o Node si están instalados.
        "js_runtimes": {"deno": {}, "node": {}},
    }
    if FFMPEG_LOCATION:
        opts["ffmpeg_location"] = FFMPEG_LOCATION
    return opts


def fmt_size(n):
    if not n:
        return None
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.0f} {unit}" if unit in ("B", "KB") else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


def clean_error(e):
    msg = str(e).replace("ERROR: ", "")
    if "Unsupported URL" in msg or "is not a valid URL" in msg:
        return "La URL no es válida o no es de un video compatible."
    if "Private video" in msg:
        return "Este video es privado."
    if "Video unavailable" in msg:
        return "El video no está disponible."
    if "Sign in to confirm" in msg:
        return "YouTube pide iniciar sesión para este video (restricción de edad o anti-bots)."
    if "Cancelado" in msg:
        return "Descarga cancelada."
    return msg[:300]


def open_path(path, reveal=False):
    if not path or not os.path.exists(path):
        return False
    if sys.platform == "win32":
        if reveal:
            subprocess.Popen(["explorer", f"/select,{os.path.normpath(path)}"])
        else:
            os.startfile(path)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", "-R", path] if reveal else ["open", path])
    else:
        subprocess.Popen(["xdg-open", os.path.dirname(path) if reveal else path])
    return True


# ---------------------------------------------------------------- rutas
@app.get("/")
def index():
    return render_template("index.html")


@app.route("/api/config", methods=["GET", "POST"])
def config():
    if request.method == "POST":
        cfg = get_config()
        blocked = {"download_dir"} if is_remote() else set()   # la carpeta del PC solo se cambia en el PC
        for k, v in (request.json or {}).items():
            if (k in DEFAULT_CONFIG and not k.startswith("lan_") and k not in blocked
                    and type(v) is type(DEFAULT_CONFIG[k])):
                cfg[k] = v
        save_json(CONFIG_FILE, cfg)
    return jsonify(get_config())


@app.post("/api/choose-folder")
def choose_folder():
    """Abre el diálogo nativo de selección de carpeta en un proceso aparte (no bloquea Flask).

    El proceso hijo es este mismo programa con --choose-folder; escribe la ruta en un archivo
    temporal porque el .exe sin consola no tiene stdout.
    """
    import tempfile
    current = get_config()["download_dir"]
    fd, result_file = tempfile.mkstemp(suffix=".txt")
    os.close(fd)
    cmd = [sys.executable] + ([] if FROZEN else [str(Path(__file__).resolve())])
    try:
        subprocess.run(cmd + ["--choose-folder", current, result_file], timeout=600)
        out = Path(result_file).read_text(encoding="utf-8").strip()
    except (subprocess.TimeoutExpired, OSError):
        out = ""
    finally:
        Path(result_file).unlink(missing_ok=True)
    if not out:
        return jsonify(cancelled=True, **get_config())
    cfg = get_config()
    cfg["download_dir"] = str(Path(out))
    save_json(CONFIG_FILE, cfg)
    return jsonify(cfg)


@app.post("/api/info")
def info():
    url = (request.json or {}).get("url", "").strip()
    if not url:
        return jsonify(error="Pega una URL de YouTube."), 400
    try:
        with yt_dlp.YoutubeDL(base_opts()) as ydl:
            data = ydl.extract_info(url, download=False)
    except Exception as e:  # noqa: BLE001
        return jsonify(error=clean_error(e)), 400

    formats = data.get("formats") or []
    audios = [f for f in formats if f.get("vcodec") == "none" and f.get("acodec") not in (None, "none")]
    best_audio = max(audios, key=lambda f: f.get("abr") or 0, default=None) or {}
    audio_size = best_audio.get("filesize") or best_audio.get("filesize_approx") or 0
    duration = data.get("duration") or 0

    # Una opción por resolución. El tamaño se estima con el formato que se descargará:
    # H.264 si existe; si no, el de mayor bitrate (sin contar HLS, que no informa tamaño).
    by_height = {}
    for f in formats:
        h = f.get("height")
        if not h or f.get("vcodec") in (None, "none"):
            continue
        is_hls = "m3u8" in (f.get("protocol") or "")
        score = (not is_hls, (f.get("vcodec") or "").startswith("avc1"), f.get("fps") or 0, f.get("tbr") or 0)
        cur = by_height.get(h)
        if not cur or score > cur["_score"]:
            size = f.get("filesize") or f.get("filesize_approx")
            if not size and f.get("tbr") and duration:
                size = f["tbr"] * 1000 / 8 * duration
            size = (size or 0) + (audio_size if f.get("acodec") in (None, "none") else 0)
            by_height[h] = {"fps": f.get("fps"), "size": size, "_score": score}

    video_options = []
    for h in sorted(by_height, reverse=True):
        o = by_height[h]
        fps = int(o["fps"]) if o["fps"] else None
        tag = "4K" if h >= 2160 else "2K" if h >= 1440 else "Full HD" if h >= 1080 else "HD" if h >= 720 else ""
        video_options.append({
            "value": str(h), "label": f"{h}p", "fps": fps if fps and fps > 30 else None,
            "tag": tag, "size": fmt_size(o["size"]),
        })

    audio_options = []
    for kbps, tag in ((320, "Máxima"), (256, "Alta"), (192, "Buena"), (128, "Ligera")):
        est = fmt_size(duration * kbps * 1000 / 8) if duration else None
        audio_options.append({"value": str(kbps), "label": f"{kbps} kbps", "tag": tag, "size": est})

    return jsonify(
        title=data.get("title"),
        channel=data.get("uploader") or data.get("channel"),
        thumbnail=data.get("thumbnail"),
        duration=duration,
        views=data.get("view_count"),
        url=data.get("webpage_url") or url,
        video=video_options,
        audio=audio_options,
    )


class Cancelled(Exception):
    pass


def run_download(job_id):
    job = jobs[job_id]
    cfg = get_config()
    out_dir = Path(cfg["download_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)

    def hook(d):
        if job.get("cancel"):
            raise Cancelled("Cancelado")
        if d["status"] == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            done = d.get("downloaded_bytes") or 0
            speed = fmt_size(d.get("speed"))
            # Video y audio se bajan por separado: se reparte la barra en dos tramos.
            part = job.setdefault("_part", 0)
            pct = done / total * 100 if total else 0
            if job["type"] == "mp4" and job.get("_parts", 1) == 2:
                pct = (part * 100 + pct) / 2
            job.update(status="downloading", percent=round(max(pct, job.get("percent", 0)), 1),
                       speed=speed and speed + "/s", eta=d.get("eta"))
        elif d["status"] == "finished":
            job["_part"] = job.get("_part", 0) + 1

    def pp_hook(d):
        if d["status"] == "started":
            job.update(status="processing", speed=None, eta=None)
        fp = d.get("info_dict", {}).get("filepath")
        if d["status"] == "finished" and fp:
            job["file"] = fp

    opts = base_opts()
    opts.update(
        outtmpl=str(out_dir / "%(title)s [%(id)s].%(ext)s"),
        progress_hooks=[hook],
        postprocessor_hooks=[pp_hook],
        windowsfilenames=True,
        overwrites=True,
    )
    if job["type"] == "mp3":
        pps = [{"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": job["quality"]},
               {"key": "FFmpegMetadata"}]
        if cfg["embed_thumbnail"]:
            opts["writethumbnail"] = True
            pps.append({"key": "EmbedThumbnail"})
        opts.update(format="bestaudio/best", postprocessors=pps)
    else:
        h = int(job["quality"])
        # Prioriza H.264 + AAC (máxima compatibilidad); si no existe en esa altura, usa VP9/AV1.
        opts.update(
            format=(
                f"bv*[height={h}][vcodec^=avc1]+ba[ext=m4a]/"
                f"bv*[height={h}]+ba[ext=m4a]/bv*[height={h}]+ba/"
                f"b[height={h}]/bv*[height<={h}]+ba/b[height<={h}]/b"
            ),
            merge_output_format="mp4",
            postprocessors=[{"key": "FFmpegMetadata"}],
        )
        if cfg["embed_thumbnail"]:
            opts["writethumbnail"] = True
            opts["postprocessors"].append({"key": "EmbedThumbnail"})
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(job["url"], download=False)
            job["_vid"] = info.get("id")
            job["title"] = info.get("title") or job["title"]
            job["thumbnail"] = info.get("thumbnail") or job["thumbnail"]
            job["_parts"] = len(info.get("requested_formats") or [None])
            ydl.process_ie_result(info, download=True)
            if not job.get("file"):
                job["file"] = ydl.prepare_filename(info)
        f = job.get("file")
        size = os.path.getsize(f) if f and os.path.exists(f) else 0
        job.update(status="done", percent=100, name=Path(f).name if f else "", size=fmt_size(size))
        entry = {
            "id": job_id, "title": job["title"], "thumbnail": job["thumbnail"], "url": job["url"],
            "type": job["type"], "quality": job["label"], "file": f, "name": job["name"],
            "size": job["size"], "date": time.time(),
        }
        with lock:
            hist = get_history()
            hist.insert(0, entry)
            save_json(HISTORY_FILE, hist[:500])
    except Cancelled:
        job.update(status="cancelled", error="Descarga cancelada.")
        # Borra los archivos a medias que deja yt-dlp.
        vid = job.get("_vid")
        if vid:
            for p in out_dir.glob(f"*[[]{vid}[]]*"):
                if p.suffix in (".part", ".ytdl") or ".part-Frag" in p.name or p.suffix in (".webp", ".jpg"):
                    p.unlink(missing_ok=True)
    except Exception as e:  # noqa: BLE001
        job.update(status="cancelled" if job.get("cancel") else "error", error=clean_error(e))


@app.post("/api/download")
def download():
    body = request.json or {}
    kind, quality = body.get("type"), str(body.get("quality", ""))
    if kind not in ("mp3", "mp4") or not body.get("url") or not quality.isdigit():
        return jsonify(error="Parámetros inválidos."), 400
    job_id = uuid.uuid4().hex[:10]
    jobs[job_id] = {
        "id": job_id, "status": "starting", "percent": 0, "url": body["url"], "type": kind,
        "quality": quality, "label": body.get("label") or quality,
        "title": body.get("title") or "Video", "thumbnail": body.get("thumbnail"),
        "created": time.time(),
    }
    threading.Thread(target=run_download, args=(job_id,), daemon=True).start()
    return jsonify(id=job_id)


def public(job):
    return {k: v for k, v in job.items() if not k.startswith("_") and k not in ("file", "cancel")}


@app.get("/api/jobs")
def list_jobs():
    return jsonify(sorted((public(j) for j in jobs.values()), key=lambda j: -j["created"]))


@app.post("/api/jobs/<job_id>/cancel")
def cancel_job(job_id):
    if job_id in jobs:
        jobs[job_id]["cancel"] = True
    return jsonify(ok=True)


@app.post("/api/jobs/clear")
def clear_jobs():
    for k in [k for k, j in jobs.items() if j["status"] in ("done", "error", "cancelled")]:
        jobs.pop(k)
    return jsonify(ok=True)


@app.get("/api/history")
def history():
    hist = get_history()
    remote = is_remote()
    for h in hist:
        h["exists"] = bool(h.get("file")) and os.path.exists(h["file"])
        if remote:
            h.pop("file", None)  # no mostrar rutas del PC a otros dispositivos
    return jsonify(hist)


@app.delete("/api/history/<hid>")
def delete_history(hid):
    with lock:
        save_json(HISTORY_FILE, [h for h in get_history() if h["id"] != hid])
    return jsonify(ok=True)


@app.delete("/api/history")
def clear_history():
    with lock:
        save_json(HISTORY_FILE, [])
    return jsonify(ok=True)


def find_file(item_id):
    if item_id in jobs:
        return jobs[item_id].get("file")
    return next((h.get("file") for h in get_history() if h["id"] == item_id), None)


@app.post("/api/open/<item_id>")
def open_item(item_id):
    return jsonify(ok=open_path(find_file(item_id)))


@app.post("/api/reveal/<item_id>")
def reveal_item(item_id):
    return jsonify(ok=open_path(find_file(item_id), reveal=True))


@app.post("/api/open-folder")
def open_folder():
    d = get_config()["download_dir"]
    Path(d).mkdir(parents=True, exist_ok=True)
    return jsonify(ok=open_path(d))


@app.get("/api/version")
def version():
    return jsonify(app=APP_NAME, version=VERSION, yt_dlp=yt_dlp.version.__version__)


@app.get("/api/whoami")
def whoami():
    return jsonify(remote=is_remote())


@app.get("/api/file/<item_id>")
def get_file(item_id):
    """Entrega el archivo descargado al navegador (para guardarlo en el celular u otro equipo)."""
    f = find_file(item_id)
    if not f or not os.path.isfile(f):
        abort(404)
    return send_file(f, as_attachment=True, download_name=Path(f).name, conditional=True)


def lan_state():
    cfg = get_config()
    on = bool(cfg["lan_access"] and lan["server"])
    return {"enabled": cfg["lan_access"], "running": on, "error": lan["error"],
            "url": lan_url() if on else None, "ip": lan_ip(), "port": LAN_PORT}


@app.get("/api/lan")
def lan_get():
    return jsonify(lan_state())


@app.post("/api/lan")
def lan_set():
    enabled = bool((request.json or {}).get("enabled"))
    cfg = get_config()
    cfg["lan_access"] = enabled
    if enabled and not cfg["lan_token"]:
        cfg["lan_token"] = secrets.token_urlsafe(9)
    save_json(CONFIG_FILE, cfg)
    if enabled:
        lan_start()
    else:
        lan_stop()
        lan["error"] = None
    return jsonify(lan_state())


@app.post("/api/lan/regenerate")
def lan_regenerate():
    """Nuevo código: los dispositivos que ya entraron tendrán que volver a escanear el QR."""
    cfg = get_config()
    cfg["lan_token"] = secrets.token_urlsafe(9)
    save_json(CONFIG_FILE, cfg)
    return jsonify(lan_state())


@app.get("/api/lan/qr.svg")
def lan_qr():
    import segno
    if not lan["server"]:
        abort(404)
    buf = io.BytesIO()
    segno.make(lan_url(), error="m").save(buf, kind="svg", scale=8, border=2, dark="#16161f", light="#ffffff")
    return Response(buf.getvalue(), mimetype="image/svg+xml", headers={"Cache-Control": "no-store"})


# ---------------------------------------------------------------- arranque
URL = f"http://127.0.0.1:{PORT}"


def pick_folder_cli(initial, out_file):
    """Modo --choose-folder: muestra el diálogo de carpeta y escribe la elección en out_file."""
    import tkinter as tk
    from tkinter import filedialog
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    path = filedialog.askdirectory(initialdir=initial, title="Elige la carpeta de descargas")
    Path(out_file).write_text(path or "", encoding="utf-8")


def already_running():
    import urllib.request
    try:
        with urllib.request.urlopen(URL + "/api/version", timeout=1.5) as r:
            return json.load(r).get("app") == APP_NAME
    except Exception:  # noqa: BLE001
        return False


def message_box(text):
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, text, APP_NAME, 0x10)
    else:
        print(text)


def run_with_tray(server):
    """Servidor en segundo plano + ícono en la bandeja del sistema para abrir/cerrar la app."""
    import pystray
    from icon import make_icon

    def open_app(*_):
        webbrowser.open(URL)

    def open_downloads(*_):
        d = get_config()["download_dir"]
        Path(d).mkdir(parents=True, exist_ok=True)
        open_path(d)

    def quit_app(icon, _):
        icon.stop()
        server.shutdown()
        os._exit(0)  # corta también las descargas en curso

    tray = pystray.Icon(
        "yt-descargador", make_icon(64), f"{APP_NAME} {VERSION}",
        menu=pystray.Menu(
            pystray.MenuItem("Abrir YT Descargador", open_app, default=True),
            pystray.MenuItem("Abrir carpeta de descargas", open_downloads),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Salir", quit_app),
        ),
    )
    threading.Thread(target=server.serve_forever, daemon=True).start()
    tray.run()


def main():
    if "--choose-folder" in sys.argv:
        i = sys.argv.index("--choose-folder")
        pick_folder_cli(sys.argv[i + 1], sys.argv[i + 2])
        return

    if FROZEN and sys.stdout is None:
        # El .exe no tiene consola: los mensajes van a un archivo de registro.
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        log = open(DATA_DIR / "app.log", "w", encoding="utf-8", buffering=1)  # noqa: SIM115
        sys.stdout = sys.stderr = log

    open_browser = "--no-browser" not in sys.argv
    if already_running():
        if open_browser:
            webbrowser.open(URL)
        return

    try:
        server = make_server("127.0.0.1", PORT, app, threaded=True)
    except OSError:
        message_box(f"No se pudo iniciar: el puerto {PORT} está ocupado por otro programa.")
        sys.exit(1)
    if get_config()["lan_access"]:
        lan_start()

    if open_browser:
        threading.Timer(0.8, lambda: webbrowser.open(URL)).start()
    print(f"{APP_NAME} {VERSION} corriendo en {URL}")

    use_tray = FROZEN or "--tray" in sys.argv
    if use_tray:
        try:
            run_with_tray(server)
            return
        except Exception as e:  # noqa: BLE001
            print("Bandeja no disponible:", e)
    print("Pulsa Ctrl+C para cerrar.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
