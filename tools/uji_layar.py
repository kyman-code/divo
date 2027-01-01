"""Uji layar sebelum rilis: kebutuhan PRD v1.1 yang hanya terlihat di layar, dicoba lewat browser sungguhan.

    python tools/uji_layar.py bahasa lebar tinggi [python-untuk-divo]        misalnya: id 1366 768

Butuh Playwright dan Edge. Setiap baris menyebut kode kebutuhannya; kode keluar 1 bila ada yang gagal.
"""
import json
import os
import subprocess
import sys
import tempfile
import zipfile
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

            def until(cond, ms=15000):
                """Menunggu sampai `cond` benar; komputer yang sedang sibuk tidak membuat uji gagal. Mengembalikan hasil terakhirnya."""
                end = time.monotonic() + ms / 1000
                while not cond() and time.monotonic() < end:
                    wait(150)
                return cond()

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
            g.wait_for_function("""() => [...document.querySelectorAll('#grid td.c[data-r="0"]')][1]?.innerText.includes('Growth')""", timeout=20000)      # menunggu tersimpan, bukan menebak lamanya
            wait(300)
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
                until(lambda: at() != now)
                wait(300)
                neat = at()
                g.keyboard.press("Control+z")
                ok("T8-2", f"{v}: rapikan otomatis bisa diurungkan", until(lambda: at() == now) and neat != now)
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

            # Penyebab emisi: antar tahun, lalu wedge terhadap skenario lain
            g.click("[data-w=penyebab]")
            wait(700)
            g.select_option("#r-vs", "")
            wait(700)
            ok("D2-1", "penyebab antar tahun: enam penyebab di antara dua batang jumlah", g.locator("#rp g[data-i]").count() == 8 and g.locator("#r-first").count() == 1, g.locator("#rp g[data-i]").count())
            others = [v for v in g.eval_on_selector("#r-vs", "e => [...e.options].map(o => o.value)") if v]
            if others:
                g.select_option("#r-vs", others[0])
                wait(700)
                g.select_option("#r-chart", "wedge")
                wait(700)
                box = g.locator("#rp svg").bounding_box()
                g.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
                wait(200)
                ok("D2-3", "grafik wedge tergambar dan keterangannya muncul", g.locator("#rp svg path").count() > 3 and g.locator("#rp .tip").is_visible() and g.locator("#rb table.tb").count() == 3)

            # Kurva abatement berurutan (D3-1, D3-2) dan penggeser (D3-3, D3-4)
            g.click("[data-w=abatement]")
            g.wait_for_selector("#r-cara")
            wait(700)
            seq = g.locator("#rb h3, #rb > b").first.text_content()
            steps = g.locator("#rp g[data-i]").count()
            g.select_option("#r-cara", "sendiri")
            wait(700)
            one = g.locator("#rb h3, #rb > b").first.text_content()
            ok("D3-1", "kurva berurutan bawaan, kurva satu per satu tetap bisa dipilih", seq != one and steps <= g.locator("#rp g[data-i]").count(), (seq, one, steps))
            g.select_option("#r-cara", "urut")
            g.click("[data-w=sensitivitas]")
            g.wait_for_selector("#u-c-mode")
            g.select_option("#u-c-mode", "geser")
            g.wait_for_selector("#g-emisi svg", timeout=30000)
            sliders = g.locator("input[data-g]").count()
            ok("D3-3", "paling banyak enam penggeser, grafik emisi tergambar", 1 <= sliders <= 6 and g.locator("#g-simpan").is_disabled(), sliders)
            before = g.locator(".angka-baris").text_content()
            history = g.evaluate("() => document.querySelector('#view') && true")
            g.locator("input[data-g^='produksi:']").first.evaluate("(e) => { e.value = 40; e.dispatchEvent(new Event('input', {bubbles: true})); e.dispatchEvent(new Event('change', {bubbles: true})); }")
            g.wait_for_function("t => document.querySelector('.angka-baris')?.textContent !== t", arg=before, timeout=30000)
            wait(300)
            ok("D3-3", "menggeser produksi mengubah angka dan grafik", g.locator("#g-emisi svg path").count() > 1 and g.locator("#g-simpan").is_enabled() and history)
            g.click("#g-simpan")
            g.wait_for_selector("#toast button", timeout=30000)
            g.wait_for_function("() => document.querySelector('#g-simpan')?.disabled && !document.querySelector('.geser-kanan.sibuk')", timeout=30000)
            ok("D3-4", "menyimpan ke skenario mengembalikan penggeser ke nol", all(v == "0" for v in g.eval_on_selector_all("input[data-g]", "e => e.map(x => x.value)")))
            g.keyboard.press("Control+z")
            wait(1200)

            # Monte Carlo (D4-1 sampai D4-4)
            g.click("[data-w=sensitivitas]")
            g.wait_for_selector("#u-c-mode")
            g.select_option("#u-c-mode", "mc")
            g.wait_for_selector("#u-runs")
            ok("D4-2", "bawaan 500 hitungan", g.input_value("#u-runs") == "500" and g.input_value("#u-seed") == "1")
            g.fill("#u-runs", "40")
            g.locator("#u-runs").press("Tab")
            g.click("#u-run")
            g.wait_for_selector("#u-band svg", timeout=90000)
            wait(500)
            ok("D4-3", "sebaran, P10 P50 P90, dan pita emisi per tahun tampil", g.locator("#u-plot svg rect").count() > 1 and g.locator("#u-angka .angka").count() == 4 and g.locator("#u-band svg path").count() > 3)
            ok("D4-4", "seberapa sering teknologi dipasang tampil di skenario optimasi", g.locator("#u-teknologi tbody tr").count() > 0)
            first = g.locator("#u-angka").text_content()
            g.click("#u-run")
            wait(800)
            g.wait_for_selector("#u-band svg", timeout=90000)
            wait(500)
            ok("D4-2", "benih yang sama mengulang angka yang sama", g.locator("#u-angka").text_content() == first, first)

            # Catatan tahun (D5-2) dan PowerPoint (D5-1)
            g.click("[data-w=grafik]")
            g.wait_for_selector("#rp svg")
            g.click("[data-notes]")
            g.fill("#f-notes", "tanpa tahun")
            g.click("#dlg .ok")
            wait(200)
            ok("D5-2", "baris tanpa tahun ditolak dengan contoh", "2030" in text("#dlg .er"), text("#dlg .er"))
            g.fill("#f-notes", "2030 " + say("Harga karbon mulai", "Carbon price starts"))
            g.click("#dlg .ok")
            g.wait_for_selector("#rp svg g.yn", timeout=15000)
            ok("D5-2", "catatan tahun tampil di grafik", "2030" in g.locator("#rp svg g.yn text").first.text_content())
            out = Path(tempfile.mkdtemp(prefix="divo-ppt-"))
            def slides(path):
                with zipfile.ZipFile(path) as z:
                    return [n for n in z.namelist() if n.startswith("ppt/slides/slide")], [n for n in z.namelist() if n.startswith("ppt/charts/chart")]
            for name, open_ in (("satu.pptx", lambda: (g.click("#rc [data-out]"), g.locator("#pop button", has_text="PowerPoint").click())),
                                ("semua.pptx", lambda: (g.locator('#tool [data-t="report"]').click(), g.wait_for_selector("#dlg [data-b]"), g.click("#dlg [data-b='0']")))):
                open_()
                g.wait_for_selector("#f-path")
                g.fill("#f-path", str(out / name))
                g.click("#dlg .ok")
                g.wait_for_selector("#toast button", timeout=60000)
                wait(500)
                got = slides(out / name)
                ok("D5-1", f"{name} ditulis dengan grafik asli", got[0] and got[1], got)
                js("() => document.querySelector('#toast').hidden = true")
            g.keyboard.press("Control+z")
            ok("D5-2", "catatan tahun bisa diurungkan", until(lambda: not g.locator("#rp svg g.yn").count()),
               js("() => [document.activeElement?.tagName, document.querySelector('#toast')?.innerText, document.querySelector('#dlg').open, !!document.querySelector('#rp')]"))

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

            # Dua galat yang ditemukan klik acak: panel dan menu yang masih menunjuk layar sebelumnya
            g.keyboard.press("Control+1")
            wait(600)
            for i in range(g.locator("#nodes .nd").count()):
                g.locator("#nodes .nd").nth(i).click()
                wait(150)
                if g.locator("[data-pmany] input").count():
                    break
            limit, boxes = i, lambda: g.eval_on_selector_all("[data-pmany] input", "e => e.map(x => x.checked)")
            was, held, seen = boxes(), [], len(errs)
            g.route("**/api/table", held.append)
            g.locator("#nodes .nd").nth(1).click()                 # pindah cabang, tetapi layarnya belum datang
            wait(300)
            g.locator("[data-pmany] input").nth(was.index(False) if False in was else 0).click()
            wait(600)
            for r in held:
                r.continue_()
            g.unroute("**/api/table")
            wait(900)
            g.locator("#nodes .nd").nth(limit).click()
            wait(700)
            ok("layar", "isian Sifat yang belum digambar ulang mengubah cabangnya sendiri", not errs[seen:] and boxes() != was, errs[seen:seen + 2] or (was, boxes()))
            g.keyboard.press("Control+z")
            wait(900)

            seen = len(errs)
            node = lambda n: js("n => [...document.querySelectorAll('#nodes .nd')].find(e => e.innerText.trim() === n).click()", n)     # tanpa menutup daftar yang terbuka
            node(say("Kiln lama", "Old kiln"))
            wait(600)
            rows = g.locator('#grid td.c[data-c="0"]').count()
            for r in range(rows - 1, 15, -1):                       # baris jauh di bawah, yang tidak dimiliki cabang berikutnya
                cell = g.locator(f'#grid td.c[data-r="{r}"][data-c="0"]')
                if cell.count():
                    cell.dblclick()
                    wait(100)
                    if g.locator("#pop").is_visible():
                        break
                    g.keyboard.press("Escape")
            node(say("Semen", "Cement"))
            wait(900)
            if g.locator("#pop button").first.is_visible():
                g.locator("#pop button").nth(2).click()
                wait(600)
            ok("layar", "daftar pilihan sel yang tertinggal sesudah pindah cabang tidak galat", not errs[seen:], errs[seen:seen + 2])
            g.keyboard.press("Control+1")
            wait(500)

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

            # Banyak pabrik (v2.0)
            shot = lambda n: os.environ.get("DIVO_FOTO") and g.screenshot(path=str(Path(os.environ["DIVO_FOTO"]) / f"{lang}-{width}-{n}.png"))
            count = lambda sel: g.locator(sel).count()
            api("example", name="semen")
            g.reload()
            g.wait_for_selector("#nodes .nd")
            wait(600)
            g.locator("#menu button", has_text="Model").first.click()
            g.locator("#pop button", has_text=say("Tambah pabrik…", "Add factory…")).click()
            g.fill("#dlg [name=first]", "Gresik")
            g.fill("#dlg [name=name]", "Tuban")
            shot("tambah-pabrik")
            g.click("#dlg button.ok")
            ok("D6-1", "pilihan pabrik muncul di bilah atas", until(lambda: count("#pabrik") == 1))
            g.select_option("#pabrik", "Tuban")
            wait(700)
            node = lambda n: js("n => [...document.querySelectorAll('#nodes .nd')].find(e => e.innerText.trim() === n).click()", n)
            node(say("Semen", "Cement"))
            wait(900)
            column = js("() => [...document.querySelectorAll('#grid thead th[data-c]')].find(t => t.innerText.trim() === '2030')?.dataset.c")
            g.locator(f'#grid td.c[data-r="0"][data-c="{column}"]').dblclick()
            g.keyboard.type("999")
            g.keyboard.press("Enter")
            own, differs = "#grid td.n .tanda-pabrik:not(.lain)", "#grid td.n .tanda-pabrik.lain"
            ok("D6-1", "baris yang diubah di pabrik lain bertanda khusus", until(lambda: count(own) == 1), count(own))
            shot("isian-tuban")
            g.select_option("#pabrik", "")
            ok("D6-1", "di pilihan Semua baris itu bertanda beda", until(lambda: count(differs) == 1 and not count(own)), (count(own), count(differs)))
            shot("isian-semua")
            g.select_option("#pabrik", "Tuban")
            until(lambda: count(own) == 1)
            g.locator("#grid td.n").first.click(button="right")
            g.locator("#pop button", has_text=say("Ikuti pabrik pertama", "Follow the first factory")).click()
            ok("D6-1", "ikuti pabrik pertama menghapus isian khususnya", until(lambda: not count(own)))
            g.keyboard.press("Control+z")
            ok("D6-1", "dan bisa diurungkan", until(lambda: count(own) == 1))
            g.select_option("#pabrik", "")
            wait(700)
            g.keyboard.press("F9")
            wait(1500)
            until(lambda: not count("[data-t=cancel]"), 90000)
            g.locator('#nav [data-v="hasil"]').click()
            wait(900)
            g.locator('#view [data-w="grafik"]').click()
            wait(900)
            g.locator("#rc select:has(option[value=pabrik])").select_option("pabrik")
            wait(900)
            ok("D6-2", "grafik bisa dikelompokkan per pabrik", "Tuban" in text("#rb") and "Gresik" in text("#rb"))
            shot("hasil-per-pabrik")
            g.locator('#view [data-w="abatement"]').click()
            one = say("satu pabrik", "one factory")
            ok("D6-2", "kurva abatement meminta satu pabrik", until(lambda: one in text("#view")))
            shot("abatement-semua")
            g.select_option("#pabrik", "Tuban")
            ok("D6-2", "dan tergambar sesudah pabriknya dipilih", until(lambda: count("#rp svg") >= 1))
            shot("abatement-tuban")
            g.select_option("#pabrik", "")
            for bar in ("samping", "klasik", "pita"):
                api("settings", bilah=bar)
                g.reload()
                g.wait_for_selector("#pabrik")
                wait(600)
                over = js("() => [document.documentElement, ...document.querySelectorAll('#tool, #nav')].filter(e => e.scrollWidth > e.clientWidth + 2).map(e => e.id || e.tagName)")
                high = js("() => document.querySelector('#tool').getBoundingClientRect().height")
                ok("D6-1", f"bilah {bar} dengan pilihan pabrik tidak meluber", not over and high < 130, (over, high))
                shot(f"bilah-{bar}")
            g.locator("#menu button", has_text="Model").first.click()
            g.locator("#pop button", has_text=say("Pabrik…", "Factories…")).click()
            ok("D6-1", "daftar pabrik memuat keduanya", until(lambda: count("#dlg ul.daftar-pabrik li") == 2))
            shot("daftar-pabrik")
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
