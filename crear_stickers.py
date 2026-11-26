#!/usr/bin/env python3
"""Crea stickers animados WebP (512x512, sin sonido) a partir de un video.

Requiere: ffmpeg y Pillow (pip install pillow)
Uso:      python crear_stickers.py video.mp4 --inicios 0 5 10 --duracion 3
"""
import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

LIMITE = 500 * 1024
INTENTOS = [(12, 70), (10, 55), (10, 40), (8, 30), (6, 20), (5, 10), (4, 1)]


def crear(video, inicio, duracion, salida):
    for fps, calidad in INTENTOS:
        with tempfile.TemporaryDirectory() as tmp:
            filtro = (f"fps={fps},scale=512:512:force_original_aspect_ratio=increase,"
                      "crop=512:512")
            subprocess.run(
                ["ffmpeg", "-loglevel", "error", "-ss", str(inicio), "-t", str(duracion),
                 "-i", str(video), "-vf", filtro, f"{tmp}/%04d.png"], check=True)
            cuadros = [Image.open(p).convert("RGBA") for p in sorted(Path(tmp).glob("*.png"))]
            if len(cuadros) < 2:
                print(f"No hay suficiente video en el segundo {inicio}.")
                return False
            cuadros[0].save(salida, "WEBP", save_all=True, append_images=cuadros[1:],
                            duration=round(1000 / fps), loop=0, quality=calidad)
        if salida.stat().st_size <= LIMITE:
            print(f"Creado: {salida} ({salida.stat().st_size // 1024} KB)")
            return True
    salida.unlink()
    print(f"El sticker del segundo {inicio} supera 500 KB. Usa una duración menor.")
    return False


def main():
    ap = argparse.ArgumentParser(description="Video a stickers animados WebP (sin sonido)")
    ap.add_argument("video", type=Path)
    ap.add_argument("--inicios", type=float, nargs="+", default=[0, 3, 6],
                    help="segundo donde empieza cada sticker")
    ap.add_argument("--duracion", type=float, default=3)
    ap.add_argument("--salida", type=Path, default=Path("stickers"))
    a = ap.parse_args()
    if not shutil.which("ffmpeg"):
        sys.exit("Falta ffmpeg. Instálalo y vuelve a probar.")
    if not a.video.is_file():
        sys.exit("No encuentro el video.")
    if not 0 < a.duracion <= 10 or min(a.inicios) < 0:
        sys.exit("La duración debe ser de hasta 10 segundos y los inicios no pueden ser negativos.")
    a.salida.mkdir(parents=True, exist_ok=True)
    hechos = sum(crear(a.video, t, a.duracion, a.salida / f"sticker_{i:02}.webp")
                 for i, t in enumerate(a.inicios, 1))
    print(f"{hechos} de {len(a.inicios)} stickers creados.")
    if hechos < 3:
        print("Aviso: un pack necesita al menos 3 stickers.")


if __name__ == "__main__":
    main()
