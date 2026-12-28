"""Uji layar sebelum rilis: kebutuhan PRD v1.1 yang hanya terlihat di layar, dicoba lewat browser sungguhan.

    python tools/uji_layar.py bahasa lebar tinggi [python-untuk-divo]        misalnya: id 1366 768

Butuh Playwright dan Edge. Setiap baris menyebut kode kebutuhannya; kode keluar 1 bila ada yang gagal.
"""
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

from uji_acak import ROOT, START

API = """async ([n, a]) => { const r = await fetch('/api/' + n, {method: 'POST', body: JSON.stringify(a), headers: {'X-Divo': document.body.dataset.kunci, 'Content-Type': 'application/json'}}); return await r.json() }"""
CENTER = "e => { const r = e.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2] }"


def main(lang, width, height, python=sys.executable):
    en, port, data, bad, errs = lang == "en", 9900 + width % 50 + (lang == "en") * 50, Path(tempfile.mkdtemp(prefix="divo-layar-")), [], []
    (data / "pengaturan.json").write_text(json.dumps(dict(bahasa=lang)), "utf-8")
    env = os.environ | dict(DIVO_DATA=str(data), DIVO_PROYEK=str(data / "proyek"), DIVO_TANPA_DIALOG="1")
    p = subprocess.Popen([python, "-X", "utf8", "-c", START, str(port), str(ROOT / "src")], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url, say = f"http://localhost:{port}/?k=uji", lambda i, e: e if en else i

    def ok(code, name, good, more=""):
        print(f"{'lolos' if good else 'GAGAL'}  {code:6} {name}{'' if good else f': {more}'}", flush=True)
        good or bad.append(f"{code} {name}")

    try:
        for _ in range(100):
            try:
                urllib.request.urlopen(url, timeout=1).read()
                break
            except OSError:
                time.sleep(.1)
        with sync_playwright() as pw:
            g = pw.chromium.launch(channel="msedge").new_page(viewport=dict(width=width, height=height))
            g.set_default_timeout(8000)
            g.on("pageerror", lambda e: errs.append(str(e)))
            g.on("console", lambda m: m.type == "error" and errs.append(m.text))
            js, wait, api = g.evaluate, g.wait_for_timeout, lambda n, **a: g.evaluate(API, [n, a])
            text = lambda sel: js("s => document.querySelector(s)?.innerText || ''", sel)

            def drag(sel, dx, dy, frm=(None, None)):
                x, y = g.eval_on_selector(sel, CENTER) if frm[0] is None else frm
                g.mouse.move(x, y)
                g.mouse.down()
                g.mouse.move(x + dx, y + dy, steps=5)
                g.mouse.up()
                wait(700)

            g.goto(url)
            g.wait_for_selector("[data-ex]")
            slogan = "Industrial Decarbonization Modeling Platform"
            ok("T1-3", "tagline di halaman awal", slogan in text("#beranda"))
            ok("T1-1", "logo SVG terpasang", js("() => !!document.querySelector('#beranda svg, #beranda img[src$=\".svg\"], .merek img[src$=\".svg\"]')"))
            g.click("[data-ex]")
            g.wait_for_selector("#nodes .nd")
            wait(500)

            # Navigasi: sepuluh cabang, tiga gaya bilah
            nav = lambda: js("() => { const r = document.querySelector('#nav').getBoundingClientRect(); return [r.x, r.y, r.width, r.height, document.querySelector('#nav').innerText].join('|') }")
            ok("T4-1", "setiap tab utama punya ikon dan teks", js("() => [...document.querySelectorAll('#nav button')].every(b => b.querySelector('svg') && b.innerText.trim())"))
            for bar in ("samping", "klasik", "pita"):
                api("settings", bilah=bar)
                g.reload()
                g.wait_for_selector("#nodes .nd")
                wait(400)
                was, n = nav(), g.locator("#nodes .nd").count()
                for i in range(0, n, max(1, n // 10)):
                    g.locator("#nodes .nd").nth(i).click()
                    wait(60)
                ok("T4-3", f"bilah {bar} tidak berubah saat cabang diganti", nav() == was, f"{was} menjadi {nav()}")
                ok("T4-2", f"tab cabang berada di dalam layar kerja ({bar})", js("() => { const t = document.querySelector('#view .tabs.sub'); return !t || document.querySelector('#work').contains(t) }"))

            # Parameter: jumlah yang terjangkau harus sama dengan jumlah yang ada, di setiap cabang dan ketiga susunan
            api("settings", lanjutan=True, variabel={})
            for how in ("tumpuk", "baris", "daftar"):
                api("settings", susunan=how)
                g.reload()
                g.wait_for_selector("#nodes .nd")
                wait(300)
                lost, seen = [], 0
                for i in range(g.locator("#nodes .nd").count()):
                    g.locator("#nodes .nd").nth(i).click()
                    wait(70)
                    r = js("""() => { const t = document.querySelector('#view .tabs.sub'); if (!t || t.hidden) return null; const w = t.getBoundingClientRect(), B = [...t.querySelectorAll('[data-tab]')];
                        const seen = B.filter(b => !b.hidden && b.getBoundingClientRect().right <= w.right + 1 && b.getBoundingClientRect().left >= w.left - 1).length, more = t.querySelector('[data-lain]');
                        return [B.length, seen, more && !more.hidden && more.getBoundingClientRect().right <= w.right + 1 ? +(/\\d+/.exec(more.innerText) || [0])[0] : 0] }""")
                    if how == "daftar":                          # semua variabel dalam satu halaman: setiap kelompok punya judul dan bisa dilipat
                        r = js("() => { const t = document.querySelector('#view #cari-var'); return t && !t.hidden ? [document.querySelectorAll('#grid [data-g]').length ? 1 : 0, 1, 0] : null }")
                    if r:
                        seen += 1
                        if r[0] != r[1] + r[2]:
                            lost.append((i, r))
                ok("T5-1", f"susunan {how}: tidak ada parameter tersembunyi tanpa petunjuk ({seen} cabang)", not lost and seen > 5, lost[:4])
            api("settings", susunan="tumpuk", lanjutan=False)
            g.reload()
            g.wait_for_selector("#nodes .nd")
            wait(300)
            kiln = g.locator("#nodes .nd", has_text=say("Kiln lama", "Old kiln")).first
            kiln.click()
            wait(300)
            ok("T5-2", "tab yang sudah diisi diberi tanda", js("() => { const B = [...document.querySelectorAll('#view [data-tab]')], a = B.find(b => b.classList.contains('isi')), k = B.find(b => !b.classList.contains('isi')), s = e => { const c = getComputedStyle(e), d = getComputedStyle(e, '::before'), f = getComputedStyle(e, '::after'); return [c.fontWeight, c.color, d.content, d.backgroundColor, f.content, f.backgroundColor].join() }; return !!a && !!k && s(a) !== s(k) }"))
            n = g.locator("#view [data-tab]").count()
            g.click("[data-var]")
            ok("T5-3", "menu variabel menyebut yang disembunyikan", any(c.isdigit() for c in text("[data-var]")))
            g.locator("#pop button").nth(0).click()
            wait(400)
            g.keyboard.press("Escape")
            ok("T5-3", "variabel bisa ditampilkan lagi", g.locator("#view [data-tab]").count() > n)
            ok("T7-7", "cara pergantian bisa dipilih", say("Cara pergantian", "Replacement") in text("#view .tabs.sub") or "ergantian" in text("#view") or "eplacement" in text("#view"))

            # Rumus: saran, pemilih fungsi, F1, dan kotak latihan
            node = say("Semen", "Cement")
            js("n => [...document.querySelectorAll('#nodes .nd')].find(e => e.innerText.trim() === n).click()", node)
            wait(400)
            g.select_option("#sc", index=1)
            wait(400)
            cell = g.locator('#grid td.c[data-r="0"]').nth(1)
            cell.click()
            g.keyboard.type("=Gr")
            wait(400)
            ok("T6-3", "saran fungsi muncul saat mengetik", "Growth" in text(".saran"))
            g.keyboard.press("Escape")
            g.keyboard.press("Escape")
            cell.click()
            g.keyboard.type("=Growth(3%)")
            g.keyboard.press("Enter")
            wait(500)
            cell.click()
            g.keyboard.press("F1")
            wait(700)
            ok("T6-9", "F1 membuka halaman fungsi", "Growth" in text(".bantuan h2"), text(".bantuan h2"))
            state, shot = lambda: api("state")["state"], g.locator(".bantuan .coba").first
            before = json.dumps(state().get("undo") or state().get("urung") or text("#foot"))
            shot.locator("button").first.click()
            wait(700)
            box = shot.locator("input").first
            if box.count():
                box.fill("Growth(5%)")
                box.press("Enter")
                wait(500)
            ok("T6-8", "kotak latihan menggambar grafik dan proyek tidak berubah", shot.locator("svg").count() > 0 and json.dumps(state().get("undo") or state().get("urung") or text("#foot")) == before)
            cell.click()
            g.keyboard.press("Shift+F3")
            wait(500)
            g.click("[data-f=Interp]")
            wait(700)
            ok("T6-2", "pemilih fungsi menampilkan grafik sebelum disimpan", g.locator(".fx svg").count() > 0)
            g.keyboard.press("Escape")
            g.keyboard.press("Control+z")
            wait(400)

            # Diagram
            g.select_option("#sc", index=1)
            g.keyboard.press("F9")
            for _ in range(150):
                wait(200)
                if not (state().get("job") or {}).get("aktif") and _ > 3:
                    break
            g.keyboard.press("Control+2")
            wait(400)
            for v in ("proses", "res", "pfd"):
                g.click(f"[data-dv={v}]")
                wait(800)
                at = lambda: js("() => Object.fromEntries([...document.querySelectorAll('.dg [data-id]')].map(e => [e.dataset.id, e.style.left + ',' + e.style.top]))")
                was, sel = at(), ".mesin[data-id=kiln] .ia" if v == "pfd" else ".dg [data-id]"
                g.eval_on_selector(sel, "e => e.scrollIntoView({block: 'center', inline: 'center'})")
                wait(200)
                line = js("() => [...document.querySelectorAll('.dg path')].map(e => e.getAttribute('d')).join()")
                drag(sel, 46, 62)
                now = at()
                ok("T8-1", f"{v}: kotak bisa digeser dan garisnya ikut", sum(was[k] != now[k] for k in was) == 1 and js("() => [...document.querySelectorAll('.dg path')].map(e => e.getAttribute('d')).join()") != line)
                g.click("[data-rapi]")
                wait(700)
                neat = at()
                g.keyboard.press("Control+z")
                wait(600)
                ok("T8-2", f"{v}: rapikan otomatis bisa diurungkan", neat != now and at() == now)
                for i, kind in enumerate(("png", "svg")):
                    g.click("[data-foto]")
                    wait(200)
                    g.locator("#pop button").nth(i).click()
                    wait(1200)
                    if g.locator("#dlg[open]").count():
                        g.locator("#dlg .ok").click()
                        wait(1200)
                got = {f.suffix for f in (data / "proyek").rglob("*") if f.stat().st_size > 1500}
                ok("T8-4", f"{v}: gambar tersimpan sebagai PNG dan SVG", {".png", ".svg"} <= got, got)
                for f in (data / "proyek").rglob("*.*"):
                    f.unlink()
            if g.locator("[data-bt=layar]").count():
                g.click("[data-bt=layar]")
                wait(400)
            ok("panduan", "bantuan mengikuti tampilan PFD", say("Gambar pabrik", "Plant drawings") in text(".bantuan h2"), text(".bantuan h2"))
            groups = text(".pal select")
            ok("T2-2", "daftar alat memuat semen, baja, dan utilitas umum", all(w in groups for w in (say("Semen", "Cement"), say("Baja", "Steel"))) and say("umum", "ommon") in groups, groups)
            g.click("[data-dv=res]")
            wait(700)
            thick = js("() => new Set([...document.querySelectorAll('.dg path')].map(e => getComputedStyle(e).strokeWidth)).size")
            ok("T10-5", "tebal garis RES mengikuti aliran", thick > 2, thick)
            js("() => document.querySelector('.dg [data-id]').click()")
            wait(400)

            # Sankey
            g.keyboard.press("Control+6")
            wait(500)
            g.click("[data-w=sankey]")
            wait(700)
            wide = lambda: js("() => [...document.querySelectorAll('.sk [data-l]')].map(e => (+e.getAttribute('stroke-width')).toFixed(3)).join()")
            was = wide()
            drag('.sk [data-n^="proses:"] rect', 80, 40)
            ok("T8-3", "simpul Sankey bisa digeser dan tebalnya tetap", wide() == was and g.locator("[data-rapi]").count() == 1)
            g.eval_on_selector('.sk [data-n^="proses:"] rect', "e => e.scrollIntoView({block: 'center'})")
            g.mouse.click(*g.eval_on_selector('.sk [data-n^="proses:"] rect', CENTER))
            wait(400)
            ok("T8-3", "klik simpul membuka rinciannya", g.locator("#dlg[open]").count() == 1)
            g.keyboard.press("Escape")

            # Klik pada isi layar sebelumnya selagi data Stok masih dimuat (ditahan supaya pasti terjadi)
            g.reload()
            g.wait_for_selector("#nodes .nd")
            g.keyboard.press("Control+2")
            g.wait_for_selector("#view [data-go]")
            held, seen = [], len(errs)
            g.route("**/api/stock", held.append)
            g.keyboard.press("Control+4")
            wait(300)
            g.locator("#view [data-go]").first.dispatch_event("click")
            wait(300)
            for r in held:
                r.continue_()
            g.unroute("**/api/stock")
            wait(700)
            ok("layar", "klik selagi Stok dimuat tidak galat", held and not errs[seen:], errs[seen:seen + 2] or "permintaan stok tidak tertahan")

            g.locator("#stk [data-go]").first.click()
            wait(600)
            ok("layar", "tombol di layar Stok membuka isiannya", not g.locator("#stk").count() and g.locator("#view").inner_text().strip())

            # Semua layar: tidak meluber, tidak ada galat
            for i in range(1, 10):
                g.keyboard.press(f"Control+{i}")
                wait(500)
                over = js("() => [document.documentElement, document.querySelector('#work'), ...document.querySelectorAll('#tool, #nav, #view .ctl')].filter(e => e && e.scrollWidth > e.clientWidth + 2).map(e => e.id || e.className || e.tagName)")
                ok("layar", f"tab utama {i} tidak meluber ke samping", not over, over)
            orange = js("() => [...document.querySelectorAll('header *, #tool *, #nav *, button')].filter(e => ['color', 'backgroundColor', 'borderTopColor'].some(k => { const m = /rgb\\((\\d+), (\\d+), (\\d+)\\)/.exec(getComputedStyle(e)[k]); return m && +m[1] === 245 && +m[2] === 124 && +m[3] === 0 })).length")
            ok("T1-5", "aksen oranye v1.0 tidak dipakai", not orange, orange)
            g.locator("#menu button").last.click()
            wait(150)
            g.locator("#pop button", has_text=say("Tentang", "About")).last.click()
            wait(300)
            ok("T1-4", "jendela Tentang memuat tagline dan versi", slogan in text("#dlg") and js("() => document.body.dataset.versi") in text("#dlg"))
            g.keyboard.press("Escape")
            ok("layar", "tidak ada galat JavaScript", not errs, errs[:3])
            if bad:
                g.screenshot(path=str(Path(tempfile.gettempdir()) / f"divo-layar-{lang}-{width}.png"))
    finally:
        p.kill()
    if (data / "kesalahan.txt").exists():
        ok("server", "tidak ada galat server", False, (data / "kesalahan.txt").read_text("utf-8")[-800:])
    print(f"{lang} {width}: {'GAGAL ' + str(len(bad)) if bad else 'semua lolos'}")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4] if len(sys.argv) > 4 else sys.executable))
