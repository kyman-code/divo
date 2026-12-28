"""Merek Divo: warna dari tema.css, dan gambar SVG yang diubah menjadi PNG tanpa pustaka tambahan.

Berkas SVG di folder web adalah satu-satunya sumber logo, dan divo.png satu-satunya sumber ikon. Ikon Windows dan gambar di laporan Word dibuat dari situ.
"""
from __future__ import annotations

import re
import struct
import zlib
from pathlib import Path

import numpy as np

WEB = Path(__file__).parent / "web"


def colors() -> dict:
    """Warna merek dari berkas aturan tampilan, misalnya {'merek': '#374151'}."""
    first = (WEB / "tema.css").read_text("utf-8").split("}")[0]
    return {k: v.lower() for k, v in re.findall(r"--([\w-]+):\s*(#[0-9a-fA-F]{6})\b", first)}


def shapes(name) -> tuple:
    """(kotak gambar, [(warna, [poligon])]) dari berkas SVG buatan sendiri: hanya path dengan perintah M L H V C Z."""
    text = (WEB / name).read_text("utf-8")
    box = [float(x) for x in re.search(r'viewBox="([^"]+)"', text)[1].split()]
    return box, [(fill, _polygons(d)) for fill, d in re.findall(r'<path fill="(#[0-9A-Fa-f]{6})" d="([^"]+)"', text)]


def _polygons(d) -> list:
    out, now, at = [], [], (0.0, 0.0)
    for c, rest in re.findall(r"([MLHVCZ])([^MLHVCZ]*)", d):
        n = [float(x) for x in re.findall(r"-?[\d.]+", rest)]
        if c == "M":
            now, at = [(n[0], n[1])], (n[0], n[1])
            out.append(now)
        elif c == "L":
            now += [(n[i], n[i + 1]) for i in range(0, len(n), 2)]
        elif c == "H":
            now.append((n[0], at[1]))
        elif c == "V":
            now.append((at[0], n[0]))
        elif c == "C":
            for i in range(0, len(n), 6):
                a, b, e, f = now[-1], n[i:i + 2], n[i + 2:i + 4], n[i + 4:i + 6]
                for t in np.linspace(0, 1, 25)[1:]:
                    now.append(tuple((1 - t) ** 3 * a[k] + 3 * (1 - t) ** 2 * t * b[k] + 3 * (1 - t) * t * t * e[k] + t ** 3 * f[k] for k in (0, 1)))
        at = now[-1] if c != "Z" else now[0]
    return out


def raster(name, width: int, fine: int = 4) -> np.ndarray:
    """Gambar RGBA selebar `width` piksel, dengan tepi halus."""
    (x0, y0, w, h), parts = shapes(name)
    k = width / w
    height = round(h * k)
    W, H = width * fine, height * fine
    rgb, alpha = np.zeros((height, width, 3)), np.zeros((height, width))
    for fill, polygons in parts:
        flips = np.zeros((H, W + 1), int)
        for p in polygons:
            for (ax, ay), (bx, by) in zip(p, p[1:] + p[:1]):
                ax, ay, bx, by = (ax - x0) * k * fine, (ay - y0) * k * fine, (bx - x0) * k * fine, (by - y0) * k * fine
                if ay == by:
                    continue
                rows = np.arange(max(0, int(np.ceil(min(ay, by) - .5))), min(H, int(np.ceil(max(ay, by) - .5))))
                xs = np.clip(np.ceil(ax + (rows + .5 - ay) * (bx - ax) / (by - ay) - .5), 0, W).astype(int)
                flips[rows, xs] += 1
        cover = (np.cumsum(flips, 1)[:, :W] % 2).reshape(height, fine, width, fine).mean((1, 3))
        color = np.array([int(fill[i:i + 2], 16) for i in (1, 3, 5)], float)
        total = cover + alpha * (1 - cover)
        safe = np.where(total > 0, total, 1)[..., None]
        rgb = (color * cover[..., None] + rgb * (alpha * (1 - cover))[..., None]) / safe
        alpha = total
    return np.concatenate([rgb, alpha[..., None] * 255], 2).round().astype(np.uint8)


def read_png(data: bytes) -> np.ndarray:
    """Isi PNG yang ditulis `write_png`: RGBA 8 bit tanpa saringan baris."""
    w, h, *kind = struct.unpack(">IIBB", data[16:26])
    at, body = 8, b""
    while at < len(data):
        n = struct.unpack(">I", data[at:at + 4])[0]
        body += data[at + 8:at + 8 + n] if data[at + 4:at + 8] == b"IDAT" else b""
        at += 12 + n
    rows = np.frombuffer(zlib.decompress(body), np.uint8)
    if kind != [8, 6] or rows.size != h * (w * 4 + 1) or rows[::w * 4 + 1].any():
        raise ValueError("divo.png harus ditulis dengan merek.write_png")
    return rows.reshape(h, w * 4 + 1)[:, 1:].reshape(h, w, 4)


def shrink(a: np.ndarray, size: int) -> np.ndarray:
    """Gambar persegi RGBA diperkecil dengan rata-rata luas, sehingga tepinya tetap halus sampai ukuran ikon kecil."""
    n = a.shape[0]
    edge = np.arange(size + 1) * n / size
    part = np.clip(np.minimum(edge[1:, None], np.arange(1, n + 1)) - np.maximum(edge[:-1, None], np.arange(n)), 0, None) * size / n
    alpha = a[..., 3:].astype(float) / 255
    mix = np.einsum("yi,xj,ijk->yxk", part, part, np.concatenate([a[..., :3] * alpha, alpha], 2), optimize=True)
    solid = np.where(mix[..., 3:] > 0, mix[..., 3:], 1)
    return np.concatenate([mix[..., :3] / solid, mix[..., 3:] * 255], 2).round().clip(0, 255).astype(np.uint8)


def icon(size: int) -> bytes:
    """Ikon Divo dari web/divo.png, sebagai PNG."""
    return write_png(shrink(read_png((WEB / "divo.png").read_bytes()), size))


def png(name, width: int) -> bytes:
    return write_png(raster(name, width))


def write_png(a: np.ndarray) -> bytes:
    chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    raw = b"".join(b"\0" + row.tobytes() for row in a)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", a.shape[1], a.shape[0], 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
