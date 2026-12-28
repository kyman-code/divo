"""Uji acak lewat layar: menekan tombol, menu, isian, dan pintasan secara acak, dengan susunan panel yang acak pula.

    python tools/uji_acak.py benih [detik] [python-untuk-divo] [proyek.divo]

Butuh Playwright dan Edge. Gagal bila ada galat di layar, galat di server, layar yang kosong, atau tombol yang tidak lagi menjawab.
"""
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import Error, sync_playwright

ROOT = Path(__file__).resolve().parent.parent
START = """
import sys; sys.dont_write_bytecode = True; sys.path.insert(0, sys.argv[2])
from divo.app import server
class T(server.App):
    def __init__(self, port=0, token=None): super().__init__(port, "uji")
server.App = T; server.QUIET = server.GRACE = 10**9; server.launch(None, False, int(sys.argv[1]))
"""
SKIP = ("Laporan", "Report", "PDF", "Word", "folder", "Terminal", "Putar", "Play")      # membuka program lain atau lama
KEYS = ["Escape", "Enter", "Tab", "ArrowDown", "ArrowUp", "ArrowRight", "ArrowLeft", "Delete", "F2", "F9", "F1", "Control+z", "Control+y", "Control+f", "Control+d", "Control+h", *(f"Control+{i}" for i in range(1, 10))]
VALUES = ["0", "12", "-3", "150", "tumbuh 2%", "=[Harga karbon Indonesia] * 2", "abc", "", "1e9", "=1/0", "Nama yang sangat panjang sekali supaya kolomnya penuh"]
BUTTONS = """() => { const top = document.querySelector('#dlg[open]') || (document.querySelector('#pop:not([hidden])')) || document;
  return [...top.querySelectorAll('button,[role=menuitem],[data-n],select,td,input,textarea,#menu>*')].filter(e => !e.disabled && e.offsetParent && e.getBoundingClientRect().width).length }"""
PICK = """i => { const top = document.querySelector('#dlg[open]') || (document.querySelector('#pop:not([hidden])')) || document;
  const e = [...top.querySelectorAll('button,[role=menuitem],[data-n],select,td,input,textarea,#menu>*')].filter(e => !e.disabled && e.offsetParent && e.getBoundingClientRect().width)[i];
  if (!e) return null; e.scrollIntoView({block: 'nearest'}); const r = e.getBoundingClientRect();
  return {tag: e.tagName, text: (e.innerText || e.title || e.getAttribute('aria-label') || e.id || '').slice(0, 60), x: r.x + r.width / 2, y: r.y + r.height / 2, n: e.options?.length || 0} }"""
SOUND = """() => { const open = !document.querySelector('#beranda') || document.querySelector('#beranda').hidden, v = document.querySelector('#view');
  if (!document.querySelector('#putus').hidden) return 'pita "Divo sudah tertutup" muncul';
  if (!document.querySelector('#menu').children.length) return 'menu kosong';
  if (open && !v.innerText.trim() && !v.querySelector('svg')) return 'layar utama kosong';
  if (open && !document.querySelector('#nav').children.length) return 'tab layar hilang';
  if (open && document.querySelector('#nodes') && !document.querySelector('#nodes .nd') && !document.querySelector('#q').value) return 'pohon Model kosong';
  if (open && !document.querySelector('#nodes') && document.querySelector('#pohon').hidden) return 'pohon Model tidak bisa dibuka lagi';
  return '' }"""


def main(seed, seconds=45, python=sys.executable, project=""):
    rnd, port, data = random.Random(seed), 9300 + seed % 500, Path(tempfile.mkdtemp(prefix="divo-acak-"))
    names = ["model", "properti", "grafik", "pesan", "bantuan"]
    zones = {z: [] for z in ("kiri", "kanan", "bawah")}
    for n in rnd.sample(names, 5):
        zones[rnd.choice(list(zones))].append(n)
    shut = [n for n in names if rnd.random() < .4]
    (data / "pengaturan.json").write_text(json.dumps(dict(bahasa=rnd.choice(["id", "en"]), bilah=rnd.choice(["pita", "samping", "klasik"]), susunan=rnd.choice(["tumpuk", "baris", "daftar"]),
                                                          tema=rnd.choice(["terang", "gelap"]), panel=zones | dict(tutup=shut))), "utf-8")
    env = os.environ | dict(DIVO_DATA=str(data), DIVO_PROYEK=str(data / "proyek"), DIVO_TANPA_DIALOG="1")
    p = subprocess.Popen([python, "-X", "utf8", "-c", START, str(port), str(ROOT / "src")], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url, log, bad, steps = f"http://localhost:{port}/?k=uji", [], [], 0
    try:
        for _ in range(100):
            try:
                urllib.request.urlopen(url, timeout=1).read()
                break
            except OSError:
                time.sleep(.1)
        with sync_playwright() as pw:
            g = pw.chromium.launch(channel="msedge").new_page(viewport=rnd.choice([dict(width=1366, height=768), dict(width=1920, height=1080), dict(width=1000, height=640)]))
            g.set_default_timeout(8000)
            g.on("pageerror", lambda e: bad.append(f"layar: {e}"))
            g.on("console", lambda m: m.type == "error" and "400" not in m.text and "409" not in m.text and bad.append(f"konsol: {m.text[:900]}"))
            g.on("dialog", lambda d: d.accept())
            g.on("response", lambda r: r.status >= 500 and bad.insert(0, f"{r.status} {r.url.rsplit('/', 1)[-1]} {r.request.post_data} sesudah: {' > '.join(log[-12:])}"))
            g.goto(url)
            g.wait_for_selector("[data-ex]")
            if project:                                  # salinannya, supaya berkas aslinya tidak ikut berubah
                own = shutil.copy(project, data)
                g.evaluate("""p => fetch('/api/open', {method: 'POST', headers: {'X-Divo': document.body.dataset.kunci, 'Content-Type': 'application/json'}, body: JSON.stringify({path: p})}).then(r => r.json())""", str(own))
                g.reload()
            else:
                g.click(f"[data-he={rnd.choice(['semen', 'baja', 'pasokan'])}]")
                g.click("[data-ex]")
            g.wait_for_selector("#view > *", state="attached")
            g.wait_for_timeout(500)
            end = time.time() + seconds
            while time.time() < end and not bad:
                steps += 1
                r = rnd.random()
                if r < .2:
                    k = rnd.choice(KEYS)
                    log.append(k)
                    g.keyboard.press(k)
                elif r < .27:
                    v = rnd.choice(VALUES)
                    log.append(f"ketik {v}")
                    g.keyboard.type(v)
                    g.keyboard.press(rnd.choice(["Enter", "Escape", "Tab"]))
                else:
                    n = g.evaluate(BUTTONS)
                    e = n and g.evaluate(PICK, rnd.randrange(n))
                    if not e or any(s in e["text"] for s in SKIP):
                        continue
                    log.append(f"{e['tag']} {e['text']!r}")
                    if e["tag"] == "SELECT" and e["n"]:
                        g.mouse.click(e["x"], e["y"])
                        g.keyboard.press(rnd.choice(["ArrowDown", "ArrowUp", "End", "Home"]))
                        g.keyboard.press("Enter")
                    else:
                        g.mouse.click(e["x"], e["y"], button="right" if rnd.random() < .06 else "left", click_count=2 if rnd.random() < .08 else 1)
                g.wait_for_timeout(rnd.choice([0, 20, 60, 200]))
                if steps % 5 == 0:
                    for wait in (150, 400, 1500, 4000, 0):                       # sebentar kosong saat memuat itu wajar, menetap tidak
                        g.wait_for_timeout(wait)
                        said = g.evaluate(SOUND)
                        if not said:
                            break
                    else:
                        bad.append(said)
            if bad:
                g.screenshot(path=str(Path(tempfile.gettempdir()) / f"divo-acak-{seed}.png"))
    except Error as e:
        bad.append(f"browser: {str(e)[:600]}")
    finally:
        p.kill()
    if (data / "kesalahan.txt").exists():
        bad.append("server: " + (data / "kesalahan.txt").read_text("utf-8")[-1500:])
    print(f"benih {seed}: {steps} langkah, {'GAGAL' if bad else 'lolos'}; tutup {shut}")
    if bad:
        print("  " + "\n  ".join(bad[:4]), "\n  langkah terakhir:", " > ".join(log[-10:]))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(int(sys.argv[1]), float(sys.argv[2]) if len(sys.argv) > 2 else 45, sys.argv[3] if len(sys.argv) > 3 else sys.executable, sys.argv[4] if len(sys.argv) > 4 else ""))
