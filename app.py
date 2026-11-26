import base64
import os
import subprocess
import tempfile
from pathlib import Path

from flask import Flask, render_template_string, request

from crear_stickers import crear

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024

PAGINA = """<!doctype html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Sticker Studio</title>
<style>
body{max-width:520px;margin:auto;padding:20px;background:#0c0b14;color:#fff;font:16px/1.5 system-ui}
input,button,a.btn{box-sizing:border-box;width:100%;padding:12px;margin:6px 0 14px;border-radius:10px;border:1px solid #302b48;background:#171525;color:#fff;font:inherit}
button,a.btn{display:block;text-align:center;text-decoration:none;background:#7958e8;font-weight:700}
img{width:100%;max-width:320px;display:block;margin:auto}
</style></head><body>
<h1>✦ Sticker Studio</h1>
<p>Un video → 3 stickers animados WebP, <b>sin sonido</b>. Máximo 50 MB. El video se sube al servidor para procesarlo.</p>
<form method="post" enctype="multipart/form-data" onsubmit="this.b.disabled=true;this.b.textContent='Creando… espera'">
<input type="file" name="video" accept="video/*" required>
{% for v in inicios %}<label>Sticker {{ loop.index }}: empieza en el segundo
<input type="number" name="inicio" min="0" step="0.1" value="{{ v }}" required></label>{% endfor %}
<label>Duración (segundos)<input type="number" name="duracion" min="1" max="6" step="0.5" value="{{ duracion }}" required></label>
<button name="b">Crear stickers</button></form>
{% if error %}<p role="alert">⚠️ {{ error }}</p>{% endif %}
{% for nombre, datos in stickers %}
<img src="data:image/webp;base64,{{ datos }}" alt="{{ nombre }}">
<a class="btn" download="{{ nombre }}" href="data:image/webp;base64,{{ datos }}">Descargar {{ nombre }}</a>
{% endfor %}
{% if stickers %}<p>Para armar el pack, importa los archivos en una app de stickers compatible con WebP animado y usa «Añadir a WhatsApp». Esta web no los agrega ni los envía.</p>{% endif %}
</body></html>"""


def pagina(inicios=(0, 3, 6), duracion=3, stickers=(), error=None, codigo=200):
    return render_template_string(PAGINA, inicios=inicios, duracion=duracion,
                                  stickers=stickers, error=error), codigo


@app.get("/")
def inicio():
    return pagina()


@app.post("/")
def convertir():
    try:
        inicios = [float(x) for x in request.form.getlist("inicio")]
        duracion = float(request.form["duracion"])
    except (KeyError, ValueError):
        return pagina(error="Revisa los números.", codigo=400)
    video = request.files.get("video")
    if (not video or not video.filename or len(inicios) != 3
            or not 1 <= duracion <= 6 or not all(0 <= t <= 36000 for t in inicios)):
        return pagina(error="Elige un video y revisa los valores.", codigo=400)
    stickers = []
    with tempfile.TemporaryDirectory() as tmp:
        origen = Path(tmp) / "video"
        video.save(origen)
        for i, t in enumerate(inicios, 1):
            destino = Path(tmp) / f"sticker_{i:02}.webp"
            try:
                if crear(origen, t, duracion, destino):
                    stickers.append((destino.name, base64.b64encode(destino.read_bytes()).decode()))
            except (subprocess.SubprocessError, OSError):
                app.logger.exception("No se pudo crear el sticker %s", i)
    error = None
    if len(stickers) < 3:
        error = (f"Se crearon {len(stickers)} de 3. Revisa que los segundos existan en el video "
                 "o usa una duración menor.")
    return pagina(inicios, duracion, stickers, error)


@app.errorhandler(413)
def muy_grande(_):
    return pagina(error="El video supera los 50 MB.", codigo=413)


if __name__ == "__main__":
    app.run(port=int(os.environ.get("PORT", 5000)))
