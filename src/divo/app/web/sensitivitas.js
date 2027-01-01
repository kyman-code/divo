// Uji sensitivitas di layar Hasil: angka mana yang paling menentukan hasil (tornado), dan tabel dua arah.
// Susunan uji hanya diingat selama proyek terbuka; tidak ada yang masuk ke berkas proyek.
import {tr} from './bahasa.js';
import {$, esc, num, raw, locale} from './dasar.js';
import {tornado, picture, png} from './gambar.js';
import {setupSlide} from './penggeser.js';
import {mcHtml, mcCharts} from './montecarlo.js';

const METRICS = [['biaya', 'Biaya total', 'uang'], ['emisi', 'Emisi kumulatif', 'emisi'], ['per_ton', 'Biaya per ton', 'per_ton']];
const clean = s => String(s).replace(/[\\/:*?"<>|\n]/g, '-').replace(/\s+/g, ' ').trim().slice(0, 110);

export function setupSens(app, {tabs, here}) {
  const {api, ui, say, fail, menu, opts, saveAs} = app, S = () => app.S();
  let st, D = null, J = null, timer, ticket = 0;
  let slide = null;
  const reset = () => { slide?.reset(); st = {ref: null, mode: 'tornado', metric: 'biaya', edit: {}, off: {}, x: null, y: null, nx: 5, ny: 5, open: null, runs: '500', seed: '1'}; D = J = null; clearTimeout(timer); };
  reset();
  const select = (label, k, list_, val) => `<label title="${label}"><span>${label}</span><select data-uc="${k}" id="u-c-${k}" aria-label="${label}">${opts(list_, val)}</select></label>`;
  const modes = () => select(tr('Jenis uji'), 'mode', [['tornado', tr('Tornado')], ['dua', tr('Dua arah')], ['geser', tr('Penggeser')], ['mc', tr('Monte Carlo')]], st.mode);
  const go = () => st.mode === 'mc' ? tr('Jalankan simulasi') : tr('Jalankan uji');
  slide = setupSlide(app, {tabs, here: () => here() && st.mode === 'geser', controls: (d, more) => `${d ? select(tr('Skenario'), 'sc', d.daftar_skenario, d.skenario) : ''}${modes()}${more}`});
  const shown = () => J?.hasil?.jenis === st.mode ? J.hasil : null;      // hasil tornado tidak ditampilkan di bawah isian dua arah, dan sebaliknya

  const sc = () => D.skenario;
  const range = x => ({low: x.low, high: x.high, likely: null, ...st.edit[sc()]?.[x.key]});       // likely kosong: sebaran rata
  const on = x => !st.off[sc()]?.includes(x.key);
  const chosen = () => D.angka.filter(on);
  const unit = x => x.unit === 'poin' ? tr('poin') : x.kind === 'hemat' || x.kind === 'gas' ? x.unit : '%';
  const bound = (x, v) => x.kind === 'hemat' || x.kind === 'gas' ? `${num(v, 4)} ${x.unit}` : `${v > 0 ? '+' : ''}${num(v, 4)}${x.unit === 'poin' ? ' ' + tr('poin') : '%'}`;
  const pair = () => { const L = D.angka, find = k => L.find(x => x.key === k); const x = find(st.x) || find('karbon') || L[0]; return [x, find(st.y) && st.y !== x.key ? find(st.y) : L.find(z => z.kind === 'harga' && z !== x) || L.find(z => z !== x)]; };
  const parse = v => { const s = String(v).trim(); return s ? +(locale.desimal === ',' ? s.replace(/\./g, '').replace(',', '.') : s.replace(/,/g, '')) : NaN; };

  // ---- Susunan uji
  const named = (k, label) => k === 'low' ? tr('Batas bawah {0}', label) : k === 'high' ? tr('Batas atas {0}', label) : tr('Paling mungkin {0}', label);
  const inputs = (x, what, sides = ['low', 'high']) => { const r = range(x); return sides.map(k => `<input type="text" class="stat" id="u-${k}-${esc(what)}" data-ur="${esc(x.key)}" data-side="${k}" value="${r[k] === null ? '' : esc(raw(r[k]))}"${k === 'likely' ? ` placeholder="${tr('rata##sebaran')}"` : ''} aria-label="${named(k, esc(x.label))}">`); };
  const sourced = x => x.sourced ? `<span class="tanda" title="${tr('Rentang dari sumber di paket LCT')}">${tr('dari sumber')}</span>` : '';
  function list() {
    const n = chosen().length, open = st.open ?? !shown(), mc = st.mode === 'mc', sides = mc ? ['low', 'likely', 'high'] : ['low', 'high'];
    const count = (k, label) => `<label>${label} <input type="text" class="stat" id="u-${k}" data-mc="${k}" value="${esc(st[k])}"></label>`;
    return `${mc ? `<div class="acts uji">${count('runs', tr('Jumlah hitungan'))}${count('seed', tr('Benih acak'))}</div>` : ''}<details class="uji" id="u-list"${open ? ' open' : ''}><summary>${mc ? tr('Angka tidak pasti: {0} dari {1}', n, D.angka.length) : tr('Angka yang diuji: {0} dari {1}', n, D.angka.length)}</summary>
      <div class="acts"><button data-u="semua">${tr('Pilih semua')}</button><button data-u="kosong">${tr('Kosongkan')}</button><button data-u="bawaan">${tr('Kembalikan batas bawaan')}</button></div>
      <div class="tw"><table class="tb"><thead><tr><th class="l">${tr('Angka')}</th><th class="l">${tr('Jenis')}</th><th>${tr('Batas bawah')}</th>${mc ? `<th>${tr('Paling mungkin')}</th>` : ''}<th>${tr('Batas atas')}</th><th class="l">${tr('Satuan')}</th></tr></thead><tbody>${D.angka.map(x => { const cells = inputs(x, x.key, sides).map(i => `<td>${i}</td>`).join('');
      return `<tr><td class="l"><label class="ck"><input type="checkbox" data-uk="${esc(x.key)}" id="u-k-${esc(x.key)}"${on(x) ? ' checked' : ''}>${esc(x.label)}</label></td><td class="l">${esc(x.nama_jenis)}</td>${cells}<td class="l satu">${esc(unit(x))} ${sourced(x)}</td></tr>`; }).join('')}</tbody></table></div>
      <p class="mute nt">${tr('Persen berarti perubahan dari angka di proyek. Batas bawaan hanyalah titik awal; ubah sesuai keyakinan Anda.')}${mc ? ' ' + tr('Kosongkan Paling mungkin bila setiap nilai di dalam rentang sama peluangnya; isi bila ada nilai yang lebih mungkin.') : ''}</p></details>`;
  }
  function two() {
    const [x, y] = pair(), list_ = D.angka.map(z => [z.key, z.label]);
    const line = (axis, z, nk, label) => { const [a, b] = inputs(z, z.key); return `<tr><td class="l">${label}</td><td class="l"><select data-uxy="${axis}" id="u-${axis}" aria-label="${label}">${opts(list_, z.key)}</select></td><td>${a}</td><td>${b}</td><td class="l satu">${esc(unit(z))} ${sourced(z)}</td><td><select data-un="${nk}" id="u-${nk}" aria-label="${tr('Jumlah langkah {0}', label)}">${opts([2, 3, 5, 7, 9].map(n => [n, n]), st[nk])}</select></td></tr>`; };
    return `<div class="tw uji"><table class="tb"><thead><tr><th class="l">${tr('Arah')}</th><th class="l">${tr('Angka')}</th><th>${tr('Bawah')}</th><th>${tr('Atas')}</th><th class="l">${tr('Satuan')}</th><th>${tr('Langkah##jumlah')}</th></tr></thead><tbody>${line('x', x, 'nx', tr('Ke samping'))}${line('y', y, 'ny', tr('Ke bawah'))}</tbody></table></div>`;
  }

  // ---- Hasil
  const names = c => [c.berubah.length ? `◆ ${c.berubah.join(', ')}` : '', c.melanggar ? `✕ ${tr('melanggar batas')}` : ''].filter(Boolean).join('; ');
  const key = () => `<p class="mute nt">${tr('◆ pilihan teknologi, bahan bakar, atau pemasok berubah. ✕ ada batas yang dilanggar, jadi biayanya belum lengkap.')}</p>`;
  const metric = () => METRICS.find(m => m[0] === st.metric);
  const noPerTon = h => h.skenario === h.acuan ? tr('Biaya per ton dibandingkan terhadap skenario lain. Pilih acuan yang berbeda dari skenario yang diuji.') : tr('{0} tidak menghindari emisi dibanding {1}, jadi biaya per ton tidak bisa dihitung.', h.skenario, h.acuan);
  const heading = h => { const [, name, u] = metric(); return {name: tr(name), unit: h.satuan[u]}; };
  function rows(h) {
    const m = st.metric;
    return h.baris.map(r => ({x: r.angka, lo: r.bawah[m], hi: r.atas[m], r})).map(r => ({...r, swing: r.lo === null || r.hi === null ? -1 : Math.abs(r.hi - h.dasar[m]) + Math.abs(r.lo - h.dasar[m])})).sort((a, b) => b.swing - a.swing);
  }
  function tornadoHtml(h) {
    const {name, unit: u} = heading(h), m = st.metric, L = rows(h), flat = L.filter(r => r.swing >= 0 && r.swing <= 1e-9 * Math.max(1, Math.abs(h.dasar[m] || 0)));
    if (h.dasar[m] === null) return `<p class="note">${esc(noPerTon(h))}</p>`;
    // Yang berubah ditulis di bawah nama angkanya: daftarnya bisa panjang, dan kolom sendiri akan terjepit
    const figure = v => v === null ? '–' : num(v), note = list_ => list_.length ? list_.map(t => `<small class="mute">${esc(t)}</small>`).join('') : '';
    const line = (cls, label, span, lo, hi, gap, notes_) => `<tr${cls}><td class="l">${esc(label)}${note(notes_)}</td><td class="l satu">${esc(span)}</td><td>${figure(lo)}</td><td>${figure(hi)}</td><td>${figure(gap)}</td></tr>`;
    const table = `<table class="tb uji-hasil"><thead><tr><th class="l">${tr('Angka')}</th><th class="l">${tr('Rentang')}</th><th>${tr('Di batas bawah')}</th><th>${tr('Di batas atas')}</th><th>${tr('Jarak')}</th></tr></thead><tbody>${line(' class="sum"', tr('Tanpa perubahan'), '', h.dasar[m], h.dasar[m], 0, [names(h.dasar)].filter(Boolean))}${L.map(r => line('', r.x.label, `${bound(r.x, r.x.low)} … ${bound(r.x, r.x.high)}`, r.lo, r.hi, r.lo === null || r.hi === null ? null : Math.abs(r.hi - r.lo),
      [r.r.bawah, r.r.atas].map((c, i) => names(c) && `${i ? tr('Di batas atas') : tr('Di batas bawah')}: ${names(c)}`).filter(Boolean))).join('')}</tbody></table>`;
    return `<div class="plot" id="u-plot"></div>${flat.length ? `<p class="mute nt">${tr('Tidak mengubah ukuran ini: {0}.', esc(flat.map(r => r.x.label).join(', ')))}</p>` : ''}${key()}<h3>${esc(name)} (${esc(u)})</h3><div class="tw">${table}</div>`;
  }
  function drawChart(h) {
    const el = $('#u-plot'); if (!el) return; const {name, unit: u} = heading(h), m = st.metric;
    tornado(el, {base: h.dasar[m], unit: u, title: name, low: tr('Batas bawah'), high: tr('Batas atas'), rows: rows(h).filter(r => r.swing > 1e-9 * Math.max(1, Math.abs(h.dasar[m]))).map(r => ({n: r.x.label, lo: r.lo, hi: r.hi, loAt: bound(r.x, r.x.low), hiAt: bound(r.x, r.x.high), changed: r.r.bawah.berubah.length || r.r.atas.berubah.length, broken: r.r.bawah.melanggar || r.r.atas.melanggar}))});
  }
  function twoHtml(h) {
    const m = st.metric, {name, unit: u} = heading(h), base = h.dasar[m], a = h.angka_x, b = h.angka_y;
    if (base === null) return `<p class="note">${esc(noPerTon(h))}</p>`;
    const far = Math.max(1e-12, ...h.sel.flat().map(c => c[m] === null ? 0 : Math.abs(c[m] - base)));
    const cell = c => { const v = c[m], d = v === null ? 0 : (v - base) / far, mark = (c.berubah.length ? ' ◆' : '') + (c.melanggar ? ' ✕' : ''), tip = names(c);
      return `<td style="background:color-mix(in srgb,var(--s${d > 0 ? 1 : 0}) ${Math.round(Math.abs(d) * 30)}%,transparent)"${tip ? ` title="${esc(tip)}"` : ''}>${v === null ? '–' : num(v)}${mark}</td>`; };
    return `<h3>${esc(name)} (${esc(u)})</h3><p class="mute nt">${tr('Tanpa perubahan: {0}. Ke samping {1}, ke bawah {2}.', num(base), esc(a.label), esc(b.label))}</p>
      <div class="tw"><table class="tb dua" id="u-grid"><thead><tr><th class="l">${esc(b.label)} \\ ${esc(a.label)}</th>${h.x.map(v => `<th>${esc(bound(a, v))}</th>`).join('')}</tr></thead><tbody>${h.sel.map((r, j) => `<tr><th class="l">${esc(bound(b, h.y[j]))}</th>${r.map(cell).join('')}</tr>`).join('')}</tbody></table></div>
      <p class="mute nt">${tr('Warna menunjukkan naik (jingga) atau turun (biru) dibanding tanpa perubahan.')}</p>${key()}`;
  }
  function result() {
    const h = shown(); if (!h) return J?.galat ? `<p class="note salah">${esc(J.galat)}</p>` : J?.batal ? `<p class="mute">${tr('Uji dihentikan. Tidak ada yang berubah di proyek.')}</p>` : J?.aktif ? '' : `<p class="mute">${tr('Pilih angka dan batasnya, lalu tekan {0}. Proyek Anda tidak berubah.', go())}</p>`;
    const other = h.skenario !== D.skenario || h.acuan !== D.acuan;
    return `${other && !J.aktif ? `<p class="note">${tr('Hasil di bawah dari uji {0}, acuan {1}. Tekan {2} untuk pilihan di atas.', esc(h.skenario), esc(h.acuan), go())}</p>` : ''}${J.usang ? `<p class="note">${tr('Data sudah berubah sejak uji ini. Jalankan lagi untuk angka terbaru.')}</p>` : ''}
      <div class="tabs sub" role="tablist">${METRICS.map(([k, n]) => `<button role="tab" data-um="${k}" aria-selected="${k === st.metric}">${tr(n)}</button>`).join('')}</div>
      <p class="mute nt">${tr('Skenario {0}, acuan {1}.', esc(h.skenario), esc(h.acuan))} ${st.metric === 'biaya' ? tr('Nilai kini semua biaya selama masa simulasi, sudah dikurangi subsidi.') : st.metric === 'emisi' ? tr('Jumlah Scope 1 dan 2 selama masa simulasi.') : tr('Tambahan biaya dibagi emisi yang dihindari terhadap acuan, seperti di Biaya-manfaat.')}</p>
      ${h.jenis === 'tornado' ? tornadoHtml(h) : h.jenis === 'mc' ? mcHtml(h, st.metric, heading(h).unit, noPerTon(h)) : twoHtml(h)}`;
  }

  // ---- Seluruh layar
  async function draw() {
    if (st.mode === 'geser') return slide.draw();
    const t = ++ticket;
    let got, job; try { [got, job] = await Promise.all([api('sens_items', {scenario: ui.sc, reference: st.ref}), api('sens_state')]); } catch (e) { if (t === ticket && here()) $('#view').innerHTML = `${tabs()}<p class="empty">${esc(e.message)}</p>`; return; }
    if (t !== ticket || !here()) return;
    D = got; J = job; paint();
    if (J.aktif) watch();
  }
  function paint() {
    const v = $('#view'), old = v.querySelector('#u-body')?.scrollTop || 0, had = document.activeElement?.id;
    const sel = select;
    v.innerHTML = `${tabs()}<div class="ctl one">${sel(tr('Skenario'), 'sc', D.daftar_skenario, D.skenario)}${sel(tr('Skenario acuan'), 'ref', D.daftar_skenario, D.acuan)}${modes()}<span class="r">${shown() && !S().demo ? `<button data-u="ekspor">${tr('Ekspor…')}</button>` : ''}${J.aktif ? `<button data-u="stop">${tr('Hentikan')}</button>` : `<button data-u="run" id="u-run">${go()}</button>`}</span></div>
      <div class="scroll pad" id="u-body"><div id="u-job">${progress()}</div>${st.mode === 'dua' ? two() : list()}<div id="u-out">${result()}</div></div>`;
    if (shown()?.jenis === 'tornado') drawChart(J.hasil);
    if (shown()?.jenis === 'mc') mcCharts(v, J.hasil, st.metric, heading(J.hasil).name, heading(J.hasil).unit);
    $('#u-body').scrollTop = old; if (had?.startsWith('u-')) document.getElementById(had)?.focus();
    const d = $('#u-list'); if (d) d.ontoggle = () => { st.open = d.open; };
  }
  const progress = () => J?.aktif ? `<p class="acts"><progress max="${J.dari}" value="${J.ke}"></progress><span>${tr('Menghitung {0} dari {1}', Math.min(J.ke + 1, J.dari), J.dari)}</span></p>` : '';
  function watch() {
    clearTimeout(timer);
    timer = setTimeout(async () => {
      if (!here()) return;                    // uji tetap jalan; layar mengambil keadaannya lagi saat dibuka
      try { J = await api('sens_state'); } catch (e) { return fail(e); }
      if (!here()) return;
      if (J.aktif) { const el = $('#u-job'); if (el) el.innerHTML = progress(); return watch(); }
      if (J.hasil) st.open = false;
      paint();
    }, 300);
  }
  async function run() {
    const item = x => ({key: x.key, ...range(x)}), ok = r => Number.isFinite(r.low) && Number.isFinite(r.high) && (st.mode !== 'mc' || r.likely === null || Number.isFinite(r.likely));
    const bad = (st.mode === 'dua' ? pair() : chosen()).find(x => !ok(range(x)));
    if (bad) return say(tr('{0}: batas bawah dan atas harus angka.', bad.label), true);
    const how = {scenario: D.skenario, reference: D.acuan, mode: st.mode};
    if (st.mode === 'mc') {
      const [runs, seed] = [parse(st.runs), parse(st.seed)];
      if (!Number.isInteger(runs) || !Number.isInteger(seed)) return say(tr('Jumlah hitungan dan benih acak harus bilangan bulat.'), true);
      Object.assign(how, {runs, seed});
    }
    if (st.mode !== 'dua') how.items = chosen().map(item); else { const [x, y] = pair(); Object.assign(how, {x: item(x), y: item(y), nx: st.nx, ny: st.ny}); }
    try { await api('sens_start', how); J = await api('sens_state'); paint(); watch(); } catch (e) { fail(e); }
  }
  function outMenu(x, y) {
    const h = J.hasil, el = $('#u-plot'), {name} = heading(h), kind = h.jenis === 'mc' ? tr('Simulasi Monte Carlo') : tr('Uji sensitivitas'), title = `${kind}, ${name}`;
    const table = ext => () => saveAs({title: tr('Ekspor tabel'), kinds: 'excel', name: clean(`${S().name} - ${kind}`) + '.' + ext, put: (path, overwrite) => api('sens_save', {path, overwrite})});
    const image = ext => () => saveAs({title: tr('Simpan gambar'), kinds: ext, name: clean(`${S().name} - ${title}`) + '.' + ext, put: async (path, overwrite) => { const s = picture(el, {title, sub: tr('Skenario {0}, acuan {1}.', h.skenario, h.acuan), foot: [S().name, S().label.toLowerCase(), tr('dibuat dengan Divo')].filter(Boolean).join(', ')}); return api('save_image', {path, overwrite, data: ext === 'png' ? await png(s, 3) : s}); }});
    const has = !!el?.querySelector('svg');
    menu([[tr('Tabel ke Excel…'), table('xlsx')], [tr('Tabel ke CSV…'), table('csv')], null, [tr('Gambar PNG…'), image('png'), '', {off: !has}], [tr('Gambar SVG…'), image('svg'), '', {off: !has}]], x, y);
  }

  const view = $('#view');
  view.addEventListener('change', e => {
    if (!here()) return; const t = e.target, d = t.dataset;
    if (d.uc === 'sc') { ui.sc = t.value; J = null; return app.refresh(); }
    if (d.uc === 'ref') { st.ref = t.value; return draw(); }
    if (d.uc === 'mode') { const was = st.mode; st.mode = t.value; if (st.mode === 'geser' || was === 'geser' || !D) return draw(); paint(); $('#u-body').scrollTop = 0; return; }
    if (!D || st.mode === 'geser') return;
    if (d.uk !== undefined) { const off = new Set(st.off[sc()] || []); t.checked ? off.delete(d.uk) : off.add(d.uk); st.off[sc()] = [...off]; st.open = true; return paint(); }
    if (d.mc) { st[d.mc] = t.value; return; }
    if (d.ur !== undefined) {
      const v = d.side === 'likely' && !t.value.trim() ? null : parse(t.value);
      (st.edit[sc()] ||= {})[d.ur] = {...st.edit[sc()][d.ur], [d.side]: v}; t.classList.toggle('salah', Number.isNaN(v)); return;
    }
    if (d.uxy) { const [x, y] = pair(); st.x = x.key; st.y = y.key; if (t.value === (d.uxy === 'x' ? st.y : st.x)) [st.x, st.y] = [st.y, st.x]; else st[d.uxy] = t.value; return paint(); }
    if (d.un) st[d.un] = +t.value;
  });
  view.addEventListener('click', e => {
    if (!here() || !D || st.mode === 'geser') return; const u = e.target.closest('[data-u]')?.dataset.u, m = e.target.closest('[data-um]')?.dataset.um;
    if (m) { st.metric = m; return paint(); }
    if (u === 'run') run();
    if (u === 'stop') api('sens_stop').then(watch, fail);
    if (u === 'semua' || u === 'kosong') { st.off[sc()] = u === 'kosong' ? D.angka.map(x => x.key) : []; st.open = true; paint(); }
    if (u === 'bawaan') { delete st.edit[sc()]; st.open = true; paint(); }
    if (u === 'ekspor') { const r = e.target.closest('[data-u]').getBoundingClientRect(); outMenu(r.left, r.bottom); }
  });

  return {draw, reset};
}
