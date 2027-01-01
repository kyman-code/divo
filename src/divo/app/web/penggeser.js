// Penggeser di layar Sensitivitas: geser paling banyak enam angka kunci, lalu grafiknya dihitung ulang.
// Proyek tidak berubah sampai "Simpan ke skenario" ditekan.
import {tr} from './bahasa.js';
import {$, esc, num} from './dasar.js';
import {macc} from './gambar.js';
import {plot} from './grafik.js';

export function setupSlide(app, {tabs, here, controls}) {
  const {api, ui, say, fail} = app;
  let st, D = null, R = null, busy = false, wrong = '', ticket = 0;
  const reset = () => { st = {val: {}, pick: {}, year: null, open: false}; D = R = null; busy = false; wrong = ''; };
  reset();

  const sc = () => D.skenario;
  const year = () => st.year || D.tahun_tersedia[Math.min(5, D.tahun_tersedia.length - 1)];
  const picked = () => (st.pick[sc()] ||= [...D.bawaan]).filter(k => D.daftar.some(x => x.key === k));
  const value = k => st.val[sc()]?.[k] || 0;
  const moved = () => Object.fromEntries(picked().filter(value).map(k => [k, value(k)]));
  const shown = (x, v) => x.unit === '%' ? `${v > 0 ? '+' : ''}${num(v, 4)}%` : x.unit === 'poin' ? `${v > 0 ? '+' : ''}${num(v, 4)} ${tr('poin')}` : `${num(v, 4)} ${x.unit}`;

  const slider = x => `<div class="geser"><label for="g-${esc(x.key)}">${esc(x.label)}</label><output for="g-${esc(x.key)}">${esc(shown(x, value(x.key)))}</output>
    <input type="range" id="g-${esc(x.key)}" data-g="${esc(x.key)}" min="${x.low}" max="${x.high}" step="${x.step}" value="${value(x.key)}"></div>`;
  function chooser() {
    const on = picked();
    return `<details class="uji" id="g-list"${st.open ? ' open' : ''}><summary>${tr('Ganti angka ({0} dari {1})', on.length, D.paling_banyak)}</summary>
      ${D.daftar.map(x => `<label class="ck"><input type="checkbox" data-gk="${esc(x.key)}" id="g-k-${esc(x.key)}"${on.includes(x.key) ? ' checked' : ''}>${esc(x.label)}</label>`).join('')}</details>`;
  }
  const change = (now, was) => { const d = now - was; return Math.abs(d) <= 1e-9 * Math.max(Math.abs(was), 1e-30) ? tr('Sama dengan proyek') : `${d > 0 ? '+' : '−'}${num(Math.abs(d), 3)}${was ? ` (${d > 0 ? '+' : '−'}${num(100 * Math.abs(d / was), 2)}%)` : ''} ${tr('dari proyek')}`; };
  const tile = (name, unit, now, was) => `<div class="angka"><span>${name}</span><b>${num(now)}</b> <small>${esc(unit)}</small><p>${change(now, was)}</p></div>`;
  function result() {
    if (wrong) return `<p class="note salah">${esc(wrong)}</p>`;
    if (!R) return `<p class="mute">${tr('Menghitung…')}</p>`;
    const end = R.tahun.at(-1), K = R.kurva;
    return `<div class="angka-baris">${tile(tr('Biaya total'), R.satuan.uang, R.angka.biaya, R.asal.biaya)}${tile(tr('Emisi kumulatif'), R.satuan.emisi, R.angka.emisi, R.asal.emisi)}${tile(tr('Emisi {0}', end), R.satuan.emisi, R.emisi.at(-1), R.emisi_asal.at(-1))}</div>
      ${R.berubah.length ? `<p class="nt">${tr('Pilihan yang berubah: {0}.', esc(R.berubah.join(', ')))}</p>` : ''}${R.melanggar ? `<p class="note">${tr('Ada batas yang dilanggar, jadi biayanya belum lengkap.')}</p>` : ''}
      <h3>${tr('Emisi per tahun')}</h3><div class="plot" id="g-emisi"></div>
      <h3>${esc(K.title)}</h3><div class="plot" id="g-kurva"></div>${K.notes.map(n => `<p class="mute nt">${esc(n)}</p>`).join('')}`;
  }
  function charts() {
    if (!R || wrong) return;
    plot($('#g-emisi'), {years: R.tahun, series: [{n: tr('Di proyek'), c: 99, y: R.emisi_asal}, {n: tr('Digeser'), c: 0, y: R.emisi}], unit: R.satuan.emisi, kind: 'garis', title: tr('Emisi per tahun'), height: 220});
    macc($('#g-kurva'), R.kurva.data, {height: 300, title: R.kurva.title});
  }
  const acts = () => { const n = Object.keys(moved()).length; return `<button data-g0 ${n ? '' : 'disabled'}>${tr('Kembalikan')}</button><button data-gs id="g-simpan" ${n && !busy ? '' : 'disabled'}>${tr('Simpan ke skenario')}</button>`; };

  function paint() {
    const v = $('#view'), old = v.querySelector('#g-body')?.scrollTop || 0, had = document.activeElement?.id, years = D.tahun_tersedia;
    v.innerHTML = `${tabs()}<div class="ctl one">${controls(D, `<label><span>${tr('Tahun kurva')}</span><select data-gy id="g-tahun" aria-label="${tr('Tahun kurva')}">${years.map(y => `<option${y === year() ? ' selected' : ''}>${y}</option>`).join('')}</select></label>`)}<span class="r">${acts()}</span></div>
      <div class="scroll pad" id="g-body"><div class="geser-layar"><div class="geser-kiri">${D.daftar.filter(x => picked().includes(x.key)).sort((a, b) => picked().indexOf(a.key) - picked().indexOf(b.key)).map(slider).join('')}${chooser()}
        <p class="mute nt">${tr('Menggeser tidak mengubah proyek. Persen berarti perubahan dari angka di skenario ini.')}</p></div><div class="geser-kanan${busy ? ' sibuk' : ''}" id="g-out" aria-busy="${busy}">${result()}</div></div></div>`;
    charts();
    $('#g-body').scrollTop = old; if (had?.startsWith('g-')) document.getElementById(had)?.focus();
    const d = $('#g-list'); if (d) d.ontoggle = () => { st.open = d.open; };
  }
  async function compute() {
    const t = ++ticket; busy = true; wrong = ''; paint();
    try { const got = await api('slide', {scenario: sc(), values: moved(), year: year()}); if (t !== ticket) return; R = got; }
    catch (e) { if (t !== ticket) return; if (!e.data) return fail(e); R = null; wrong = e.message; }
    busy = false; if (here()) paint();
  }
  async function draw() {
    const t = ++ticket;
    let got; try { got = await api('slide_items', {scenario: ui.sc}); } catch (e) { if (t === ticket && here()) $('#view').innerHTML = `${tabs()}<div class="ctl one">${controls(null, '')}</div><p class="empty">${esc(e.message)}</p>`; return; }
    if (t !== ticket || !here()) return;
    if (D?.skenario !== got.skenario) R = null;
    D = got; if (st.year && !D.tahun_tersedia.includes(st.year)) st.year = null;
    return compute();
  }
  async function save() {
    const name = sc(), values = moved();
    try { await api('slide_save', {scenario: name, values}); } catch (e) { return fail(e); }
    delete st.val[name];
    await app.refresh();
    say(tr('Tersimpan ke skenario {0}.', name), false, [tr('Hitung ulang'), () => app.run()]);
  }

  const view = $('#view');
  view.addEventListener('input', e => {
    const k = e.target.dataset?.g; if (!here() || !D || k === undefined) return;
    (st.val[sc()] ||= {})[k] = +e.target.value;
    e.target.previousElementSibling.textContent = shown(D.daftar.find(x => x.key === k), +e.target.value);
  });
  view.addEventListener('change', e => {
    if (!here() || !D) return; const t = e.target, d = t.dataset;
    if (d.g !== undefined) { (st.val[sc()] ||= {})[d.g] = +t.value; return compute(); }
    if (d.gy !== undefined) { st.year = +t.value; return compute(); }
    if (d.gk !== undefined) {
      const on = picked(); st.open = true;
      if (t.checked && on.length >= D.paling_banyak) { say(tr('Paling banyak {0} penggeser. Lepas satu dulu.', D.paling_banyak), true); t.checked = false; return; }
      st.pick[sc()] = t.checked ? [...on, d.gk] : on.filter(k => k !== d.gk);
      const had = value(d.gk); if (!t.checked && st.val[sc()]) delete st.val[sc()][d.gk];
      return had && !t.checked ? compute() : paint();
    }
  });
  view.addEventListener('click', e => {
    if (!here() || !D) return;
    if (e.target.closest('[data-g0]')) { delete st.val[sc()]; compute(); }
    if (e.target.closest('[data-gs]')) save();
  });

  return {draw, reset};
}
