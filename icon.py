"""Dibuja el ícono de YT Descargador con Pillow (se usa en la bandeja y para generar el .ico)."""
from PIL import Image, ImageDraw


def make_icon(size=256):
    s = 4  # supermuestreo para bordes suaves
    n = size * s
    # Degradado diagonal rojo -> naranja
    grad = Image.new("RGB", (n, n))
    px = grad.load()
    a, b = (255, 59, 92), (255, 122, 69)
    for y in range(n):
        for x in range(n):
            t = (x + y) / (2 * n - 2)
            px[x, y] = tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))
    mask = Image.new("L", (n, n), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, n - 1, n - 1), radius=int(n * 0.28), fill=255)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    img.paste(grad, (0, 0), mask)

    # Flecha de descarga blanca
    d = ImageDraw.Draw(img)
    w = int(n * 0.085)
    cx = n // 2
    d.line((cx, int(n * 0.22), cx, int(n * 0.62)), fill="white", width=w)
    d.line((int(n * 0.31), int(n * 0.45), cx, int(n * 0.64)), fill="white", width=w, joint="curve")
    d.line((int(n * 0.69), int(n * 0.45), cx, int(n * 0.64)), fill="white", width=w, joint="curve")
    d.line((int(n * 0.27), int(n * 0.78), int(n * 0.73), int(n * 0.78)), fill="white", width=w)
    for p in [(cx, int(n * 0.22)), (int(n * 0.31), int(n * 0.45)), (int(n * 0.69), int(n * 0.45)),
              (int(n * 0.27), int(n * 0.78)), (int(n * 0.73), int(n * 0.78)), (cx, int(n * 0.64))]:
        r = w // 2
        d.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill="white")
    return img.resize((size, size), Image.LANCZOS)


if __name__ == "__main__":
    import sys
    from pathlib import Path
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "assets/icon.ico")
    out.parent.mkdir(parents=True, exist_ok=True)
    big = make_icon(256)
    big.save(out, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    big.save(out.with_suffix(".png"))
    print("Icono guardado en", out)
