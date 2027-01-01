// Jendela utama Divo: menu, pohon, tabel, skenario, perhitungan, hasil, dan panel yang bisa disusun ulang.
import {$, $$, esc, cap, num, raw, locale, api, upload, bye, ic, nav, twist, ApiError, DEMO} from './dasar.js';
import {setupHelp} from './bantuan.js';
import {plot} from './grafik.js';
import {setup} from './analisis.js';
import {drawDiagram} from './diagram.js';
import {Grid} from './tabel.js';
import {picker, suggest, functions, functionAt} from './rumus.js';
import {setupStock} from './stok.js';
import {setupLct} from './lct.js';
import {setupFinance} from './keuangan.js';
import {tr, bhs, language} from './bahasa.js';
import {drawHome as drawStart, onHome, chosen, load as loadHome} from './beranda.js';

const BASE = 'Data dasar', own = n => n === BASE || n === '(beli)' ? tr(n) : n, VERSION = document.body.dataset.versi, APP = document.body.dataset.nama || 'Divo';
export const TAGLINE = 'Industrial Decarbonization Modeling Platform';      // tidak diterjemahkan
const logo = () => document.documentElement.dataset.tema === 'gelap' ? 'logo-terang.svg' : 'logo.svg';
const VIEWS = {data: 'Data', diagram: 'Diagram', skenario: 'Skenario', stok: 'Stok', hitung: 'Perhitungan', hasil: 'Hasil', dasbor: 'Dasbor', lct: 'LCT', keuangan: 'Keuangan'};
const SUSUNAN = [['tumpuk', 'Tumpuk'], ['baris', 'Satu baris'], ['daftar', 'Daftar']];
const BILAH = [['pita', 'Pita dengan ikon besar'], ['samping', 'Ikon di sisi kiri'], ['klasik', 'Klasik, tab di atas layar']];
const MODES = () => [['optimasi', tr('Optimasi biaya')], ['accounting', tr('Accounting (pangsa sendiri)')], ['optimasi pasokan', tr('Optimasi pasokan saja')], ['optimasi permintaan', tr('Optimasi permintaan saja')]];
const HORIZONS = () => [['tahunan', tr('Tahun demi tahun')], ['seluruh', tr('Seluruh periode')]];
const PANELS = {model: 'Model', properti: 'Properti', grafik: 'Grafik data', pesan: 'Pesan', bantuan: 'Bantuan'};
let S = {open: false, settings: null}, T = null, M = {problems: [], history: []};
const ui = {view: 'data', node: 'proyek', sc: BASE, tab: '', q: '', edit: null, cmp: null, scsel: '', open: new Set(), qv: '', fold: new Set(), lain: [], trl: 0, calc: 'persoalan'};
const P = () => S.settings.panel, set = o => { Object.assign(S.settings, o); applySettings(); return api('settings', o).then(take).catch(fail); };
// Proyek yang skenarionya belum mengubah apa pun masih diisi di Data dasar
const firstSc = () => S.scenarios.slice(1).some(s => s.own) ? S.scenarios[1].name : BASE;
const scn = n => S.scenarios?.find(s => s.name === n);

// ---- Pesan singkat dan dialog -------------------------------------------------
let toastTimer;
function say(text, bad = false, action = null, stay = false) {
  const o = $('#toast'); o.className = bad ? 'salah' : ''; o.innerHTML = `<span>${esc(text)}</span>${action ? `<button>${esc(action[0])}</button>` : ''}`; o.hidden = false;
  if (action) o.querySelector('button').onclick = () => { o.hidden = true; action[1](); };
  clearTimeout(toastTimer); if (!stay) toastTimer = setTimeout(() => o.hidden = true, bad || action ? 9000 : 4000);
}
// Kesalahan di layar ikut dicatat di kesalahan.txt, paling banyak 20 setiap kali Divo dibuka
let told = 0;
const report = e => { if (!DEMO && told++ < 20) api('trouble', {text: `${ui.view} ${ui.node}\n${e?.stack || e}`}).catch(() => {}); };
const fail = e => { if (!(e instanceof ApiError)) { console.error(e); report(e); say(tr('Ada kesalahan di layar. Pekerjaan Anda aman.'), true); } else { say(e.message, true); if (e.data.putus) lost(); } };
// `body` HTML; `ok(form)` boleh mengembalikan janji, dan galatnya tampil di dalam dialog
function dlg({title, body, ok, label = 'OK', wide = false, buttons = [], ready}) {
  const d = $('#dlg'); d.className = wide ? 'w' : '';
  d.innerHTML = `<form method="dialog"><div class="cap"><span>${esc(title)}</span><button type="button" data-x aria-label="${tr('Tutup')}">×</button></div><div class="bd">${body}</div><div class="er" role="alert"></div><div class="bt">${buttons.map((b, i) => `<button type="button" data-b="${i}">${esc(b[0])}</button>`).join('')}${ok ? `<button type="submit" class="ok">${esc(label)}</button>` : ''}<button type="button" data-x>${ok ? tr('Batal') : tr('Tutup')}</button></div></form>`;
  const f = d.querySelector('form'), er = d.querySelector('.er'), val = () => {
    const o = Object.fromEntries(new FormData(f)); f.querySelectorAll('fieldset[data-many]').forEach(s => o[s.dataset.many] = [...s.querySelectorAll('input:checked')].map(i => i.value)); return o; };
  const run = fn => async e => { e?.preventDefault(); er.textContent = ''; try { if (await fn(val(), f) !== false) { d.close(); if (ui.toGrid) { ui.toGrid = false; gridEl()?.focus(); } } } catch (x) { const odd = !(x instanceof ApiError) && x.constructor !== Error; if (odd) { console.error(x); report(x); } er.textContent = odd ? tr('Ada kesalahan di layar. Pekerjaan Anda aman.') : x.message; } };
  f.onsubmit = run(ok || (() => true)); d.querySelectorAll('[data-x]').forEach(b => b.onclick = () => d.close());
  d.querySelectorAll('[data-b]').forEach(b => b.onclick = run(buttons[b.dataset.b][1]));
  if (!d.open) d.showModal();
  ready?.(f, val); (f.querySelector('.bd [autofocus]') || f.querySelector('.bd input:not([type=checkbox]),.bd select,.bt .ok'))?.focus();
}
const confirm_ = (title, text, label, ok) => dlg({title, body: `<p>${esc(text)}</p>`, label, ok});
const opts = (L, v) => L.map(x => Array.isArray(x) ? x : [x, own(x)]).map(([a, b]) => `<option value="${esc(a)}"${String(a) === String(v) ? ' selected' : ''}>${esc(b)}</option>`).join('');
const field = (label, name, value = '', extra = '') => `<label for="f-${name}">${label}</label><input type="text" id="f-${name}" name="${name}" value="${esc(value)}" autocomplete="off" ${extra}>`;
const choose = (label, name, list, value = '') => `<label for="f-${name}">${label}</label><select id="f-${name}" name="${name}">${opts(list, value)}</select>`;
const many = (label, name, list, on = []) => `<span>${label}</span><fieldset data-many="${name}">${list.map(x => `<label><input type="checkbox" value="${esc(x)}"${on.includes(x) ? ' checked' : ''}>${esc(own(x))}</label>`).join('') || `<small class="mute">${tr('Belum ada.')}</small>`}</fieldset>`;

// ---- Menu tarik ----------------------------------------------------------------
// Isi: [teks, tindakan, pintasan, {tick, off}] | null (garis) | 'judul'
const LOCAL = () => ['Buka…', 'Simpan', 'Simpan sebagai…', 'Impor dari Excel atau CSV…', 'Ekspor ke Excel atau CSV…', 'Buat laporan PDF dan Word…', 'Perbarui dari Excel…', 'Tabel ke Excel…', 'Tabel ke CSV…', 'Gambar PNG…', 'Gambar SVG…', 'PowerPoint…'].map(x => tr(x));      // butuh berkas, jadi mati di demo
function menu(items, x, y, from) {
  if (DEMO) items = items.map(m => Array.isArray(m) && LOCAL().includes(m[0]) ? [m[0], m[1], tr('di aplikasi unduhan'), {off: true}] : m);
  const p = $('#pop'); p.innerHTML = items.map((m, i) => m === null ? '<hr>' : typeof m === 'string' ? `<em>${esc(m)}</em>` : `<button role="menuitem" data-m="${i}" class="${m[3]?.tick ? 'ck' : ''}"${m[3]?.off ? ' disabled' : ''}><span>${esc(m[0])}</span>${m[2] ? `<kbd>${esc(m[2])}</kbd>` : ''}</button>`).join('');
  p.hidden = false; p.style.left = Math.max(2, Math.min(x, innerWidth - p.offsetWidth - 4)) + 'px'; p.style.top = Math.max(2, Math.min(y, innerHeight - p.offsetHeight - 4)) + 'px';
  $$('#menu>button').forEach(b => b.setAttribute('aria-expanded', b === from));
  p.onclick = e => { const b = e.target.closest('[data-m]'); if (b) { shut(); items[b.dataset.m][1](); } };
  p.onkeydown = e => { const L = [...p.querySelectorAll('button:not(:disabled)')], i = L.indexOf(document.activeElement);
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); L[(i + (e.key === 'ArrowDown' ? 1 : -1) + L.length) % L.length]?.focus(); }
    if (from && (e.key === 'ArrowRight' || e.key === 'ArrowLeft')) { const B = $$('#menu>button'); B[(B.indexOf(from) + (e.key === 'ArrowRight' ? 1 : -1) + B.length) % B.length].click(); }
    if (e.key === 'Escape') { shut(); from?.focus(); } };
  p.querySelector('button:not(:disabled)')?.focus({preventScroll: true});
}
const shut = () => { $('#pop').hidden = true; $$('#menu>button').forEach(b => b.setAttribute('aria-expanded', false)); };
addEventListener('pointerdown', e => { if (!e.target.closest('#pop,#menu')) shut(); }, true);

const MENUS = {
  Berkas: () => [[tr('Proyek baru…'), newProject, 'Ctrl+Alt+N'], [tr('Contoh semen'), () => openExample('semen')], [tr('Contoh baja'), () => openExample('baja')], [tr('Contoh pasokan dan permintaan'), () => openExample('pasokan')], [tr('Buka…'), openDialog, 'Ctrl+O'], null,
    [tr('Simpan'), () => save(), 'Ctrl+S', {off: !S.open}], [tr('Simpan sebagai…'), () => save(true), 'Ctrl+Shift+S', {off: !S.open}], [tr('Riwayat versi…'), versionsDialog, '', {off: !S.open}], null,
    [tr('Impor dari Excel atau CSV…'), () => $('#file').click()], [tr('Ekspor ke Excel atau CSV…'), exportDialog, '', {off: !S.open}], [tr('Perbarui dari Excel…'), () => excelDialog().catch(fail), '', {off: !S.open}], null, [tr('Tutup proyek'), () => leave(() => go('close')), '', {off: !S.open}]],
  Edit: () => [[tr('Urungkan{0}', S.undo ? ` "${S.undo}"` : ''), undo, 'Ctrl+Z', {off: !S.undo}], [tr('Ulangi{0}', S.redo ? ` "${S.redo}"` : ''), redo, 'Ctrl+Y', {off: !S.redo}], null,
    [tr('Isi ke kanan'), () => grid.fill('kanan'), 'Ctrl+R', {off: !tabling()}], [tr('Isi ke bawah'), () => grid.fill('bawah'), 'Ctrl+D', {off: !tabling()}], [tr('Kembalikan ke induk'), () => grid.reset(), '', {off: !tabling() || ui.sc === BASE}], null,
    [tr('Cari dan ganti…'), findDialog, 'Ctrl+H', {off: !S.open}]],
  Tampilan: () => [tr('Panel'), ...Object.entries(PANELS).map(([k, n]) => [tr(n), () => togglePanel(k), '', {tick: !P().tutup.includes(k)}]), [tr('Kembalikan susunan panel'), resetPanels], null,
    tr('Tema'), ...[['terang', tr('Terang')], ['gelap', tr('Gelap')], ['sistem', tr('Ikuti Windows')]].map(([k, n]) => [n, () => set({tema: k}), '', {tick: S.settings.tema === k}]), null,
    tr('Susunan parameter'), ...SUSUNAN.map(([k, n]) => [tr(n), () => set({susunan: k}).then(refresh), '', {tick: S.settings.susunan === k}]), null,
    tr('Gaya bilah'), ...BILAH.map(([k, n]) => [tr(n), () => set({bilah: k}).then(refresh), '', {tick: S.settings.bilah === k}]), null, [tr('Warna, kepadatan, dan angka…'), lookDialog]],
  Model: () => [[tr('Tambah produk…'), () => addFlow('produk')], [tr('Tambah energi…'), () => addFlow('energi')], [tr('Tambah bahan…'), () => addFlow('bahan')], [tr('Tambah produk antara…'), () => addFlow('antara')], [tr('Tambah teknologi…'), () => addTech()], [tr('Tambah pemasok energi…'), () => addSupplier()], [tr('Tambah proses…'), () => addSimple('Proses')],
    [tr('Tambah batas…'), addLimit], [tr('Tambah asumsi…'), () => addSimple('Asumsi')], [tr('Tambah kelompok…'), addFolder], null, [tr('Terapkan teknologi rendah karbon (LCT)…'), () => show('lct')], null, [S.plants?.length ? tr('Pabrik…') : tr('Tambah pabrik…'), plantDialog], null, ...branchMenu(ui.node)].map(x => x && [x[0], x[1], x[2], {off: !S.open || x[3]?.off}]),
  Skenario: () => [[tr('Tambah skenario…'), () => addScenario()], [tr('Gabungkan skenario…'), () => addScenario(true)], null, ...scMenu(ui.sc)].map(x => x && [x[0], x[1], x[2], {off: !S.open || x[3]?.off}]),
  Hitung: () => [[tr('Hitung yang berubah'), () => run(), 'F9', {off: !S.open || S.job?.aktif}], [tr('Hitung skenario ini'), () => run([ui.sc], true), '', {off: !S.open || S.job?.aktif || !canRun(ui.sc)}], [tr('Hitung ulang semua'), () => run(null, true), '', {off: !S.open || S.job?.aktif}], null,
    [tr('Hentikan perhitungan'), cancel, 'Esc', {off: !S.job?.aktif}], null, [tr('Ringkasan persoalan'), () => { ui.calc = 'persoalan'; show('hitung'); }, '', {off: !S.open}], [tr('Riwayat perhitungan'), () => { ui.calc = 'riwayat'; show('hitung'); }, '', {off: !S.open}]],
  Hasil: () => [[tr('Simpan tampilan ke dasbor…'), () => A.pin()], [tr('Variabel sendiri…'), () => A.variables()], null, [tr('Ekstrak data…'), () => A.extract()], [tr('Buat laporan PDF dan Word…'), () => A.report()]].map(x => x && [x[0], x[1], '', {off: !S.open}]),
  Bantuan: () => [[tr('Bantuan untuk layar ini'), () => help.open('layar'), 'F1'], [tr('Semua topik'), () => help.open('semua')], [tr('Expression: rumus dan fungsi'), () => help.rumus()], [tr('Tutorial'), () => help.open('tutorial')], [tr('Pintasan papan ketik'), keysDialog], null, [tr('Tentang Divo'), () => dlg({title: tr('Tentang Divo'), body: `<img class="tentang" src="${logo()}" alt="Divo"><p><b>${esc(APP)} ${esc(VERSION)}</b><br>${TAGLINE}</p><p>${tr('Lisensi Apache 2.0. Solver: HiGHS. Semua data tetap di komputer Anda.')}</p>`})]]};
const canRun = s => s !== BASE || S.scenarios?.length === 1;
const tabling = () => S.open && ui.view === 'data' && T?.table.rows.length;

function drawMenu() {
  $('#menu').innerHTML = Object.keys(MENUS).map(k => `<button role="menuitem" aria-haspopup="true" aria-expanded="false" data-menu="${k}">${tr(k)}</button>`).join('');
  $('#utama .merek').innerHTML = !S.open ? '' : `<img src="${S.settings.bilah === 'klasik' ? logo() : 'logo-terang.svg'}" alt="${esc(APP)}">`;
  $('#utama .fn').textContent = S.open ? `${S.name}${S.dirty ? ' *' : ''}` : '';
  $('#utama .kn').innerHTML = `<span class="bhs" role="group" aria-label="${tr('Bahasa')}">${[['id', 'ID', 'Bahasa Indonesia'], ['en', 'EN', 'English']].map(([k, n, x]) => `<button data-bhs="${k}" lang="${k}" title="${x}" aria-pressed="${bhs.kode === k}">${n}</button>`).join('')}</span>`;
  document.title = S.open ? `${S.dirty ? '* ' : ''}${S.name} - ${APP}` : APP;
}
// Delapan layar utama: isinya tetap, apa pun cabang yang dipilih. Letaknya menurut gaya bilah yang dipilih pengguna
function drawNav() {
  const el = $('#nav');
  el.setAttribute('aria-label', tr('Navigasi utama')); el.hidden = !S.open;
  el.innerHTML = !S.open ? '' : Object.entries(VIEWS).map(([k, n], i) => `<button data-v="${k}"${k === ui.view ? ' aria-current="page"' : ''} title="${tr('{0} (Ctrl+{1})', tr(n), i + 1)}">${nav(k)}<span>${tr(n)}</span>${k === 'hasil' && S.stale.length ? `<b role="img" aria-label="${tr('Ada hasil yang perlu dihitung ulang')}"></b>` : ''}${k === 'lct' && S.lct?.baru ? `<b role="img" aria-label="${tr('Ada angka LCT yang lebih baru')}"></b>` : ''}</button>`).join('');
}
$('#nav').onclick = e => { const v = e.target.closest('[data-v]')?.dataset.v; if (v) show(v); };
// Berganti bahasa tidak menutup proyek dan tidak membuang isian yang sedang diketik
async function speak(k) {
  if (k === bhs.kode) return;
  grid.commit(); await set({bahasa: k}); await language(k); drawPanelNames(); help.reload(); functions().catch(() => {}); $('#view').innerHTML = ''; $('#toast').hidden = true; await refresh();
}
$('#utama .kn').onclick = e => { const k = e.target.closest('[data-bhs]')?.dataset.bhs; if (k) speak(k).catch(fail); };
$('#menu').onclick = e => { const b = e.target.closest('[data-menu]'); if (!b) return; if (b.getAttribute('aria-expanded') === 'true') return shut(); const r = b.getBoundingClientRect(); menu(MENUS[b.dataset.menu](), r.left, r.bottom, b); };
$('#menu').onpointerover = e => { const b = e.target.closest('[data-menu]'); if (b && !$('#pop').hidden && $('#menu [aria-expanded=true]') && b.getAttribute('aria-expanded') !== 'true') b.click(); };

// ---- Banyak pabrik (v2.0) ------------------------------------------------------
// Di layar isian, "Semua pabrik" menampilkan isian pabrik pertama; pilihannya menyebut itu
function plantSelect() {
  if (!S.plants.length) return '';
  const all = ['data', 'diagram', 'stok', 'lct'].includes(ui.view) ? tr('Semua ({0})', S.data_plant) : tr('Semua pabrik');
  return `<label><span>${tr('Pabrik')}</span><select id="pabrik" title="${esc(tr('Di layar isian, Semua menampilkan isian pabrik pertama. Di hasil, Semua menampilkan jumlah seluruh pabrik.'))}">${opts([['', all], ...S.plants.map(p => [p, p])], S.plant)}</select></label>`;
}
function plantDialog() {
  const L = S.plants, note = tr('Pabrik berikutnya mula-mula sama dengan pabrik pertama. Yang disimpan hanya isian yang Anda ubah di pabrik itu, termasuk harga; data lain mengikuti pabrik pertama. Daftar skenarionya sama untuk semua pabrik.');
  const add = v => ask('plant', {do: 'tambah', name: v.name, first: v.first || ''});
  if (!L.length) return dlg({title: tr('Tambah pabrik'), label: tr('Tambah'), body: `<p>${note}</p><div class="fm">${field(tr('Nama pabrik yang sekarang'), 'first', tr('Pabrik 1'))}${field(tr('Nama pabrik baru'), 'name')}</div>`, ok: add});
  const row = (n, i) => `<li><span>${esc(n)}${i ? '' : ` <small class="mute">${tr('(pabrik pertama)')}</small>`}</span><button type="button" data-ren="${i}">${tr('Ganti nama')}</button><button type="button" data-del="${i}"${i ? '' : ' disabled'}>${tr('Hapus')}</button></li>`;
  dlg({title: tr('Pabrik'), label: tr('Tambah pabrik'), body: `<ul class="daftar-pabrik">${L.map(row).join('')}</ul><p class="mute">${note}</p><div class="fm">${field(tr('Nama pabrik baru'), 'name')}</div>`, ok: add,
    ready: f => { f.querySelectorAll('[data-ren]').forEach(b => b.onclick = () => renamePlant(L[+b.dataset.ren])); f.querySelectorAll('[data-del]').forEach(b => b.onclick = () => removePlant(L[+b.dataset.del])); }});
}
const renamePlant = n => dlg({title: tr('Ganti nama {0}', n), label: tr('Ganti nama'), body: `<div class="fm">${field(tr('Nama'), 'new', n)}</div>`, ok: v => ask('plant', {do: 'nama', name: n, new: v.new})});
const removePlant = n => confirm_(tr('Hapus pabrik'), tr("'{0}' dan semua isian khususnya dihapus. Anda masih bisa mengurungkannya.", n), tr('Hapus'), () => ask('plant', {do: 'hapus', name: n}));
const plantNote = () => !S.plants.length ? '' : S.plant && S.plant !== S.plants[0] ? tr('Yang diubah di sini hanya berlaku di {0}. Baris bertanda khusus sudah berbeda dari {1}; klik kanan untuk mengikutinya lagi.', esc(S.plant), esc(S.plants[0])) : tr('Isian {0} berlaku juga di pabrik lain, kecuali di baris bertanda beda.', esc(S.plants[0]));

function drawTool() {
  const b = (k, i, x, off, name) => DEMO && ['open', 'save', 'import', 'export', 'report'].includes(k) ? '' : `<button class="f" data-t="${k}" title="${esc(x)}" aria-label="${esc(x)}"${off ? ' disabled' : ''}>${ic(i)}<span>${name}</span></button>`, sep = '<i class="sep"></i>', busy = S.job?.aktif, tool = $('#tool'), screens = $('#nav');
  screens.remove(); document.documentElement.dataset.bilah = S.settings.bilah; tool.hidden = !S.open;
  tool.innerHTML = `<div class="cm">${b('new', 'baru', tr('Proyek baru'), false, tr('Baru'))}${b('open', 'buka', tr('Buka proyek (Ctrl+O)'), false, tr('Buka'))}${b('save', 'simpan', tr('Simpan (Ctrl+S)'), !S.open, tr('Simpan'))}${sep}${b('undo', 'urung', S.undo ? tr('Urungkan: {0} (Ctrl+Z)', S.undo) : tr('Urungkan (Ctrl+Z)'), !S.undo, tr('Urungkan'))}${b('redo', 'ulang', S.redo ? tr('Ulangi: {0} (Ctrl+Y)', S.redo) : tr('Ulangi (Ctrl+Y)'), !S.redo, tr('Ulangi'))}${sep}${b('import', 'impor', tr('Impor dari Excel atau CSV'), false, tr('Impor'))}${b('export', 'ekspor', tr('Ekspor ke Excel atau CSV'), !S.open, tr('Ekspor'))}${b('find', 'cari', tr('Cari dan ganti (Ctrl+H)'), !S.open, tr('Cari'))}${b('extract', 'ekstrak', tr('Ekstrak data'), !S.open, tr('Ekstrak'))}${b('report', 'laporan', tr('Buat laporan PDF dan Word'), !S.open, tr('Laporan'))}</div>` + (S.open ? `${sep}<div class="sk${S.plants.length ? ' banyak' : ''}">
    ${plantSelect()}<label><span>${tr('Skenario')}</span><select id="sc">${S.scenarios.map(s => `<option value="${esc(s.name)}"${s.name === ui.sc ? ' selected' : ''}>${'\u2003'.repeat(s.depth)}${esc(own(s.name))}</option>`).join('')}</select></label>` +
    (ui.sc !== BASE ? `<label><span>${tr('Mode')}</span><select id="mode">${opts(MODES(), scn(ui.sc)?.mode)}</select></label>` : '') + (ui.sc !== BASE && scn(ui.sc)?.mode !== 'accounting' ? `<label><span>${tr('Periode')}</span><select id="periode" title="${tr('Tahun demi tahun memilih teknologi tanpa melihat tahun berikutnya. Seluruh periode mempertimbangkan semua tahun sekaligus.')}">${opts(HORIZONS(), scn(ui.sc)?.horizon)}</select></label>` : '') + '</div>' +
    (busy ? `<button id="run" data-t="cancel">${ic('henti')}<span>${tr('Hentikan')}</span></button>` : `<button id="run" data-t="run" title="${tr('Hitung skenario yang datanya berubah (F9)')}">${ic('hitung')}<span>${tr('Hitung')}</span></button>`) : '') + `<span class="kn">${b('help', 'tanya', tr('Bantuan untuk layar ini (F1)'), false, tr('Bantuan'))}</span>`;
  if (S.settings.bilah === 'klasik') $('main').before(screens); else (S.settings.bilah === 'pita' ? tool : $('main')).prepend(screens);
}
$('#tool').onclick = e => { const k = e.target.closest('[data-t]')?.dataset.t; ({new: newProject, open: openDialog, save: () => save(), undo, redo, import: () => $('#file').click(), export: exportDialog, find: findDialog, extract: () => A.extract(), report: () => A.report(), run: () => run(), help: () => help.toggle(), cancel})[k]?.(); };
$('#tool').onchange = e => { if (e.target.id === 'sc') { ui.sc = e.target.value; refresh(); } if (e.target.id === 'pabrik') go('plant', {do: 'pilih', name: e.target.value}); if (e.target.id === 'mode') go('scenario', {do: 'mode', name: ui.sc, mode: e.target.value}); if (e.target.id === 'periode') go('scenario', {do: 'periode', name: ui.sc, horizon: e.target.value}); };

// ---- Panel: buka, tutup, geser, dan pindah (U-04) ------------------------------
const panel = {};
for (const k in PANELS) {
  const s = panel[k] = document.createElement('section'); s.className = 'dock'; s.id = 'p-' + k; s.dataset.p = k; 
  s.innerHTML = '<div class="cap"></div><div class="in"></div>';
}
function drawPanelNames() { const q = panel.model.querySelector('#q'); q.placeholder = tr('Cari cabang (Ctrl+F)'); q.setAttribute('aria-label', tr('Cari cabang')); panel.model.querySelector('#nodes').setAttribute('aria-label', tr('Pohon model'));
  $('#tool').setAttribute('aria-label', tr('Tombol cepat')); $('#putus').textContent = tr('Divo sudah tertutup. Buka lagi lewat "Buka Divo"; pekerjaan terakhir Anda bisa dipulihkan dari halaman awal.');
  for (const [k, n] of Object.entries(PANELS)) { const c = panel[k].querySelector('.cap'), name = tr(n); panel[k].setAttribute('aria-label', name); c.title = tr('Seret untuk memindahkan panel'); c.innerHTML = `<span>${name}</span><button data-pm="${k}" aria-label="${tr('Pindahkan panel {0}', name)}" title="${tr('Pindahkan panel')}">⋯</button><button data-px="${k}" aria-label="${tr('Tutup panel {0}', name)}" title="${tr('Tutup panel')}">×</button>`; } }
panel.model.querySelector('.in').innerHTML = '<div class="bar" id="tb"></div><div class="bar"><input type="search" id="q"></div><div id="nodes" role="tree" tabindex="0"></div>';
const nodes = panel.model.querySelector('#nodes');
const ZONES = ['kiri', 'kanan', 'bawah'];
function drawZones() {
  for (const z of ZONES) {
    const el = $('#' + z), list = (S.open ? P()[z] : z === 'kanan' ? ['bantuan'] : []).filter(k => panel[k] && !P().tutup.includes(k) && (ui.view === 'data' || !['properti', 'grafik'].includes(k) && !(k === 'pesan' && (ui.view === 'dasbor' || ui.view !== 'skenario' && ui.view !== 'hitung' && !M.problems.length))));      // dua panel itu hanya berguna di layar Data
    if ([...el.children].map(c => c.dataset.p).join() !== list.join()) el.replaceChildren(...list.map(k => panel[k]));
    el.style[z === 'bawah' ? 'height' : 'width'] = Math.min(S.settings.ukuran[z], z === 'bawah' ? innerHeight * (innerHeight < 700 ? .3 : .6) : innerWidth * (innerWidth < 1100 ? .23 : .45)) + 'px';
    $(`[data-grip=${z}]`).hidden = !list.length;
  }
  // Tanpa pohon Model pekerjaan tidak bisa dilanjutkan, jadi jalan membukanya selalu terlihat
  const b = $('#pohon'); b.hidden = !S.open || !P().tutup.includes('model'); b.textContent = tr('Model'); b.title = tr('Buka panel Model');
}
const cleanPanels = () => { const p = P(), seen = new Set(); for (const z of ZONES) p[z] = (p[z] || []).filter(k => PANELS[k] && !seen.has(k) && seen.add(k)); for (const k in PANELS) if (!seen.has(k)) { p[k === 'model' ? 'kiri' : ['properti', 'bantuan'].includes(k) ? 'kanan' : 'bawah'].push(k); if (k === 'bantuan') (p.tutup ||= []).push(k); } p.tutup = (p.tutup || []).filter(k => PANELS[k]); };
const savePanels = () => { drawZones(); drawPanels(); set({panel: P()}); };
function togglePanel(k, on) { if (k === 'bantuan') { const u = S.settings.ukuran, shutNow = P().tutup.includes(k); if (shutNow && u.kanan < 340) { ui.narrow = u.kanan; u.kanan = 340; } else if (!shutNow && ui.narrow && u.kanan === 340) { u.kanan = ui.narrow; ui.narrow = 0; } set({ukuran: u}); } const t = P().tutup, off = t.includes(k); if (on === true && !off) return; P().tutup = off ? t.filter(x => x !== k) : [...t, k]; savePanels(); }
function movePanel(k, zone, i = 99) { for (const z of ZONES) P()[z] = P()[z].filter(x => x !== k); P()[zone].splice(i, 0, k); savePanels(); }
function resetPanels() { S.settings.panel = {kiri: ['model'], kanan: ['properti', 'bantuan'], bawah: ['grafik', 'pesan'], tutup: ['bantuan']}; S.settings.ukuran = {kiri: 270, kanan: 260, bawah: 230}; savePanels(); set({ukuran: S.settings.ukuran}); }
document.addEventListener('click', e => {
  const x = e.target.closest('[data-px]')?.dataset.px, m = e.target.closest('[data-pm]');
  if (x) togglePanel(x);
  if (m) { const k = m.dataset.pm, r = m.getBoundingClientRect(); menu([[tr('Pindahkan ke kiri'), () => movePanel(k, 'kiri')], [tr('Pindahkan ke kanan'), () => movePanel(k, 'kanan')], [tr('Pindahkan ke bawah'), () => movePanel(k, 'bawah')], null, [tr('Tutup panel'), () => togglePanel(k)]], r.left, r.bottom); }
});
document.addEventListener('pointerdown', e => {
  const c = e.target.closest('.dock>.cap'), g = e.target.closest('.grip');
  if (g) return gripDrag(e, g.dataset.grip);
  if (!c || e.target.closest('button') || e.button) return;
  const k = c.parentElement.dataset.p, x0 = e.clientX, y0 = e.clientY; let mark = null, spot = null;
  const area = () => { const m = $('main').getBoundingClientRect(), w = Math.min(280, m.width / 4), h = Math.min(230, m.height / 3); return {kiri: [m.left, m.top, w, m.height], kanan: [m.right - w, m.top, w, m.height], bawah: [m.left + w, m.bottom - h, m.width - 2 * w, h]}; };
  const move = m => {
    if (!mark && Math.hypot(m.clientX - x0, m.clientY - y0) < 7) return;
    if (!mark) { mark = document.createElement('div'); mark.id = 'target'; document.body.append(mark); panel[k].classList.add('lift'); }
    const A = area(); spot = null; mark.hidden = true;
    for (const z of ZONES) {
      const real = $('#' + z).getBoundingClientRect(), a = $('#' + z).childElementCount ? [real.left, real.top, real.width, real.height] : A[z];
      if (m.clientX < a[0] || m.clientX > a[0] + a[2] || m.clientY < a[1] || m.clientY > a[1] + a[3]) continue;
      const L = P()[z].filter(p => p !== k && !P().tutup.includes(p)), i = L.filter(p => { const r = panel[p].getBoundingClientRect(); return z === 'bawah' ? m.clientX > r.left + r.width / 2 : m.clientY > r.top + r.height / 2; }).length;
      spot = {z, before: L[i]}; mark.hidden = false;
      const n = L.length + 1, box = z === 'bawah' ? [a[0] + a[2] / n * i, a[1], a[2] / n, a[3]] : [a[0], a[1] + a[3] / n * i, a[2], a[3] / n];
      ['left', 'top', 'width', 'height'].forEach((s, j) => mark.style[s] = box[j] + 'px');
      break;
    }
  };
  const up = () => { removeEventListener('pointermove', move); removeEventListener('pointerup', up); removeEventListener('keydown', esc_, true); mark?.remove(); panel[k].classList.remove('lift'); if (spot) { const L = P()[spot.z].filter(p => p !== k), i = spot.before ? L.indexOf(spot.before) : L.length; movePanel(k, spot.z, i); } };
  const esc_ = q => { if (q.key === 'Escape') { spot = null; up(); } };
  addEventListener('pointermove', move); addEventListener('pointerup', up); addEventListener('keydown', esc_, true);
});
function gripDrag(e, z) {
  e.preventDefault(); const u = S.settings.ukuran, from = u[z], x = e.clientX, y = e.clientY;
  const move = m => { const d = z === 'kiri' ? m.clientX - x : z === 'kanan' ? x - m.clientX : y - m.clientY; u[z] = Math.round(Math.max(120, Math.min(z === 'bawah' ? innerHeight * .6 : innerWidth * .45, from + d))); drawZones(); };
  const up = () => { removeEventListener('pointermove', move); removeEventListener('pointerup', up); set({ukuran: u}); drawPanels(); if (ui.view === 'data' && T) drawTabs(); redrawView(); };
  addEventListener('pointermove', move); addEventListener('pointerup', up);
}
const dark = matchMedia('(prefers-color-scheme:dark)');
function applySettings() {
  const s = S.settings, r = document.documentElement.dataset; locale.desimal = s.desimal;
  r.tema = s.tema === 'sistem' ? (dark.matches ? 'gelap' : 'terang') : s.tema; r.aksen = s.aksen; r.kepadatan = s.kepadatan;
}
dark.onchange = () => S.settings && applySettings();

// ---- Pohon (U-01) --------------------------------------------------------------
const flat = (list = S.tree || [], d = 0, up = null, out = []) => { for (const x of list) { out.push({...x, d, up}); if (x.c) flat(x.c, d + 1, x.k, out); } return out; };
const node = k => flat().find(x => x.k === k);
// Cabang bertanda `tutup` tertutup sejak awal; "+kunci" berarti pengguna sudah membukanya
const closed = x => S.settings.tertutup.includes(x.k) || !!x.tutup && !S.settings.tertutup.includes('+' + x.k);
const twistNode = k => { const x = node(k), rest = S.settings.tertutup.filter(c => c !== k && c !== '+' + k); set({tertutup: !closed(x) ? [...rest, k] : x.tutup ? [...rest, '+' + k] : rest}).then(drawTree); };
const visible = () => { const q = ui.q.trim().toLowerCase(), hit = x => x.n.toLowerCase().includes(q) || (x.c || []).some(hit), out = []; const walk = (L, d) => { for (const x of L) { if (q && !hit(x)) continue; const open = x.c?.length && (q || !closed(x)); out.push({...x, d, open}); if (open) walk(x.c, d + 1); } }; walk(S.tree || [], 0); return out; };
function drawTree() {
  if (!S.open) return;
  const bad = {}; for (const p of M.problems) if (p.level === 'salah' && p.addr) bad[`objek:${p.addr[0]}/${p.addr[1]}`] = p.text;
  const b = (k, i, t) => `<button class="f" data-tb="${k}" title="${t}" aria-label="${t}">${ic(i)}</button>`;
  panel.model.querySelector('#tb').innerHTML = `<button class="f" data-tb="add" title="${tr('Tambah cabang')}">${ic('tambah')}${tr('Tambah')}</button>` + b('copy', 'salin', tr('Salin cabang (Ctrl+D)')) + b('name', 'nama', tr('Ganti nama (F2)')) + b('del', 'hapus', tr('Hapus cabang (Delete)')) + b('up', 'naik', tr('Naikkan urutan')) + b('down', 'turun', tr('Turunkan urutan'));
  const was = nodes.querySelector('#ren'), typed = was?.value; if (was) was.onblur = null;      // digambar ulang saat nama sedang diketik: ketikannya dibawa
  const L = visible(), el = nodes, y = el.scrollTop;                // panelnya bisa sedang ditutup, jadi tidak dicari di dokumen
  el.innerHTML = L.map(x => `<div class="nd${x.k === ui.node ? ' on' : ''}${x.open ? ' open' : ''}" role="treeitem" aria-level="${x.d + 1}" aria-selected="${x.k === ui.node}"${x.c?.length ? ` aria-expanded="${!!x.open}"` : ''} data-n="${esc(x.k)}" draggable="${ui.edit !== x.k && /^(objek|proses|kelompok):/.test(x.k)}" style="padding-left:${4 + x.d * 15}px" title="${esc(bad[x.k] || x.n)}">${x.c?.length ? `<button class="tw" tabindex="-1" data-tw aria-label="${tr('Buka atau tutup')}">${twist}</button>` : '<i class="tw"></i>'}${ic(x.i)}${ui.edit === x.k ? `<input type="text" id="ren" value="${esc(x.n)}" aria-label="${tr('Nama cabang')}">` : `<span>${esc(x.n)}</span>${bad[x.k] ? `<b aria-label="${tr('Bermasalah')}">!</b>` : ''}`}</div>`).join('') || `<p class="empty">${tr('Tidak ada cabang yang cocok.')}</p>`;
  el.scrollTop = y;
  const r = nodes.querySelector('#ren');
  if (r) {
    r.focus(); if (was) r.value = typed; else r.select(); let done = false; const k = ui.edit;
    const end = ok => { if (done) return; done = true; const v = r.value.trim(), old = node(k)?.n; ui.edit = null; if (ok && v && v !== old) go('branch', {do: 'rename', key: k, name: v}, d => { ui.node = d.key; }).finally(() => nodes.focus()); else { drawTree(); nodes.focus(); } };
    r.onkeydown = e => { e.stopPropagation(); if (e.key === 'Enter') end(true); if (e.key === 'Escape') end(false); }; r.onblur = () => end(true);
  }
}
const pickNode = (k, tab = '') => { if (ui.edit) return; ui.node = k; ui.tab = tab; if (ui.view !== 'data') ui.view = 'data'; refresh(); };
const reveal = k => { const up = []; for (let x = node(k); x?.up; x = node(x.up)) up.push(x.up); const shutOnes = S.settings.tertutup.filter(c => !up.includes(c)); for (const u of up) if (node(u)?.tutup && !shutOnes.includes('+' + u)) shutOnes.push('+' + u); if (shutOnes.join() !== S.settings.tertutup.join()) set({tertutup: shutOnes}); };
const kindOf = k => k.split(':')[0];
function sectionOf(k) { for (let x = node(k); x; x = node(x.up)) if (x.k.startsWith('bagian:')) return x.k.slice(7); return ''; }
const folderOf = k => { for (let x = node(k); x; x = node(x.up)) if (kindOf(x.k) === 'kelompok') return x.k.split('/').slice(1).join('/'); return ''; };
const processOf = k => { for (let x = node(k); x; x = node(x.up)) if (kindOf(x.k) === 'proses') return x.k.slice(7); return ''; };
const isTech = k => k.startsWith('objek:Teknologi/'), isSeller = k => k.startsWith('objek:Pemasok/'), FLOWS = ['produk', 'energi', 'bahan', 'antara'];
const flowOf = k => { for (let x = node(k); x; x = node(x.up)) { if (/^(beli|pasok):/.test(x.k)) return x.k.slice(x.k.indexOf(':') + 1); if (x.k.startsWith('objek:Aliran/')) return x.k.slice(13); } return ''; };
// Apakah cabang ini mengikuti rencana pengguna di skenario yang sedang dibuka
const planned = k => { const m = scn(ui.sc)?.mode; return m === 'accounting' || m === (sectionOf(k) === 'energi' ? 'optimasi permintaan' : 'optimasi pasokan'); };
const movable = k => /^(objek|proses|kelompok):/.test(k);
function addHere(k = ui.node) {
  const s = sectionOf(k);
  if (s === 'energi' && flowOf(k)) return addSupplier();
  if (FLOWS.includes(s)) return addFlow(s);
  if (s === 'Proses') return addTech();
  if (s === 'Batas') return addLimit();
  if (s === 'Asumsi') return addSimple('Asumsi');
  if (k === 'acuan' || k === 'uang') return addRow();
  return null;
}
function branchMenu(k) {
  const m = movable(k), x = node(k), can = isTech(k) || /^(proses|pasok):/.test(k), here = x && sectionOf(k) === 'energi';
  return [[tr('Salin cabang'), () => copyBranch(k), 'Ctrl+D', {off: !/^(objek|proses):/.test(k)}], [tr('Ganti nama'), () => { ui.edit = k; drawTree(); }, 'F2', {off: !m && k !== 'proyek'}], [tr('Naikkan urutan'), () => shift(k, -1), '', {off: !m}], [tr('Turunkan urutan'), () => shift(k, 1), '', {off: !m}], [tr('Pindahkan ke…'), () => moveDialog(k), '', {off: kindOf(k) !== 'objek' || isSeller(k)}], ...(x && can ? [[here ? tr('Pindahkan ke modul Permintaan') : tr('Pindahkan ke modul Pasokan'), () => go('branch', {do: 'switch', key: k, to: here ? 'permintaan' : 'pasokan'}, d => { ui.node = d.key; queueMicrotask(() => reveal(d.key)); })]] : []), [tr('Hapus cabang'), () => removeBranch(k), 'Del', {off: !m}]].map(i => x ? i : [i[0], i[1], i[2], {off: true}]);
}
const copyBranch = k => go('branch', {do: 'copy', key: k}, d => { ui.node = d.key; });
const removeBranch = k => { const L = flat(), i = L.findIndex(x => x.k === k), x = L[i]; if (!movable(k)) return; const inside = L.filter(y => { for (let z = y; z?.up; z = node(z.up)) if (z.up === k) return true; return false; }).length;
  const doit = () => go('branch', {do: 'delete', key: k}, d => { ui.node = x.up || 'proyek'; const extra = (d.said || []).join(' '); say(tr("'{0}' dihapus. {1}", x.n, extra), false, [tr('Urungkan'), undo]); });
  return inside && kindOf(k) === 'proses' ? confirm_(tr('Hapus proses'), tr("'{0}' berisi {1} teknologi. Semuanya ikut terhapus beserta datanya. Anda masih bisa mengurungkannya.", x.n, inside), tr('Hapus'), doit) : doit(); };
function shift(k, by) { const x = node(k), L = flat().filter(y => y.up === x?.up && kindOf(y.k) === kindOf(k)), t = L[L.findIndex(y => y.k === k) + by]; if (t) go('branch', {do: 'move', key: k, target: t.k, where: by < 0 ? 'sebelum' : 'sesudah'}); }
function moveDialog(k) {
  const s = sectionOf(k), flow = FLOWS, ok = isTech(k) ? flat().filter(x => kindOf(x.k) === 'proses' || x.k === 'bagian:energi') : flat().filter(x => (kindOf(x.k) === 'bagian' && (flow.includes(s) ? flow.includes(x.k.slice(7)) : x.k.slice(7) === s)) || (kindOf(x.k) === 'kelompok' && (flow.includes(s) ? flow.includes(sectionOf(x.k)) : sectionOf(x.k) === s)));
  dlg({title: tr('Pindahkan {0}', node(k).n), body: `<div class="fm">${choose(tr('Tujuan'), 'to', ok.map(x => [x.k, (x.d > 1 ? '\u2003' : '') + x.n]))}</div>`, label: tr('Pindahkan'), ok: v => ask('branch', {do: 'move', key: k, target: v.to})});
}
let drag = null;
panel.model.querySelector('#q').oninput = e => { ui.q = e.target.value; drawTree(); };
panel.model.querySelector('#tb').onclick = e => { const b = e.target.closest('[data-tb]'); if (!b) return; const k = b.dataset.tb, r = b.getBoundingClientRect(); if (k === 'add') { const here = addHere; const s = sectionOf(ui.node); menu([...(s && s !== 'Proses' ? [[tr('Tambah di sini'), () => here()], null] : []), ...MENUS.Model().slice(0, 10)], r.left, r.bottom); }
  else ({copy: () => /^(objek|proses):/.test(ui.node) ? copyBranch(ui.node) : say(tr('Pilih dulu objek atau proses yang akan disalin.')), name: () => { if (movable(ui.node) || ui.node === 'proyek') { ui.edit = ui.node; drawTree(); } else say(tr('Nama bagian ini tetap.')); }, del: () => movable(ui.node) ? removeBranch(ui.node) : say(tr('Bagian ini tidak bisa dihapus.')), up: () => shift(ui.node, -1), down: () => shift(ui.node, 1)})[k](); };
nodes.onclick = e => { const n = e.target.closest('[data-n]'); if (!n || e.target.id === 'ren') return; e.target.closest('[data-tw]') ? twistNode(n.dataset.n) : (pickNode(n.dataset.n), nodes.focus()); };
nodes.ondblclick = e => { const k = e.target.closest('[data-n]')?.dataset.n; if (k && e.target.id !== 'ren') { if (movable(k) && !node(k).c) { ui.edit = k; drawTree(); } else if (node(k)?.c?.length && !e.target.closest('[data-tw]')) twistNode(k); } };
nodes.oncontextmenu = e => { const k = e.target.closest('[data-n]')?.dataset.n; if (!k) return; e.preventDefault(); ui.node = k; ui.view = 'data'; ui.tab = ''; refresh(); const s = sectionOf(k), add = addable(k); menu([...add, ...(add.length ? [null] : []), ...branchMenu(k)], e.clientX, e.clientY); };
function addable(k) { const s = sectionOf(k), out = []; if (s === 'energi') out.push([tr('Tambah pemasok…'), () => addSupplier()], [tr('Tambah energi…'), () => addFlow('energi')]); else if (s) out.push([s === 'Proses' ? tr('Tambah teknologi…') : tr('Tambah…'), () => addHere(k)]); if (s === 'Proses') out.push([tr('Tambah proses…'), () => addSimple('Proses')]); else if (s) out.push([tr('Tambah kelompok…'), addFolder]); if (k === 'acuan' || k === 'uang') out.push([tr('Tambah baris…'), addRow]); return out; }
nodes.onkeydown = e => {
  if (ui.edit) return; const L = visible(), i = L.findIndex(x => x.k === ui.node), x = L[i], to = k => { e.preventDefault(); if (k) { pickNode(k); $(`[data-n="${CSS.escape(k)}"]`)?.scrollIntoView({block: 'nearest'}); } };
  if (e.key === 'ArrowDown') to(L[i + 1]?.k); else if (e.key === 'ArrowUp') to(L[i - 1]?.k); else if (e.key === 'ArrowRight' && x) x.c?.length && !x.open ? twistNode(x.k) : to(L[i + 1]?.k); else if (e.key === 'ArrowLeft' && x) x.open ? twistNode(x.k) : to(node(x.k)?.up);
  else if (e.key === 'F2') { e.preventDefault(); if (movable(ui.node) || ui.node === 'proyek') { ui.edit = ui.node; drawTree(); } } else if (e.key === 'Delete') removeBranch(ui.node); else if (e.ctrlKey && e.key.toLowerCase() === 'd') { e.preventDefault(); if (/^(objek|proses):/.test(ui.node)) copyBranch(ui.node); } else if (e.key === 'Enter') { e.preventDefault(); gridEl()?.focus(); }
};
nodes.ondragstart = e => { const n = e.target.closest?.('[data-n]'); if (!n) return; drag = n.dataset.n; e.dataTransfer.setData('text/plain', node(drag).n); e.dataTransfer.effectAllowed = 'move'; };
const dropSpot = e => { const n = e.target.closest?.('[data-n]'); if (!n || !drag || n.dataset.n === drag) return null; const r = n.getBoundingClientRect(), y = (e.clientY - r.top) / r.height, k = n.dataset.n, t = kindOf(k), d = kindOf(drag), flow = FLOWS, from = sectionOf(drag), to = sectionOf(k), half = {n, k, w: y < .5 ? 'sebelum' : 'sesudah'};
  if (isSeller(drag)) return isSeller(k) && flowOf(k) === flowOf(drag) ? half : null;
  if (isTech(drag) && to === 'energi') return isTech(k) ? half : t === 'bagian' || t === 'pasok' || k.startsWith('objek:Aliran/') ? {n, k, w: 'dalam'} : null;
  if (isTech(drag) && from === 'energi') return to !== 'Proses' || t === 'bagian' ? null : isTech(k) ? half : {n, k, w: 'dalam'};
  if (to === 'energi' && !isTech(drag) && (isTech(k) || isSeller(k) || t === 'beli' || t === 'pasok')) return null;
  if (from !== to && !(d === 'objek' && flow.includes(from) && flow.includes(to))) return null;
  if (t === 'bagian') return {n, k, w: 'dalam'}; if (t === 'objek' || t === d) return {n, k, w: y < .5 ? 'sebelum' : 'sesudah'}; return ['proses', 'kelompok'].includes(t) ? {n, k, w: 'dalam'} : null; };
const unmark = () => $$('.nd.sebelum,.nd.sesudah,.nd.dalam').forEach(x => x.classList.remove('sebelum', 'sesudah', 'dalam'));
nodes.ondragover = e => { unmark(); const s = dropSpot(e); if (s) { e.preventDefault(); s.n.classList.add(s.w); } };
nodes.ondragleave = unmark; nodes.ondragend = () => { drag = null; unmark(); };
nodes.ondrop = e => { const s = dropSpot(e), k = drag; e.preventDefault(); unmark(); drag = null; if (s) go('branch', {do: 'move', key: k, target: s.k, where: s.w}, () => { ui.node = k; }); };

// ---- Menambah objek ------------------------------------------------------------
const ask = async (name, args, then) => { const d = await api(name, args); then?.(d); take(d); await refresh(); return d; };      // galat muncul di dialog
const made = tab => d => { ui.toGrid = true; ui.node = d.key; ui.view = 'data'; ui.tab = tab || ''; queueMicrotask(() => reveal(d.key)); };
async function addFlow(kind) {
  const o = (await api('options', {key: ui.node})), word = {produk: tr('produk'), energi: tr('energi'), bahan: tr('bahan'), antara: tr('produk antara')}[kind], group = sectionOf(ui.node) === kind ? folderOf(ui.node) : '';
  dlg({title: tr('Tambah {0}', word), label: tr('Tambah'), body: `<div class="fm">${field(tr('Nama'), 'name')}${kind === 'energi' ? choose(tr('Bahan bakar acuan'), 'fuel', [['', tr('(tidak ada, misalnya listrik)')], ...o.fuels]) + `<small>${tr('Nilai kalor dan faktor emisi terisi dari sini. Anda tetap bisa menggantinya.')}</small>` : ''}${field(tr('Satuan'), 'unit', kind === 'energi' ? 'TJ' : 'kt')}<small>${tr('Satuan untuk hasil. Data boleh diisi dalam satuan lain, misalnya {0}.', kind === 'energi' ? tr('GJ, MWh, atau ton') : tr('ton'))}</small></div>`,
    ready: f => { const s = f.elements.fuel; if (s) s.onchange = () => { if (!f.elements.name.value && s.value) f.elements.name.value = s.value; }; },
    ok: v => ask('branch', {do: 'add', what: 'Aliran', kind, group, ...v}, made())});
}
async function addTech() {
  const o = await api('options', {key: ui.node}), outs = o.flows.filter(f => f.kind !== 'bahan').sort((a, b) => ['produk', 'antara', 'energi'].indexOf(a.kind) - ['produk', 'antara', 'energi'].indexOf(b.kind));
  if (!outs.length) return dlg({title: tr('Tambah teknologi'), body: `<p>${tr('Teknologi selalu menghasilkan sesuatu, jadi produknya perlu ada lebih dulu.')}</p>`, label: tr('Tambah produk'), ok: () => { setTimeout(() => addFlow('produk')); }});
  dlg({title: tr('Tambah teknologi'), label: tr('Tambah'), body: `<div class="fm">${field(tr('Nama'), 'name')}${field(tr('Proses'), 'process', processOf(ui.node) || o.processes[0] || '', 'list="pr"')}<datalist id="pr">${o.processes.map(p => `<option value="${esc(p)}">`).join('')}</datalist><small>${tr('Pilih proses yang ada, atau ketik nama baru.')}</small>${choose(tr('Produk utama'), 'output', outs.map(f => [f.name, `${f.name} (${f.unit})`]))}<small>${tr('Semua angka per satuan mengacu ke produk ini.')}</small>${field(tr('Satuan kapasitas'), 'capacity_unit')}<small>${tr('Boleh kosong: satuan produk per tahun. Untuk pembangkit isi MW.')}</small></div>`, ok: v => ask('branch', {do: 'add', what: 'Teknologi', ...v}, made())});
}
// Tambah pemasok (T10): bentuknya dipilih dulu, lalu isian yang menentukan. Sisanya diisi di tabel
async function addSupplier() {
  const o = await api('options', {key: ui.node}), here = flowOf(ui.node), energy = o.flows.filter(f => f.kind === 'energi').map(f => f.name), goods = o.flows.filter(f => f.kind === 'bahan').map(f => f.name);
  if (!energy.length) return dlg({title: tr('Tambah pemasok'), body: `<p>${tr('Pemasok selalu memasok sesuatu, misalnya listrik atau uap, jadi energinya perlu ada lebih dulu.')}</p>`, label: tr('Tambah energi'), ok: () => { setTimeout(() => addFlow('energi')); }});
  const power = f => /wh$/i.test(o.flows.find(x => x.name === f)?.unit || '') || /listrik|electric|power/i.test(f), first = here || energy.find(power) || energy[0], maker = k => ['captive', 'boiler', 'pompa', 'plts'].includes(k), money = tr(o.money).replace(/^\S+ (?=\S+$)/, '');
  const only = (small, ...x) => x.join('') + (small ? `<small>${small}</small>` : '');
  const inner = (k, flow) => { const u = o.flows.find(x => x.name === flow)?.unit || '', per = `${money}/${power(flow) ? 'MWh' : u}`, fuels = energy.filter(f => f !== flow);
    if (k === 'jaringan') return field(tr('Harga'), 'price') + field(tr('Satuan harga'), 'unit', per) + `<small>${tr('Biaya beban, batas daya, dan faktor emisinya diisi di tabel sesudah ini.')}</small>`;
    if (!maker(k)) return field(tr('Nama'), 'name') + field(tr('Harga'), 'price') + field(tr('Satuan harga'), 'unit', per) + (k === 'kontrak' ? choose(tr('Listrik terbarukan'), 'green', [['', tr('tidak')], ['1', tr('ya')]]) + `<small>${tr('Bila ya, faktor emisi berbasis pasarnya ditulis nol. Berbasis lokasi tetap mengikuti jaringan.')}</small>` : '') + (k === 'rec' ? `<small>${tr('Paling banyak sebesar listrik yang dibeli. Batas volumenya diisi di tabel.')}</small>` : `<small>${tr('Volume, masa kontrak, dan faktor emisinya diisi di tabel sesudah ini.')}</small>`);
    const unit = field(tr('Satuan kapasitas'), 'scale', 'MW');
    if (k === 'plts') return field(tr('Nama'), 'name', 'PLTS atap') + unit + field(tr('Faktor kapasitas (%)'), 'factor') + `<small>${tr('Produksi setahun dibagi produksi bila berjalan penuh 8.760 jam.')}</small>` + field(tr('Kapasitas maksimum'), 'most') + `<small>${tr('Boleh kosong. Bila yang diketahui luas atap, isi luas tersedia dan kebutuhan luas di tabel.')}</small>` + field(tr('Pangsa pasokan maksimum (%)'), 'share') + `<small>${tr('Bagian listrik yang bisa diserap siang hari. Kosong berarti tidak dibatasi.')}</small>`;
    return field(tr('Nama'), 'name') + (fuels.length ? choose(k === 'pompa' ? tr('Listrik dari') : tr('Bahan bakar'), 'fuel', fuels, k === 'pompa' ? fuels.find(power) : fuels.find(f => !power(f))) : `<span>${tr('Bahan bakar')}</span><span class="mute">${tr('Belum ada energi lain. Tambahkan dulu energinya.')}</span>`) + field(tr('Efisiensi (%)'), 'efficiency') + `<small>${k === 'pompa' ? tr('COP 3 ditulis 300.') : tr('Energi yang dihasilkan dibagi energi yang dipakai.')}</small>` + unit + `<small>${tr('Investasi, umur, dan stok awal diisi di tabel sesudah ini.')}</small>`; };
  const kinds = Object.entries(o.offers), start = power(first) ? (o.bought.includes(first) ? 'kontrak' : 'jaringan') : 'boiler';
  dlg({title: tr('Tambah pemasok'), label: tr('Tambah'), body: `<div class="fm">${choose(tr('Yang dipasok'), 'flow', [...energy, ...goods], first)}${choose(tr('Bentuk'), 'what', kinds.map(([k, v]) => [k, v[0]]), start)}<small id="arti">${esc(o.offers[start][1])}</small></div><div class="fm" id="pas" style="margin-top:7px">${inner(start, first)}</div>`,
    ready: f => { const again = () => { const k = f.elements.what.value, was = f.elements.name?.value; f.querySelector('#arti').textContent = o.offers[k][1]; f.querySelector('#pas').innerHTML = inner(k, f.elements.flow.value); if (was && was !== 'PLTS atap' && f.elements.name) f.elements.name.value = was; }; f.elements.what.onchange = f.elements.flow.onchange = again; },
    ok: v => ask('branch', {do: 'offer', process: tr('Pasokan {0}', v.flow), note: v.green ? tr('Listrik terbarukan') : '', ...v}, made('*'))});
}
const addSimple = kind => dlg({title: kind === 'Proses' ? tr('Tambah proses') : tr('Tambah asumsi'), label: tr('Tambah'), body: `<div class="fm">${field(tr('Nama'), 'name')}${kind === 'Asumsi' ? field(tr('Satuan'), 'unit') + `<small>${tr('Asumsi dipakai banyak data lewat rumus, misalnya =[Harga gas] * 1.1')}</small>` : ''}</div>`, ok: v => ask('branch', {do: 'add', what: kind, group: kind === 'Asumsi' && sectionOf(ui.node) === 'Asumsi' ? folderOf(ui.node) : '', ...v}, made())});
async function addFolder() {
  const o = await api('options', {key: ui.node}), list = Object.entries(o.sections).filter(([k]) => k !== 'Proses'), s = sectionOf(ui.node);
  dlg({title: tr('Tambah kelompok'), label: tr('Tambah'), body: `<p>${tr('Kelompok merapikan pohon dan tidak memengaruhi perhitungan. Seret cabang ke dalamnya.')}</p><div class="fm">${field(tr('Nama'), 'name')}${choose(tr('Di bagian'), 'section', list, s)}</div>`, ok: v => ask('branch', {do: 'add', what: 'kelompok', ...v}, made())});
}
async function addLimit() {
  const o = await api('options', {key: ui.node}), group = sectionOf(ui.node) === 'Batas' ? folderOf(ui.node) : '';
  const inner = t => { const x = o.limits[t], n = x.needs; return `<small>${esc(x.help)}</small>${n.includes('aliran') ? choose(t === 'pangsa campuran' ? tr('Bahan bakar') : tr('Aliran'), 'flow', o.flows.map(f => f.name)) : ''}${t === 'retrofit' ? choose(tr('Dari'), 'a', o.techs) + choose(tr('Menjadi'), 'b', o.techs) : t === 'pangsa campuran' ? choose(tr('Teknologi'), 'a', o.techs.filter(k => o.mixes[k].length)) + choose(tr('Campuran'), 'mix', [...new Set(Object.values(o.mixes).flat())]) : n.includes('teknologi') ? many(tr('Teknologi'), 'techs', [...o.techs, ...(t === 'pangsa teknologi' ? ['(beli)'] : [])]) : ''}${['emisi', 'anggaran karbon'].includes(t) ? many(tr('Hanya proses'), 'processes', o.processes) + `<small>${tr('Tanpa pilihan berarti seluruh model.')}</small>` : ''}`; };
  dlg({title: tr('Tambah batas'), label: tr('Tambah'), body: `<div class="fm">${field(tr('Nama'), 'name')}${choose(tr('Jenis'), 'type', Object.keys(o.limits).map(k => [k, cap(tr(k))]), 'emisi')}</div><div class="fm" id="lim" style="margin-top:7px">${inner('emisi')}</div><p class="mute" style="margin-top:10px">${tr('Isi angka minimum atau maksimumnya di tabel setelah ini.')}</p>`,
    ready: f => { f.elements.type.onchange = e => f.querySelector('#lim').innerHTML = inner(e.target.value); },
    ok: v => ask('branch', {do: 'add', what: 'Batas', group, name: v.name, type: v.type, flow: v.flow || '', mix: v.mix || '', processes: v.processes || [], techs: v.techs || [v.a, v.b].filter(Boolean)}, made())});
}
const fuelSet = name => confirm_(name === 'esdm' ? tr('Pakai set Indonesia (ESDM)') : tr('Pakai set IPCC 2006'), tr('Angka bawaan diganti dengan set ini, termasuk bahan bakar senama yang dipakai aliran, jadi hasil bisa berubah. Angka yang Anda ubah atau buat sendiri tetap. Tindakan ini bisa diurungkan.'), tr('Pakai'), () => ask('fuel_set', {name}));
function fuelBlend() {
  const names = T.table.rows.map(r => r.name), solar = names.filter(n => /solar|gas oil|diesel oil/i.test(n) && !/blend|biosolar/i.test(n));
  dlg({title: tr('Campuran biodiesel'), label: tr('Tambah'), body: `<div class="fm">${field(tr('Biodiesel dalam campuran (% volume)'), 'percent', '40')}${choose(tr('Solar dasar'), 'base', (solar.length ? solar : names).map(n => [n, n]), names.includes('Solar CN 48') ? 'Solar CN 48' : solar[0])}<small>${tr('CO2 fosil dan biogenik dibagi menurut porsi energi. Hasilnya masuk ke daftar bahan bakar proyek ini.')}</small></div>`, ok: v => ask('fuel_blend', v)});
}
async function addRow() {
  const k = ui.node;
  if (k === 'acuan' || k === 'uang') return dlg({title: k === 'uang' ? tr('Tambah mata uang') : tr('Tambah bahan bakar'), label: tr('Tambah'), body: `<div class="fm">${field(k === 'uang' ? tr('Kode') : tr('Nama'), 'name', '', k === 'uang' ? `placeholder="${tr('misalnya EUR')}"` : '')}</div>`, ok: v => ask('branch', {do: 'row', key: k, name: v.name})});
  const o = await api('options', {key: k}), tech = k.split('/').slice(1).join('/'), rank = ['energi', 'bahan', 'antara', 'produk'], flows = [...o.flows].sort((a, b) => rank.indexOf(a.kind) - rank.indexOf(b.kind)).map(f => f.name), other = o.techs.filter(t => t !== tech), energy = o.flows.filter(f => f.kind === 'energi').map(f => f.name), mix = o.mixes[tech] || [];
  const kinds = {pemakaian: [tr('Pemakaian energi atau bahan'), () => choose(tr('Energi atau bahan'), 'item', flows)], hasil: [tr('Hasil samping'), () => choose(tr('Hasil'), 'item', flows.filter(f => f !== o.output))],
    'kebutuhan campuran': [tr('Campuran bahan bakar'), () => field(tr('Nama campuran'), 'item', mix.length ? '' : tr('panas')) + many(tr('Boleh diisi oleh'), 'options', energy) + `<small>${tr('Kebutuhan panas yang boleh dipenuhi beberapa bahan bakar. Porsinya dicari solver, atau Anda isi pada mode accounting.')}</small>`],
    ...(mix.length ? {'pilihan campuran': [tr('Bahan bakar lain dalam campuran'), () => choose(tr('Campuran'), 'item', mix) + choose(tr('Bahan bakar'), 'sub', energy)]} : {}),
    efisiensi: [tr('Efisiensi, sebagai ganti pemakaian'), () => choose(tr('Energi'), 'item', energy) + `<small>${tr('Isi berapa persen energi yang menjadi produk, misalnya 90 untuk ketel uap. Pemakaiannya dihitung sendiri. Hanya untuk teknologi yang produknya bersatuan energi.')}</small>`],
    'kapasitas awal': [tr('Kapasitas yang sudah ada'), () => field(tr('Tahun pasang'), 'item', o.base - 10) + `<small>${tr('Satu baris untuk setiap tahun pemasangan, supaya umurnya dihitung benar.')}</small>`], 'porsi bahan baku': [tr('Bagian yang tidak dibakar'), () => choose(tr('Energi'), 'item', energy)],
    ...(o.co2e ? {'gas proses': [tr('Gas proses (CH4, N2O, PFC, HFC, SF6)'), () => choose(tr('Gas'), 'item', o.gases) + `<small>${tr('Massa gas per satuan produk. CO2 proses diisi di barisnya sendiri.')}</small>`],
      ...(o.burned.length ? {'faktor CH4 pembakaran': [tr('Faktor CH4 khusus teknologi ini'), () => choose(tr('Energi'), 'item', o.burned)], 'faktor N2O pembakaran': [tr('Faktor N2O khusus teknologi ini'), () => choose(tr('Energi'), 'item', o.burned)]} : {})} : {}),
    ...(other.length ? {'biaya retrofit': [tr('Retrofit dari teknologi lain'), () => choose(tr('Teknologi asal'), 'item', other)], ...(ui.sc === BASE || planned(k) ? {'rencana retrofit': [tr('Rencana retrofit (accounting)'), () => choose(tr('Teknologi asal'), 'item', other)]} : {})} : {})};
  dlg({title: tr('Tambah data {0}', tech), label: tr('Tambah'), body: `<div class="fm">${choose(tr('Yang ditambah'), 'var', Object.entries(kinds).map(([a, b]) => [a, b[0]]))}</div><div class="fm" id="row" style="margin-top:7px">${kinds.pemakaian[1]()}</div>`,
    ready: f => { f.elements.var.onchange = e => f.querySelector('#row').innerHTML = kinds[e.target.value][1](); },
    ok: v => ask('add_item', {branch: k, scenario: ui.sc, var: v.var, item: v.item, sub: v.sub || '', options: v.options || []}, d => { ui.tab = 'Semua'; ui.want = [d.row, 'nilai']; ui.toGrid = true; })});
}

// ---- Tabel data -----------------------------------------------------------------
const grid = new Grid({
  edit: async (changes, label = '') => { try { await ask('edit', {branch: ui.node, scenario: ui.sc, changes, label}); if ($('#toast').className === 'salah') $('#toast').hidden = true; } catch (e) { fail(e); drawTree(); if (e.data?.at && changes.length === 1) grid.back(changes[0], e.data.at); } },
  typing: (i, row, col) => { helper?.close(); helper = i && T.table.kind === 'data' && row.form === 'deret' && col.k === 'nilai' ? suggest(i, {names: () => namesOf(row.id), help: n => help.rumus(n)}) : null; },
  select: () => { drawFx(); drawCellInfo(); chartSoon(); },
  menu: e => menu(gridMenu(), e.clientX, e.clientY),
  pick: (td, list, now, done) => { const r = td.getBoundingClientRect(); menu(list.map(w => [cap(tr(w)), () => done(w), '', {tick: w === now}]), r.left, r.bottom); },
  say: (t, base) => say(t, false, base ? [tr('Buka Data dasar'), () => { ui.sc = BASE; refresh(); }] : null)});
const gridEl = () => $('#grid');
let helper = null, known = {};
const namesOf = async id => { const k = [ui.sc, id, S.rev, bhs.kode].join('|'); if (known.k !== k) known = {k, n: api('fx_names', {scenario: ui.sc, id}).then(d => d.nama)}; return known.n; };
const cellNow = () => { const r = grid.rows[grid.sel.r]; return T?.table.kind === 'data' && r ? r : null; }, formulaNow = () => { const r = cellNow(), v = r?.c.nilai?.[0]; return typeof v === 'string' && v.startsWith('=') ? v : ''; };
const canFx = () => { const r = cellNow(), c = r && grid.cols.findIndex(x => x.k === 'nilai'); return !!r && r.form === 'deret' && !r.calc && c >= 0 && !grid.locked(grid.sel.r, c); };
function openFx() {
  if (!canFx()) return say(tr('Rumus dipakai untuk data yang punya nilai per tahun. Pilih dulu barisnya.'));
  const r = cellNow(), typed = grid.ed ? grid.ed.value : null, v = r.c.nilai[0]; grid.close();
  picker({dlg, scenario: ui.sc, id: r.id, text: typed ?? (typeof v === 'number' ? '' : formulaNow()), help: n => help.rumus(n), done: async text => { await ask('edit', {branch: ui.node, scenario: ui.sc, changes: [{id: r.id, col: 'nilai', v: text}], label: ''}); ui.toGrid = true; }}).catch(fail);
}
// F1 di sel yang berisi fungsi membuka halaman fungsi itu (T6-9)
function helpHere() {
  const i = document.activeElement, typing = i?.matches?.('#ed,#fxi') ? i : null, at = typing && functionAt(typing.value, typing.selectionStart), f = at?.f || functionAt(typing ? typing.value : ui.view === 'data' && S.open ? formulaNow() : '');
  f ? help.rumus(f.n) : help.toggle();
}
async function excelDialog() {
  const {tautan: L} = await api('excel_links'), when = t => t ? new Date(t).toLocaleString(bhs.kode === 'en' ? 'en-GB' : 'id-ID', {dateStyle: 'medium', timeStyle: 'short'}) : tr('belum pernah');
  const rows = R => `<table class="list"><thead><tr><th>${tr('Berkas')}</th><th>${tr('Rentang')}</th><th>${tr('Dibaca')}</th><th>${tr('Dipakai di')}</th></tr></thead><tbody>${L.map(x => { const y = R?.find(y => y.berkas === x.berkas && y.rentang === x.rentang); return `<tr><td>${esc(x.berkas)}</td><td>${esc(x.rentang)}</td><td>${y?.pesan ? `<span class="salah">${esc(y.pesan)}</span>` : esc(when(y?.waktu ?? x.waktu))}</td><td>${esc(x.dipakai)}${x.lagi ? ` ${tr('dan {0} lagi', x.lagi)}` : ''}</td></tr>`; }).join('')}</tbody></table>`;
  dlg({title: tr('Perbarui dari Excel'), wide: true, label: tr('Baca ulang'), body: L.length ? `<p>${tr('Proyek menyimpan salinan angka dari berkas ini. Baca ulang bila berkasnya sudah berubah.')}</p><div class="tautan">${rows()}</div>` : `<p>${tr('Belum ada rumus yang membaca Excel. Contohnya: {0}', '<code>Excel(data.xlsx, Sheet1!B2)</code>')}</p>`,
    ok: L.length ? async (v, f) => { let got; await ask('excel_refresh', {}, d => got = d.hasil); if (got.some(x => x.pesan)) { f.querySelector('.tautan').innerHTML = rows(got); return false; } say(tr('{0} tautan Excel diperbarui.', got.length)); } : undefined});
}
function gridMenu() {
  const L = grid.picked(), items = L.filter(r => r.item);
  return [[tr('Ubah'), () => grid.edit(), 'F2'], [tr('Kosongkan'), () => grid.clear(), 'Del'], null, [tr('Isi ke kanan'), () => grid.fill('kanan'), 'Ctrl+R'], [tr('Isi ke bawah'), () => grid.fill('bawah'), 'Ctrl+D'], [tr('Kembalikan ke induk'), () => grid.reset(), '', {off: ui.sc === BASE || !L.some(r => r.own)}], null, [tr('Tambah baris…'), addRow, '', {off: !rowsAddable()}], [items.length > 1 ? tr('Hapus {0} baris', items.length) : tr('Hapus baris'), () => go('drop_items', {branch: ui.node, scenario: ui.sc, ids: items.map(r => r.id)}), '', {off: !items.length}], [tr('Cari dan ganti…'), findDialog, 'Ctrl+H'],
    ...(S.plants.length ? [null, [tr('Ikuti pabrik pertama'), () => go('plant', {do: 'ikut', scenario: ui.sc, ids: L.filter(r => r.khusus).map(r => r.id)}), '', {off: !L.some(r => r.khusus)}]] : [])];
}
const rowsAddable = () => ui.node === 'acuan' || ui.node === 'uang' || ui.node.startsWith('objek:Teknologi/');
function drawData() {
  const v = $('#view'), t = T.table, x = node(ui.node), up = x?.up && node(x.up), off = t.vars.filter(q => !q.on).length;
  if (!v.querySelector('#grid')) { v.innerHTML = `<div class="path"></div><div class="tabs sub" role="tablist"></div><div id="cari-var" hidden><input type="search" id="qv" placeholder="${tr('Cari variabel')}" aria-label="${tr('Cari variabel')}"><button data-lipat="1">${tr('Tutup semua')}</button><button data-lipat="">${tr('Buka semua')}</button></div><div id="fx"><output></output><button data-fx title="${tr('Pilih fungsi (Shift+F3)')}" aria-label="${tr('Pilih fungsi (Shift+F3)')}"><i>fx</i></button><input type="text" id="fxi" aria-label="${tr('Isi sel')}" autocomplete="off" spellcheck="false"><button data-tanya hidden>?</button></div><div id="grid" tabindex="0" class="scroll" style="outline:0;display:flex;flex-direction:column"><div class="scroll"><div class="pad"><div class="steps"></div><div class="sheetbox" style="position:relative;display:inline-block"></div><div class="key"></div></div></div></div>`;
    grid.mount($('#grid'), $('#fxi')); const i = $('#fxi');
    i.onkeydown = e => { if (e.key === 'Enter') { e.preventDefault(); const val = i.value; grid.close(); if (val !== raw(grid.cell(grid.sel.r, grid.sel.c)[0])) grid.type(val); gridEl().focus(); } if (e.key === 'Escape') { grid.close(); drawFx(); gridEl().focus(); } };
    i.oninput = () => { if (grid.ed) grid.ed.value = i.value; };
    let sug; i.onfocus = () => { sug?.close(); const r = cellNow(); sug = r?.form === 'deret' && grid.col(grid.sel.c)?.k === 'nilai' && !i.readOnly ? suggest(i, {names: () => namesOf(r.id), help: n => help.rumus(n)}) : null; }; i.addEventListener('blur', () => { const s = sug; sug = null; setTimeout(() => s?.close(), 200); });
    $('#fx [data-fx]').onpointerdown = e => { e.preventDefault(); openFx(); }; $('#fx [data-fx]').onclick = e => { if (!e.detail) openFx(); }; $('#fx [data-tanya]').onclick = helpHere;
  }
  v.querySelector('.path').innerHTML = `${ic(x?.i || 'proyek')}<span>${up ? `<i>${esc(up.n)} › </i>` : ''}${esc(x?.n || '')}</span><span class="r">${ui.node === 'acuan' ? `<button data-set="esdm">${tr('Pakai set Indonesia (ESDM)')}</button><button data-set="ipcc">${tr('Pakai set IPCC 2006')}</button><button data-campur>${ic('tambah')}${tr('Campuran biodiesel…')}</button>` : ''}${rowsAddable() ? `<button data-row>${ic('tambah')}${tr('Tambah baris')}</button>` : ''}${/^(bagian|proses|kelompok):/.test(ui.node) ? `<button data-add>${ic('tambah')}${tr('Tambah')}</button>` : ''}${sectionOf(ui.node) === 'energi' && !isTech(ui.node) ? `<button data-pasok>${ic('tambah')}${tr('Tambah pemasok')}</button>` : ''}${t.kind === 'data' ? `${t.vars.length > 1 ? `<button data-var aria-haspopup="true">${tr('Variabel{0}', off ? tr(' ({0} disembunyikan)', off) : '')}</button><label>${tr('Susunan')}<select id="ls">${opts(SUSUNAN.map(([k, n]) => [k, tr(n)]), S.settings.susunan)}</select></label>` : ''}${t.trl_ada ? `<label title="${tr('Tingkat kesiapan teknologi')}">${tr('TRL minimal')}<select id="trl">${opts([[0, tr('Semua')], ...[1, 2, 3, 4, 5, 6, 7, 8, 9].map(n => [n, n])], ui.trl)}</select></label>` : ''}<label>${tr('Kolom tahun')}<select id="yr">${opts([[1, tr('Semua')], [5, tr('Tiap 5 tahun')], [10, tr('Tiap 10 tahun')]], S.settings.tahun)}</select></label>` : ''}</span>`;
  drawTabs();
  v.querySelector('.steps').innerHTML = T.steps.length && !T.steps.every(s => s.done) ? `<b>${tr('Langkah membuat model')}</b><ol class="steps">${T.steps.map((s, i) => `<li class="${s.done ? 'd' : ''}"><i>${s.done ? '✓' : i + 1}</i><button class="link" data-step="${i}">${esc(s.text)}</button></li>`).join('')}</ol>` : '';
  const none = !t.rows.length; if (ui.at !== `${ui.node}|${t.tab}`) { ui.at = `${ui.node}|${t.tab}`; grid.home(); }
  v.querySelector('#fx').hidden = none; v.querySelector('#cari-var').hidden = t.tab !== '*'; if (v.querySelector('#qv').value !== ui.qv) v.querySelector('#qv').value = ui.qv; grid.render(t, {query: ui.qv, shut: ui.fold});
  v.querySelector('.sheetbox').hidden = none;
  v.querySelector('.key').innerHTML = none ? `<span>${/^proses:/.test(ui.node) ? tr('Proses ini belum berisi teknologi.') : /^kelompok:/.test(ui.node) ? tr('Kelompok ini masih kosong. Seret cabang ke dalamnya.') : tr('Bagian ini masih kosong. Pakai tombol Tambah.')}</span>` : t.kind === 'data' ? `<b class="e">${tr('Biru: diisi di skenario ini')}</b>${t.parent ? `<b class="i">${tr(document.documentElement.dataset.tema === 'gelap' ? 'Putih: mengikuti induknya' : 'Hitam: mengikuti induknya')}</b>` : ''}<b>${tr('Abu-abu: dihitung atau nilai bawaan')}</b>${t.parent ? `<b class="y">${tr('Kuning: berbeda dari {0}', esc(own(t.parent)))}</b>` : ''}${notes(t)}` : '';
  if (ui.want) { const r = grid.rows.findIndex(x => x.id === ui.want[0]), c = grid.cols.findIndex(x => x.k === ui.want[1]); ui.want = null; if (r >= 0) { gridEl().focus(); grid.go(r, Math.max(0, c)); } }
}
// Yang tidak terlihat di tabel selalu disebut: isian yang tidak dipakai mode ini, teknologi yang tersaring, dan hasil yang usang
const notes = t => { const L = [plantNote()]; if (t.rows.some(r => r.calc && !r.hid)) L.push(!t.ada_hasil ? tr('Baris yang dihitung masih kosong. Hitung dulu skenario ini.') : t.usang ? tr('Angka yang dihitung berasal dari perhitungan sebelum data terakhir diubah.') : '');
  if (t.simpan) L.push(tr('{0} isian rencana tidak dipakai pada mode optimasi. Nilainya tetap tersimpan dan muncul lagi pada mode accounting.', t.simpan)); if (t.trl_buang) L.push(tr('{0} teknologi dengan TRL di bawah {1} atau tanpa TRL tidak ditampilkan. Semuanya tetap dihitung.', t.trl_buang, t.trl)); return L.filter(Boolean).map(x => `<p>${x}</p>`).join(''); };
// Tab cabang: bertumpuk per kelompok, atau satu baris dengan tombol Lainnya untuk yang tidak muat
const tabHtml = (q, t) => `<button role="tab" data-tab="${esc(q.k)}" aria-selected="${q.k === t.tab}" class="${q.isi ? 'isi' : ''}" title="${esc(q.n)}${q.isi ? tr(': sudah diisi') : tr(': masih nilai bawaan atau kosong')}">${esc(q.n)}</button>`;
function drawTabs() {
  const t = T.table, tb = $('#view .tabs.sub'), one = S.settings.susunan === 'baris'; if (!tb) return; tb.hidden = !t.tabs.length; tb.classList.toggle('satu', one);
  const groups = [...new Set(t.tabs.map(q => q.g))];
  tb.innerHTML = one || groups.length < 2 ? t.tabs.map(q => tabHtml(q, t)).join('') : groups.map(g => `<span class="kl" role="presentation">${g ? `<i>${esc(g)}</i>` : ''}${t.tabs.filter(q => q.g === g).map(q => tabHtml(q, t)).join('')}</span>`).join('');
  if (!one || !t.tabs.length || tb.scrollWidth <= tb.clientWidth) return;
  tb.insertAdjacentHTML('beforeend', '<button class="lain" data-lain aria-haspopup="true"></button>');
  const more = tb.lastElementChild, B = [...tb.querySelectorAll('[data-tab]')], out = []; more.textContent = tr('Lainnya (99)');
  for (const b of [...B].reverse()) { if (tb.scrollWidth <= tb.clientWidth) break; if (b.dataset.tab === t.tab) continue; b.hidden = true; out.unshift(b.dataset.tab); }
  more.textContent = tr('Lainnya ({0})', out.length); ui.lain = out;
}
// Memilih variabel yang tampil. Pilihan pengguna mengalahkan bawaan, dan jumlah yang disembunyikan selalu tertulis di tombolnya
function varMenu(x, y, at = -1) {
  const L = T.table.vars, own = S.settings.variabel, put = o => set(o).then(refresh), again = i => () => varMenu(x, y, i), items = [[tr('Tampilkan semua'), () => put({lanjutan: true, variabel: {}}).then(again(0))], [tr('Kembalikan ke bawaan'), () => put({lanjutan: false, variabel: {}}).then(again(1))]];
  let g = null; for (const v of L) { if (v.g !== g) { g = v.g; items.push(g); } const i = items.length; items.push([v.n, () => put({variabel: {...own, [v.k]: !v.on}}).then(again(i)), v.isi ? tr('sudah diisi') : '', {tick: v.on}]); }
  menu(items, x, y); if (at > 0) $(`#pop [data-m="${at}"]`)?.focus();
}
const unhide = k => { S.settings.variabel = {...S.settings.variabel, [k]: true}; set({variabel: S.settings.variabel}); };
$('#view').addEventListener('click', e => {
  if (ui.view !== 'data') return; const v = e.target.closest('[data-var]'), l = e.target.closest('[data-lain]'), f = e.target.closest('[data-lipat]'), g = e.target.closest('[data-g]');
  if (v) { const r = v.getBoundingClientRect(); varMenu(r.left, r.bottom); }
  if (l) { const r = l.getBoundingClientRect(); menu(T.table.tabs.filter(q => ui.lain.includes(q.k)).map(q => [q.n, () => { ui.tab = q.k; refresh(); }, q.isi ? tr('sudah diisi') : '']), r.left, r.bottom); }
  if (f) { ui.fold = new Set(f.dataset.lipat ? T.table.rows.map(r => r.group) : []); drawData(); }
  if (g) { ui.fold.has(g.dataset.g) ? ui.fold.delete(g.dataset.g) : ui.fold.add(g.dataset.g); drawData(); }
});
$('#view').addEventListener('input', e => { if (e.target.id === 'qv') { ui.qv = e.target.value; drawData(); } });
$('#view').addEventListener('click', e => {
  const q = e.target.closest('[data-tab]'), s = e.target.closest('[data-step]');
  if (q && ui.view === 'data') { ui.tab = q.dataset.tab; refresh(); }
  if (ui.view !== 'data') return; if (e.target.closest('button[data-row]')) addRow(); if (e.target.closest('[data-set]')) fuelSet(e.target.closest('[data-set]').dataset.set); if (e.target.closest('[data-campur]')) fuelBlend(); if (e.target.closest('[data-add]')) addHere(); if (e.target.closest('[data-pasok]')) addSupplier();
  if (s) { const x = T.steps[s.dataset.step]; if (x.add) x.add === 'Proses' ? addTech() : addFlow(x.add); else if (x.run) run(); else pickNode(x.go); }
});
$('#view').addEventListener('change', e => { if (e.target.id === 'yr') set({tahun: +e.target.value}).then(refresh); if (e.target.id === 'trl') { ui.trl = +e.target.value; refresh(); } if (e.target.id === 'ls') set({susunan: e.target.value}).then(refresh); });
function drawFx() {
  const f = $('#fx'); if (!f || grid.ed) return; const r = grid.rows[grid.sel.r], c = grid.col(grid.sel.c); if (!r || !c) return;
  f.querySelector('output').textContent = `${r.name}, ${c.label}`; const i = f.querySelector('input'); if (document.activeElement !== i) { const v = grid.cell(grid.sel.r, grid.sel.c)[0]; i.value = typeof v === 'string' && grid.choices(r, c) ? tr(v) : raw(v); } i.readOnly = grid.locked(grid.sel.r, grid.sel.c);
  $('#fx [data-fx]').disabled = !canFx(); const fn = c.k === 'nilai' || c.type === 'num' ? functionAt(formulaNow()) : null, ask_ = $('#fx [data-tanya]'); ask_.hidden = !fn; if (fn) ask_.title = tr('Penjelasan {0} (F1)', fn.n);
  i.placeholder = r.form === 'deret' && c.k === 'nilai' ? tr('Angka, tumbuh 2%, atau rumus seperti Interp(2030, 50, 2050, 80)') : '';
}
let chartTimer; const chartSoon = () => { clearTimeout(chartTimer); chartTimer = setTimeout(drawChart, 60); };
async function drawChart() {
  const el = panel.grafik.querySelector('.in'); if (!el.isConnected || !S.open) return;
  if (ui.view !== 'data' || T?.table.kind !== 'data' || !grid.rows.length) { el.innerHTML = `<p class="empty">${tr('Pilih baris di tabel data untuk melihat grafiknya per tahun.')}</p>`; return; }
  try {
    const {chart: d} = await api('chart', {scenario: ui.sc, ids: grid.picked().map(r => r.id)});
    if (!d.series.length) { el.innerHTML = `<p class="empty">${d.mixed ? tr('Baris yang dipilih memakai satuan berbeda. Pilih baris yang satuannya sama.') : tr('Baris ini tidak punya angka per tahun.')}</p>`; return; }
    el.innerHTML = '<div class="pad"><div class="plot"></div></div>'; if (d.title) el.querySelector('.pad').insertAdjacentHTML('afterbegin', `<b>${esc(d.title)}</b>`);
    plot(el.querySelector('.plot'), {years: d.years, unit: d.unit, title: d.title, series: d.series.map((s, i) => ({...s, c: i})), height: Math.max(120, el.clientHeight - (d.series.length > 1 ? 78 : 44))});
  } catch (e) { if (!e.data?.putus) console.warn(e); }
}

// ---- Panel Properti dan Pesan ---------------------------------------------------
function drawProps() {
  const el = panel.properti.querySelector('.in'); if (!S.open || !T) return;
  const rows = T.props.map(p => { const id = 'p_' + p.key, help = p.help ? `<small>${esc(p.help)}</small>` : '';
    if (p.type === 'many') return `<div><span class="mute">${esc(p.label)}</span><fieldset data-pmany="${p.key}">${p.options.map(o => `<label><input type="checkbox" value="${esc(o)}"${p.value.includes(o) ? ' checked' : ''}>${esc(own(o))}</label>`).join('')}</fieldset>${help}</div>`;
    return `<label>${esc(p.label)}${p.type === 'pick' ? `<select data-prop="${p.key}" id="${id}">${opts(p.options, p.value)}</select>` : p.long ? `<textarea data-prop="${p.key}" id="${id}" rows="2">${esc(p.value)}</textarea>` : `<input type="text" data-prop="${p.key}" id="${id}" value="${esc(p.value)}">`}${help}</label>`; }).join('');
  el.dataset.node = T.branch;                 // perubahan dari isian ini berlaku untuk cabang ini, juga bila cabang lain sedang dimuat
  const keep = document.activeElement?.id; el.innerHTML = `<div class="props"><div id="cellinfo"></div>${rows}</div>`; if (keep?.startsWith('p_')) $('#' + keep)?.focus(); drawCellInfo();
}
panel.properti.addEventListener('change', e => { const p = e.target.dataset.prop, m = e.target.closest('[data-pmany]'), key = panel.properti.querySelector('.in').dataset.node; if (p) go('branch', {do: 'set', key, prop: p, value: e.target.value}).then(ok => ok || drawProps());
  if (m) { const old = T.props.find(x => x.key === m.dataset.pmany).value, on = [...m.querySelectorAll('input:checked')].map(i => i.value); go('branch', {do: 'set', key, prop: m.dataset.pmany, value: [...old.filter(x => on.includes(x)), ...on.filter(x => !old.includes(x))]}).then(ok => ok || drawProps()); } });
function drawCellInfo() {
  const el = $('#cellinfo'); if (!el) return; const r = ui.view === 'data' && grid.rows[grid.sel.r]; if (!r || r.form === 'daftar') { el.innerHTML = ''; return; }
  const from = r.calc ? tr('Hasil perhitungan terakhir {0}', own(ui.sc)) : r.own ? tr('Diisi di {0}', own(ui.sc)) : r.origin === 'Nilai bawaan' ? tr('Memakai nilai bawaan') : r.origin ? tr('Mengikuti {0}', own(r.origin)) : tr('Belum diisi');
  el.innerHTML = `<h3>${esc(r.name)}</h3><p>${esc(r.help)}</p><p class="mute">${esc(from)}</p>${r.err ? `<p class="salah">${esc(r.err)}</p>` : ''}${r.own && ui.sc !== BASE ? `<p style="margin-top:6px"><button data-reset>${tr('Kembalikan ke induk')}</button></p>` : ''}`;
}
panel.properti.addEventListener('click', e => { if (e.target.closest('[data-reset]')) grid.reset(); });
const msgRow = (m, i, list) => `<tr data-go="${i}" data-list="${list}"><td class="${m.level}">${m.level === 'salah' ? tr('Salah') : tr('Periksa')}</td><td>${esc(m.place || (m.addr ? m.addr[1] : ''))}</td><td>${esc(m.text)}</td><td class="mute">${esc(own(m.scenario || ''))}</td></tr>`;
function drawMessages() {
  const el = panel.pesan.querySelector('.in'), n = M.problems.filter(p => p.level === 'salah').length, w = M.problems.length - n; panel.pesan.querySelector('.cap span').textContent = M.problems.length ? tr('Pesan ({0} salah, {1} periksa)', n, w) : tr('Pesan');
  el.innerHTML = M.problems.length ? `<table class="list"><tbody>${[...M.problems].map((m, i) => [m, i]).sort((a, b) => (a[0].level === 'salah' ? 0 : 1) - (b[0].level === 'salah' ? 0 : 1)).map(([m, i]) => msgRow(m, i, 'problems')).join('')}</tbody></table>` : `<p class="empty">${tr('Tidak ada masalah pada data.')}</p>`;
}
function visit(m) {
  if (!m) return; if (m.scenario && scn(m.scenario)) ui.sc = m.scenario;
  if (m.addr && !m.addr[1] && m.addr[0] !== 'Proyek') return pickNode('bagian:produk');
  if (m.addr) { const [k, n, v] = m.addr, key = k === 'Proyek' ? 'proyek' : `objek:${k}/${n}`; if (!node(key) && k !== 'Proyek') return say(tr("'{0}' sudah tidak ada di proyek ini.", n)); ui.node = key; ui.tab = ''; if (v) ui.want = [JSON.stringify(m.addr).replace(/","/g, '", "'), 'nilai']; if (v) unhide(`${k}/${v}`); reveal(key); }
  ui.view = 'data'; refresh();
}
document.addEventListener('click', e => { const r = e.target.closest('tr[data-go]'); if (!r) return; const L = r.dataset.list; visit(L === 'problems' ? M.problems[r.dataset.go] : M.history[+L]?.pesan[r.dataset.go]); });
const drawPanels = () => { help.draw(); if (!S.open) return; drawTree(); drawProps(); drawMessages(); drawChart(); };

// ---- Skenario (S-01 sampai S-06) ------------------------------------------------
function scMenu(s) {
  const x = scn(s), own = s !== BASE && !!x, L = (S.scenarios || []).filter(y => y.name !== BASE).map(y => y.name);
  return [[tr('Salin skenario'), () => go('scenario', {do: 'salin', name: s}, d => { ui.sc = d.name; }), '', {off: !own}], [tr('Ganti nama…'), () => dlg({title: tr('Ganti nama skenario'), label: tr('Simpan'), body: `<div class="fm">${field(tr('Nama'), 'new', s)}</div>`, ok: v => ask('scenario', {do: 'nama', name: s, new: v.new}, d => { ui.sc = d.name; })}), '', {off: !own}], [tr('Ubah induk dan gabungan…'), () => mixDialog(s), '', {off: !own}],
    [tr('Salin hasil menjadi accounting…'), () => dlg({title: tr('Salin hasil menjadi accounting'), label: tr('Salin'), body: `<p>${tr("Kombinasi teknologi hasil optimasi '{0}' menjadi pangsa yang bisa Anda ubah sendiri.", esc(s))}</p><div class="fm">${field(tr('Nama skenario baru'), 'name', tr('{0} (rencana)', s))}</div>`, ok: v => ask('copy_result', {scenario: s, name: v.name}, d => { ui.sc = d.name; })}), '', {off: !own || x?.mode === 'accounting'}],
    [tr('Hapus skenario'), () => go('scenario', {do: 'hapus', name: s}, d => { ui.sc = d.name; say(tr("'{0}' dihapus. {1}", s, ''), false, [tr('Urungkan'), undo]); }), '', {off: !own || L.length < 1}]];
}
const parents = not => S.scenarios.filter(s => s.name !== not).map(s => [s.name, '\u2003'.repeat(s.depth) + own(s.name)]);
function addScenario(mix) {
  const names = S.scenarios.filter(s => s.name !== BASE).map(s => s.name);
  if (mix && names.length < 2) return say(tr('Butuh minimal dua skenario untuk digabungkan.'));
  dlg({title: mix ? tr('Gabungkan skenario') : tr('Tambah skenario'), label: tr('Tambah'), body: `<div class="fm">${field(tr('Nama'), 'name')}${choose(tr('Induk'), 'parent', parents(), mix ? BASE : ui.sc)}<small>${tr('Skenario baru mengikuti semua nilai induknya, sampai Anda mengubahnya.')}</small>${choose(tr('Mode'), 'mode', [['optimasi', tr('Optimasi biaya: solver mencari kombinasi termurah')], ['accounting', tr('Accounting: Anda menentukan pangsa')], ['optimasi pasokan', tr('Solver memilih pasokan, Anda menentukan permintaan')], ['optimasi permintaan', tr('Solver memilih permintaan, Anda menentukan pasokan')]])}${mix ? many(tr('Digabung dari'), 'sources', names) + `<small>${tr('Bila dua skenario mengubah data yang sama, yang teratas dipakai.')}</small>` : ''}</div>`,
    ok: async v => { if (mix && v.sources.length < 2) throw new Error(tr('Pilih minimal dua skenario.')); await ask('scenario', {do: 'tambah', name: v.name, parent: v.parent, mode: v.mode, sources: v.sources || []}, d => { ui.sc = d.name; }); }});
}
function mixDialog(s) {
  const x = scn(s), names = [...x.sources, ...S.scenarios.map(y => y.name).filter(n => n !== BASE && n !== s && !x.sources.includes(n))];
  dlg({title: tr('Induk dan gabungan {0}', s), label: tr('Simpan'), body: `<div class="fm">${choose(tr('Induk'), 'parent', parents(s), x.parent)}${many(tr('Digabung dari'), 'sources', names, x.sources)}<small>${tr('Urutan dari atas menentukan yang dipakai bila isinya bertabrakan.')}</small></div>`,
    ok: async v => { if (v.parent !== x.parent) await ask('scenario', {do: 'induk', name: s, parent: v.parent}); if (v.sources.join('|') !== x.sources.join('|')) await ask('scenario', {do: 'gabungan', name: s, sources: v.sources}); }});
}
const STAT = {terkini: 'Terkini', usang: 'Perlu dihitung ulang', belum: 'Belum dihitung'};
async function drawScenarios() {
  const v = $('#view'), n = S.scenarios.map(s => s.name); if (!n.includes(ui.scsel)) ui.scsel = ui.sc;
  ui.cmp ||= {}; if (!n.includes(ui.cmp.a)) ui.cmp.a = scn(ui.scsel)?.parent || n[0]; if (!n.includes(ui.cmp.b)) ui.cmp.b = ui.scsel;
  v.innerHTML = `<div class="ctl"><button data-s="add">${ic('tambah')}${tr('Tambah skenario')}</button><button data-s="mix">${tr('Gabungkan…')}</button><button data-s="up" title="${tr('Naikkan urutan')}" aria-label="${tr('Naikkan urutan')}">${ic('naik')}</button><button data-s="down" title="${tr('Turunkan urutan')}" aria-label="${tr('Turunkan urutan')}">${ic('turun')}</button><button data-s="more">${tr('Tindakan lain…')}</button></div><div class="scroll"><table class="list"><thead><tr><th>${tr('Skenario')}</th><th>${tr('Mode')}</th><th>${tr('Digabung dari')}</th><th>${tr('Data yang diubah')}</th><th>${tr('Hasil')}</th><th>${tr('Catatan')}</th></tr></thead><tbody>${S.scenarios.map(s => `<tr data-row="${esc(s.name)}" class="${s.name === ui.scsel ? 'on' : ''}"><td style="padding-left:${8 + s.depth * 18}px;white-space:nowrap"><button class="link" data-sc="${esc(s.name)}">${esc(own(s.name))}</button></td><td>${s.name === BASE ? '' : `<select data-mode="${esc(s.name)}" aria-label="${tr('Mode {0}', esc(s.name))}">${opts([['optimasi', tr('optimasi##mode')], ['accounting', tr('accounting##mode')], ['optimasi pasokan', tr('optimasi pasokan')], ['optimasi permintaan', tr('optimasi permintaan')]].map(([k, n]) => [k, cap(n)]), s.mode)}</select>`}</td><td>${esc(s.sources.join(', '))}</td><td class="num">${s.own}</td><td>${s.status ? `<span class="st ${s.status === 'terkini' && s.bad ? 'salah' : s.status}">${s.status === 'terkini' && s.bad ? tr('Melanggar batas') : tr(STAT[s.status])}</span>` : ''}</td><td>${s.name === BASE ? `<span class="mute">${esc(s.note)}</span>` : `<input type="text" data-note="${esc(s.name)}" value="${esc(s.note)}" aria-label="${tr('Catatan {0}', esc(s.name))}" style="width:100%">`}</td></tr>`).join('')}</tbody></table>
  <div class="ctl" style="margin-top:14px;border-top:1px solid var(--line)"><b>${tr('Data yang berbeda')}</b><label>${tr('antara##banding')}<select id="cmp-a">${opts(n, ui.cmp.a)}</select></label><label>${tr('dan')}<select id="cmp-b">${opts(n, ui.cmp.b)}</select></label></div><div id="diff" class="pad"></div></div>`;
  try {
    const d = await api('compare', {a: ui.cmp.a, b: ui.cmp.b}), el = $('#diff'); if (!el) return; const ys = d.years, V = (x, y) => x === null || x === undefined ? '–' : typeof x === 'object' ? (x[y] === null || x[y] === undefined ? '–' : num(x[y])) : num(x);
    ui.diff = d.rows;
    el.innerHTML = (d.rows.length ? `<table><thead><tr><th class="l">${tr('Data')}</th><th class="l">${tr('Skenario')}</th>${ys.map(y => `<th>${y}</th>`).join('')}<th class="l">${tr('Satuan')}</th><th class="l">${tr('Sebab')}</th></tr></thead><tbody>${d.rows.map((r, i) => { const flatOnes = [r.a, r.b].every(x => x === null || typeof x !== 'object'); const line = (x, o, name) => `<td class="l">${esc(own(name))}</td>` + (flatOnes ? `<td colspan="${ys.length}">${esc(V(x))}</td>` : ys.map(y => `<td${V(x, y) !== V(o, y) && name === ui.cmp.b ? ' class="y"' : ''}>${esc(V(x, y))}</td>`).join('')); return `<tr><td class="l" rowspan="2"><button class="link" data-diff="${i}">${esc(r.place)}</button></td>${line(r.a, r.b, ui.cmp.a)}<td class="l" rowspan="2">${esc(r.unit)}</td><td class="l mute" rowspan="2">${esc(r.why)}</td></tr><tr>${line(r.b, r.a, ui.cmp.b)}</tr>`; }).join('')}</tbody></table>` : `<p class="mute">${tr('Tidak ada data yang berbeda.')}</p>`) +
      (d.overlaps.length ? `<h4>${tr('Diubah lebih dari satu skenario sumber')}</h4><table><thead><tr><th class="l">${tr('Data')}</th><th class="l">${tr('Diubah oleh')}</th><th class="l">${tr('Yang dipakai')}</th></tr></thead><tbody>${d.overlaps.map(o => `<tr><td class="l">${esc(o.place)}</td><td class="l">${esc(o.sources.map(own).join(', '))}</td><td class="l">${esc(own(o.used))}</td></tr>`).join('')}</tbody></table>` : '');
  } catch (e) { fail(e); }
}
$('#view').addEventListener('click', e => {
  if (ui.view === 'skenario') {
    const b = e.target.closest('[data-s]')?.dataset.s, link = e.target.closest('[data-sc]')?.dataset.sc, row = e.target.closest('[data-row]')?.dataset.row, df = e.target.closest('[data-diff]')?.dataset.diff;
    if (b === 'add') return addScenario(); if (b === 'mix') return addScenario(true); if (b === 'up' || b === 'down') return ui.scsel !== BASE && go('scenario', {do: 'urut', name: ui.scsel, by: b === 'up' ? -1 : 1});
    if (b === 'more') { const r = e.target.getBoundingClientRect(); return menu(scMenu(ui.scsel), r.left, r.bottom); }
    if (df) return visit({scenario: ui.cmp.b, addr: ui.diff[df].addr[2] === 'mode hitung' ? null : ui.diff[df].addr});
    if (link) { ui.sc = link; ui.view = 'data'; return refresh(); }
    if (row && !e.target.closest('select,input')) { ui.scsel = row; ui.cmp = {a: scn(row).parent || S.scenarios[1]?.name || row, b: row}; drawView(); }
  }
});
$('#view').addEventListener('change', e => { const m = e.target.dataset.mode, n = e.target.dataset.note; if (m) go('scenario', {do: 'mode', name: m, mode: e.target.value}); if (n) go('scenario', {do: 'catatan', name: n, note: e.target.value}); if (e.target.id === 'cmp-a') { ui.cmp.a = e.target.value; drawView(); } if (e.target.id === 'cmp-b') { ui.cmp.b = e.target.value; drawView(); } });

// ---- Perhitungan (H-01, F-07) ---------------------------------------------------
const SAY = {selesai: 'Selesai', 'melanggar batas': 'Selesai, ada batas yang dilanggar', 'data salah': 'Data belum lengkap atau salah', dibatalkan: 'Dihentikan', gagal: 'Gagal', menunggu: 'Menunggu', berjalan: 'Menghitung'};
const tone = s => ({selesai: 'selesai', berjalan: 'berjalan', menunggu: '', dibatalkan: ''})[s] ?? 'salah';
async function run(which = null, force = false) {
  grid.commit();
  try {
    const wrong = !force && which === null && S.missing.length + S.stale.length === 0;
    if (wrong) return say(tr('Semua hasil sudah sesuai dengan data terakhir.'), false, [tr('Lihat hasil'), () => show('hasil')]);
    const d = await api('run', {scenarios: which, force}); take(d); if (d.jumlah) { ui.watch = true; await refresh(); poll(); }
  } catch (e) { fail(e); }
}
const cancel = () => api('cancel').then(d => { take(d); refresh(); }).catch(fail);
function drawCalc() {
  const v = $('#view'), j = S.job; let h = `<div class="ctl"><button data-c="run"${j?.aktif ? ' disabled' : ''}>${ic('hitung')}${tr('Hitung yang berubah')}</button><button data-c="all"${j?.aktif ? ' disabled' : ''}>${tr('Hitung ulang semua')}</button><button data-c="stop"${j?.aktif ? '' : ' disabled'}>${ic('henti')}${tr('Hentikan')}</button><span class="mute" id="jobt"></span></div><div class="tabs sub" role="tablist">${[['persoalan', tr('Ringkasan persoalan')], ['riwayat', tr('Riwayat perhitungan')]].map(([k, n]) => `<button role="tab" data-ct="${k}" aria-selected="${ui.calc === k}">${n}</button>`).join('')}</div><div class="scroll">`;
  h += '<div class="pad" id="job"></div>'; if (ui.calc === 'persoalan') { v.innerHTML = h + '<div class="pad" id="soal"></div></div>'; drawJob(); return drawProblem(); }
  h += `<table class="list"><thead><tr><th>${tr('Waktu')}</th><th>${tr('Skenario')}</th><th>${tr('Mode')}</th><th>${tr('Status')}</th><th>${tr('Lama')}</th></tr></thead><tbody>${M.history.map((x, i) => [x, i]).reverse().map(([x, i]) => { const open = ui.open.has(x.waktu + x.skenario) || (i >= M.history.length - S.scenarios.length && x.pesan.some(p => p.level === 'salah') && !ui.open.has('-' + x.waktu + x.skenario)); return `<tr><td>${esc(when(x.waktu))}</td><td>${esc(own(x.skenario))}</td><td>${esc(cap(tr(x.mode)))}</td><td><span class="st ${tone(x.status)}">${esc(tr(SAY[x.status] || x.status))}</span>${x.pesan.length ? ` <button class="link" data-h="${esc(x.waktu + x.skenario)}" data-o="${open ? 1 : ''}">${open ? tr('Tutup') : tr('Lihat {0} pesan', x.pesan.length)}</button>` : ''}</td><td class="num">${tr('{0} detik', num(x.detik, 3))}</td></tr>${open ? `<tr><td></td><td colspan="4" style="padding:0"><table class="list"><tbody>${x.pesan.map((p, k) => msgRow(p, k, i)).join('')}</tbody></table></td></tr>` : ''}`; }).join('')}</tbody></table>${M.history.length ? '' : `<p class="empty">${tr('Belum ada perhitungan. Tekan Hitung atau F9.')}</p>`}</div>`;
  v.innerHTML = h; drawJob();
}
// T7-3: apa yang diminimalkan, keputusan solver, dan batas yang aktif
async function drawProblem() {
  let q; const s = canRun(ui.sc) ? ui.sc : S.scenarios[1]?.name || BASE; try { q = (await api('problem', {scenario: s})).problem; } catch (e) { return fail(e); }
  const el = $('#soal'); if (!el) return; if (q.empty) { el.innerHTML = `<p class="empty">${esc(q.empty)}</p>`; return; }
  const h = t => `<h3>${t}</h3>`, dot = {mentok: 'mentok', langgar: 'salah'};
  el.innerHTML = `<h2>${esc(own(s))}, ${esc(tr(q.mode))}</h2>${s !== ui.sc ? `<p class="mute nt">${tr('Data dasar tidak dihitung tersendiri, jadi yang tampil skenario pertama.')}</p>` : ''}${q.usang ? `<p class="mute nt">${tr('Keterangan di kolom Keadaan berasal dari hasil sebelum data terakhir diubah.')}</p>` : ''}
  ${h(tr('Yang diminimalkan'))}<p class="lebar">${esc(q.aim)}</p>
  ${h(q.hand ? tr('Yang ditentukan Divo') : tr('Keputusan solver'))}<table class="list pas"><tbody>${q.keputusan.map(x => `<tr><td><b>${esc(x.nama)}</b></td><td>${esc(x.isi)}<br><span class="mute">${esc(x.arti)}</span></td></tr>`).join('')}</tbody></table>
  ${h(q.hand ? tr('Batas yang diperiksa') : tr('Batas yang wajib dipenuhi'))}${q.batas.length ? `<table class="list pas"><thead><tr><th>${tr('Batas')}</th><th>${tr('Jenis')}</th><th>${tr('Isi')}</th><th>${tr('Keadaan')}</th></tr></thead><tbody>${q.batas.map(x => `<tr><td><button class="link" data-lim="${esc(x.kunci)}">${esc(x.nama)}</button></td><td>${esc(x.jenis)}</td><td>${esc(x.isi)}</td><td><span class="st ${dot[x.status] || ''}">${esc(x.teks)}</span></td></tr>`).join('')}</tbody></table>` : `<p class="mute">${tr('Skenario ini belum punya batas.')}</p>`}
  ${h(tr('Batas bawaan model'))}<ul class="lebar">${q.tetap.map(x => `<li>${esc(x)}</li>`).join('')}</ul>${q.ukuran ? `<p class="mute">${esc(q.ukuran)}</p>` : ''}`;
}
$('#view').addEventListener('click', e => { if (ui.view !== 'hitung') return; const t = e.target.closest('[data-ct]')?.dataset.ct, l = e.target.closest('[data-lim]')?.dataset.lim; if (t) { ui.calc = t; drawCalc(); } if (l) { reveal(l); pickNode(l); } });
function drawJob() {
  const el = $('#job'), j = S.job; if (!el) return;
  el.innerHTML = j && (j.aktif || ui.calc === 'riwayat') ? `<table class="list"><tbody>${j.skenario.map(s => { const [a, b] = j.tahun, done = !['menunggu', 'berjalan'].includes(s.status), p = done ? 1 : s.tahun ? (s.tahun - a) / (b - a + 1) : 0; return `<tr><td style="width:220px">${esc(own(s.nama))}</td><td style="width:170px"><progress max="1" value="${p}" aria-label="${tr('Kemajuan {0}', esc(s.nama))}"></progress></td><td><span class="st ${tone(s.status)}">${s.status === 'berjalan' && s.tahun ? tr('Menghitung tahun {0}', s.tahun) : tr(SAY[s.status])}</span></td></tr>`; }).join('')}</tbody></table>` : '';
}
$('#view').addEventListener('click', e => { const c = e.target.closest('button[data-c]')?.dataset.c, h = e.target.closest('button[data-h]'); if (c) ({run: () => run(), all: () => run(null, true), stop: cancel})[c](); if (h) { const k = h.dataset.h; if (h.dataset.o) { ui.open.delete(k); ui.open.add('-' + k); } else { ui.open.add(k); ui.open.delete('-' + k); } drawCalc(); } });
const when = (t, short) => { const d = new Date(t), now = new Date(), hm = d.toLocaleTimeString('en-GB', {hour: '2-digit', minute: '2-digit', second: '2-digit'}); return d.toDateString() === now.toDateString() ? short ? hm : tr('Hari ini {0}', hm) : `${d.toLocaleDateString(bhs.kode === 'en' ? 'en-GB' : 'id-ID', {day: 'numeric', month: 'short', year: 'numeric'})} ${hm}`; };

// ---- Hasil, dasbor, dan yang memakai hasil: di analisis.js ----------------------
const nothing = () => `<div class="empty">${tr('Belum ada hasil. {0}', M.problems.some(p => p.level === 'salah') ? tr('Perbaiki dulu data yang ditandai Salah di panel Pesan, lalu hitung.') : tr('Hitung dulu modelnya.'))}<p><button data-c="run">${ic('hitung')}${tr('Hitung')}</button></p></div>`;
$('#view').addEventListener('click', e => { if (e.target.closest('[data-dv]')) setTimeout(() => help.draw()); });
const A = setup({S: () => S, ui, api, dlg, menu, say, fail, go: (...x) => go(...x), ask, opts, field, choose, many, saveAs, nothing, run: () => run(), show: v => show(v), refresh: () => refresh(), undo: () => undo(), follow: () => help.draw(true), known: k => !!node(k), pick: k => { reveal(k); pickNode(k); }});
const stock = setupStock({S: () => S, ui, api, opts, fail, go: (...x) => go(...x), run: () => run(), open: (k, tab, row) => { reveal(k); if (row) ui.want = [row, 'nilai']; pickNode(k, tab); }});
const lctView = setupLct({S: () => S, ui, opts, dlg, menu, say, fail, ask, saveAs, confirm: confirm_, open: k => { reveal(k); pickNode(k); }});
const badMap = () => { const bad = {}; for (const p of M.problems) if (p.level === 'salah' && p.addr) bad[`objek:${p.addr[0]}/${p.addr[1]}`] = p.text; return bad; };
const drawFlow = () => drawDiagram($('#view'), {api, S, ui, own, opts, field, choose, many, dlg, say, fail, ask, go: (...x) => go(...x), saveAs, confirm: confirm_, run: () => run(), undo: () => undo(), lct: k => { lctView.open(k); show('lct'); }, popup: menu, bad: badMap(), pick: k => { reveal(k); pickNode(k); }, menu: (x, y) => menu(MENUS.Model().slice(0, 7), x, y), add: k => { ui.node = k; addTech(); }, supply: () => addSupplier()}).catch(fail);
$('#view').addEventListener('click', e => { if (ui.view === 'diagram') $('#view').onclick_?.(e); });

// ---- Berkas --------------------------------------------------------------------
const leave = then => { grid.commit(); if (!S.open || !S.dirty) return then(); dlg({title: tr('Simpan perubahan?'), body: `<p>${tr("Perubahan di '{0}' belum disimpan.", esc(S.name))}</p>`, label: tr('Simpan'), ok: async () => { if (!await save()) return false; setTimeout(then); }, buttons: [[tr('Jangan simpan'), () => { setTimeout(then); }]]}); };
const newProject = () => leave(() => dlg({title: tr('Proyek baru'), label: tr('Buat'), body: `<div class="fm">${field(tr('Nama proyek'), 'name', tr('Proyek baru'))}${field(tr('Tahun dasar'), 'base_year', '2025')}<small>${tr('Perhitungan mulai di sini; kapasitas awal adalah keadaan tahun ini.')}</small>${field(tr('Tahun akhir'), 'end_year', '2050')}${field(tr('Satuan uang'), 'money', tr('ribu USD'))}</div>`, ok: v => ask('new', v, () => { Object.assign(ui, {view: 'data', node: 'proyek', sc: BASE, tab: '', ex: null, rep: null}); A.reset(); stock.reset(); })}));
const fresh = () => { Object.assign(ui, {view: 'data', node: 'proyek', tab: '', sc: '', cmp: null, q: '', open: new Set(), ex: null, rep: null}); A.reset(); stock.reset(); };
const openExample = (name, sc = '') => leave(() => go('example', {name}, () => { fresh(); ui.sc = sc; }));
const openPath = p => go('open', {path: p}, fresh);
const openDialog = () => DEMO ? say(NOFILE()) : leave(async () => {
  const d = await api('dialog', {mode: 'buka'}).catch(() => ({path: null})); if (d.path) return openPath(d.path); if (d.path === '') return;
  const f = await api('files'); dlg({title: tr('Buka proyek'), label: tr('Buka'), body: `<div class="fm">${field(tr('Alamat berkas .divo'), 'path')}</div>${f.files.length ? `<p style="margin-top:10px">${tr('Di folder {0}:', esc(f.folder))}</p>${f.files.map(x => `<div><button type="button" class="link" data-f="${esc(x.path)}">${esc(x.name)}</button></div>`).join('')}` : ''}`, ready: fm => fm.querySelectorAll('[data-f]').forEach(b => b.onclick = () => { fm.elements.path.value = b.dataset.f; }), ok: v => ask('open', {path: v.path}, fresh)});
});
const fileName = s => s.replace(/[\\/:*?"<>|]/g, '-').trim() || tr('Proyek');
const NOFILE = () => tr('Demo web tidak membuka atau menyimpan berkas. Pasang aplikasi Divo untuk itu.');
async function save(as = false) {
  grid.commit(); if (!S.open) return false; if (DEMO) { say(NOFILE()); return false; }
  const put = async (path, overwrite, force = false) => { let d; try { d = await api('save', {path, overwrite, force}); } catch (e) { if (e.data?.changed) return clash(e.message, () => put(path, overwrite, true)); throw e; } take(d); draw(); say(tr('Tersimpan di {0}', d.path)); return true; };
  const clash = (text, force) => new Promise(res => { dlg({title: tr('Berkas sudah berubah'), body: `<p>${esc(text)}</p>`, label: tr('Simpan sebagai…'), ok: () => { chosen = true; setTimeout(async () => res(await save(true))); }, buttons: [[tr('Timpa'), async () => { res(await force()); chosen = true; }]]}); let chosen = false; $('#dlg').addEventListener('close', () => { if (!chosen) res(false); }, {once: true}); });
  try {
    if (S.path && !as) return await put(null, true);
    const d = await api('dialog', {mode: 'simpan', name: fileName(S.name) + '.divo'}).catch(() => ({path: null}));
    if (d.path) return await put(d.path, true); if (d.path === '') return false;
  } catch (e) { fail(e); return false; }
  return new Promise(res => { dlg({title: tr('Simpan proyek'), label: tr('Simpan'), body: `<div class="fm">${field(tr('Nama berkas'), 'path', fileName(S.name) + '.divo')}<small>${tr('Disimpan di {0}. Tulis alamat lengkap untuk folder lain.', esc(S.folder))}</small></div>`, ok: async (v, f) => { try { res(await put(v.path, f.dataset.sure === v.path)); } catch (e) { if (!e.data?.exists) throw e; f.dataset.sure = v.path; throw new Error(tr('{0} Tekan Simpan sekali lagi untuk menimpanya.', e.message)); } }}); $('#dlg').addEventListener('close', () => res(false), {once: true}); });
}
// Memilih tempat menyimpan, menulis, lalu menawarkan membukanya. `put(path, overwrite)` mengembalikan {path}
async function saveAs({title, name, kinds, put, note = '', wait = '', done = x => [tr('Ditulis ke {0}', x.path), x.path]}) {
  if (DEMO) return say(NOFILE());
  const write = async (path, sure) => { if (wait) say(wait, false, null, true); try { const [text, file] = done(await put(path, sure)); say(text, false, [tr('Buka'), () => api('open_file', {path: file}).catch(fail)]); } catch (e) { $('#toast').hidden = true; throw e; } };
  let d; try { d = await api('dialog', {mode: 'simpan', name, kinds}); } catch (e) { return fail(e); }
  if (d.path === '') return;
  if (d.path) return write(d.path, false).catch(e => { if (!e.data?.exists) return fail(e); const same = e.data.exists.toLowerCase() === d.path.replaceAll('/', '\\').toLowerCase();      // Windows sudah menanyakan yang ini
    return same ? write(d.path, true).catch(fail) : confirm_(tr('Timpa berkas?'), tr('{0} sudah ada dan akan ditimpa.', e.data.exists), tr('Timpa'), () => { setTimeout(() => write(d.path, true).catch(fail)); }); });
  dlg({title, label: tr('Simpan'), body: `<div class="fm">${field(tr('Nama berkas'), 'path', name)}<small>${tr('Disimpan di {0}. Tulis alamat lengkap untuk folder lain. {1}', esc(S.path ? tr('folder yang sama dengan proyek ini') : S.folder), esc(note))}</small></div>`, ok: async (v, f) => { try { await write(v.path, f.dataset.sure === v.path); } catch (e) { if (!e.data?.exists) throw e; f.dataset.sure = v.path; throw new Error(tr('{0} Tekan Simpan sekali lagi untuk menimpanya.', e.message)); } }});
}
const exportDialog = () => saveAs({title: tr('Ekspor ke Excel atau CSV'), name: fileName(S.name) + '.xlsx', kinds: 'excel', note: tr('Isinya bisa diubah di Excel lalu diimpor lagi.'), put: (path, overwrite) => api('export', {path, overwrite})});
$('#file').onchange = async e => {
  const f = e.target.files[0]; e.target.value = ''; if (!f) return; say(tr('Membaca {0}…', f.name));
  try {
    const {preview: p} = await upload(f), rows = p.perubahan.map(c => `<tr><td>${esc(cap(tr(c.jenis)))}</td><td>${esc(c.letak)}: ${esc(c.data)}</td><td>${esc(c.lama || '–')}</td><td>${esc(c.baru || '–')}</td></tr>`).join('');
    $('#toast').hidden = true; const bad = p.ditolak.length ? `<p class="salah">${tr('{0} baris ditolak dan tidak ikut diimpor:', p.ditolak.length)}</p><ul>${p.ditolak.slice(0, 20).map(x => `<li>${esc(x)}</li>`).join('')}</ul>` : '';
    const done = d => { if (p.baru) fresh(); };
    dlg({title: tr('Impor {0}', f.name), wide: true, label: p.baru ? tr('Buka sebagai proyek') : tr('Terapkan'), body: `<p>${tr('{0} data terbaca.{1}', p.baris, p.baru ? '' : tr(' {0} perubahan terhadap proyek yang terbuka.', p.jumlah))}</p>${bad}${rows ? `<div style="max-height:45vh;overflow:auto"><table class="list"><thead><tr><th></th><th>${tr('Data')}</th><th>${tr('Sekarang')}</th><th>${tr('Menjadi')}</th></tr></thead><tbody>${rows}</tbody></table></div>` : ''}`,
      ok: p.baru || p.jumlah ? () => ask('apply_import', {as_new: p.baru}, done) : null, buttons: p.baru || f.name.toLowerCase().endsWith('.csv') ? [] : [[tr('Buka sebagai proyek baru'), async () => { setTimeout(() => leave(() => go('apply_import', {as_new: true}, fresh))); }]]});
  } catch (x) { fail(x); }
};

// ---- Riwayat versi (F-02) ----------------------------------------------------------
const changeRows = p => p.jumlah ? `<p>${tr('{0} perbedaan{1}.', p.jumlah, p.jumlah > p.perubahan.length ? tr(', {0} yang pertama ditampilkan', p.perubahan.length) : '')}</p><table class="list"><thead><tr><th></th><th>${tr('Data')}</th><th>${tr('Lama')}</th><th>${tr('Baru')}</th></tr></thead><tbody>${p.perubahan.map(c => `<tr><td>${esc(cap(tr(c.jenis)))}</td><td>${esc(c.letak)}: ${esc(c.data)}</td><td>${esc(c.lama || '–')}</td><td>${esc(c.baru || '–')}</td></tr>`).join('')}</tbody></table>` : `<p>${tr('Isinya sama persis.')}</p>`;
async function versionsDialog() {
  grid.commit(); let L;
  const name = v => `${v.nama}, ${when(v.waktu).replace(/^\D/, x => x.toLowerCase())}`;
  const list = () => `<div class="ctl"><input type="text" id="v-n" placeholder="${tr('Nama versi, misalnya: Sebelum rapat')}" aria-label="${tr('Nama versi baru')}" style="width:280px"><button type="button" data-w="simpan">${ic('simpan')}${tr('Simpan versi sekarang')}</button></div>` +
    (L.length ? `<div style="max-height:30vh;overflow:auto"><table class="list"><thead><tr><th>${tr('Versi')}</th><th>${tr('Waktu')}</th><th></th></tr></thead><tbody>${L.map(v => `<tr><td>${v.otomatis ? `<span class="mute">${esc(v.nama)}</span>` : `<b>${esc(v.nama)}</b>`}${v.sama ? ` <span class="st terkini">${tr('sama dengan sekarang')}</span>` : ''}</td><td>${esc(when(v.waktu))}</td><td style="text-align:right;white-space:nowrap"><button type="button" data-w="lihat" data-id="${v.id}">${tr('Bandingkan')}</button> <button type="button" data-w="pulihkan" data-id="${v.id}"${v.sama ? ' disabled' : ''}>${tr('Pulihkan')}</button> <button type="button" class="f" data-w="hapus" data-id="${v.id}" aria-label="${tr('Hapus versi {0}', esc(v.nama))}" title="${tr('Hapus versi ini')}">×</button></td></tr>`).join('')}</tbody></table></div>
    <div class="ctl" style="margin-top:10px;border-top:1px solid var(--line)"><b>${tr('Yang berbeda')}</b><label>${tr('dari')}<select id="v-a">${opts(L.map(v => [v.id, name(v)]), L[0].id)}</select></label><label>${tr('ke')}<select id="v-b">${opts([['', tr('Keadaan sekarang')], ...L.map(v => [v.id, name(v)])], '')}</select></label></div><div id="v-d" style="max-height:28vh;overflow:auto"></div>` : `<p class="mute">${tr('Belum ada versi. Setiap kali proyek disimpan, satu versi dicatat otomatis.')}</p>`);
  const load = async () => { L = (await api('versions')).versions; };
  const act = async f => { const bd = f.querySelector('.bd'), er = f.querySelector('.er'), diff = async () => { const a = bd.querySelector('#v-a'); if (!a) return; const b = bd.querySelector('#v-b').value; bd.querySelector('#v-d').innerHTML = changeRows(await api('compare_versions', {a: +a.value, b: b ? +b : null})); };
    const redraw = async () => { await load(); bd.innerHTML = list(); await diff(); }, safe = fn => async e => { er.textContent = ''; try { await fn(e); } catch (x) { er.textContent = x.message; } };
    bd.onchange = safe(async e => { if (/^v-[ab]$/.test(e.target.id)) await diff(); });
    bd.onkeydown = e => { if (e.key === 'Enter' && e.target.id === 'v-n') { e.preventDefault(); bd.querySelector('[data-w=simpan]').click(); } };
    bd.onclick = safe(async e => { const b = e.target.closest('[data-w]'); if (!b) return; const id = +b.dataset.id, v = L.find(x => x.id === id);
      if (b.dataset.w === 'simpan') { take(await api('version', {do: 'simpan', name: bd.querySelector('#v-n').value})); await redraw(); refresh(); }
      if (b.dataset.w === 'lihat') { bd.querySelector('#v-a').value = id; bd.querySelector('#v-b').value = ''; await diff(); bd.querySelector('#v-d').scrollIntoView({block: 'nearest'}); }
      if (b.dataset.w === 'hapus') { if (b.dataset.sure) { take(await api('version', {do: 'hapus', id})); await redraw(); refresh(); } else { b.dataset.sure = 1; b.textContent = tr('Hapus?'); } }
      if (b.dataset.w === 'pulihkan') { $('#dlg').close(); go('version', {do: 'pulihkan', id}, () => say(tr("Versi '{0}' dipulihkan.", v.nama), false, [tr('Urungkan'), undo])); } });
    await diff().catch(x => { er.textContent = x.message; }); };
  try { await load(); } catch (e) { return fail(e); }
  dlg({title: tr('Riwayat versi'), wide: true, body: list(), ready: act});
}

// ---- Cari dan ganti (F-06) --------------------------------------------------------
function findDialog() {
  const ids = () => grid.rows.map(r => r.id), arg = v => ({text: v.text, scope: v.scope, scenario: ui.sc, ids: v.scope === 'tabel' ? ids() : []});
  dlg({title: tr('Cari dan ganti'), wide: true, label: tr('Ganti semua'), body: `<div class="fm">${field(tr('Cari'), 'text')}${field(tr('Ganti dengan'), 'new')}${choose(tr('Di'), 'scope', [...(T?.table.kind === 'data' && ui.view === 'data' ? [['tabel', tr('Tabel yang terbuka')]] : []), ['skenario', tr('Semua data {0}', own(ui.sc))], ['semua', tr('Semua skenario')]])}<small>${tr('Angka harus sama persis. Kata dicari juga di rumus, satuan, sumber, dan keterangan.')}</small></div><div id="hits" style="max-height:40vh;overflow:auto;margin-top:10px"></div>`,
    ready: (f, val) => { let t; const look = () => { clearTimeout(t); t = setTimeout(async () => { const v = val(), el = f.querySelector('#hits'); if (!v.text.trim()) { el.innerHTML = ''; return; } try { const d = await api('find', arg(v)); f.hits = d.hits; el.innerHTML = `<p>${tr('{0} ditemukan.', d.count)}</p>${d.hits.length ? `<table class="list"><tbody>${d.hits.map((x, i) => `<tr data-hit="${i}"><td><button type="button" class="link">${esc(x.place)}</button></td><td>${esc(own(x.scenario))}</td><td>${esc(x.field === 'text' ? tr('Nilai') : x.field === 'unit' ? tr('Satuan') : x.field === 'source' ? tr('Sumber') : x.field === 'note' ? tr('Keterangan') : cap(tr(x.field)))}</td><td>${esc(raw(x.value))}</td></tr>`).join('')}</tbody></table>` : ''}`; } catch (e) { el.textContent = e.message; } }, 150); }; f.elements.text.oninput = look; f.elements.scope.onchange = look; f.querySelector('#hits').onclick = e => { const r = e.target.closest('[data-hit]'); if (r) { $('#dlg').close(); visit(f.hits[r.dataset.hit]); } }; },
    ok: async v => { if (!v.text.trim()) throw new Error(tr('Isi dulu apa yang dicari.')); const d = await ask('replace', {...arg(v), new: v.new}); say(d.count ? tr('{0} isian diganti.', d.count) : tr('Tidak ada yang cocok.'), false, d.count ? [tr('Urungkan'), undo] : null); }});
}
const lookDialog = () => { const s = S.settings, sel = (l, k, L, now = s[k]) => `<label for="l-${k}">${l}</label><select id="l-${k}" data-look="${k}">${opts(L, now)}</select>`; dlg({title: tr('Tampilan'), body: `<div class="fm"><label for="l-bahasa">${tr('Bahasa')}</label><select id="l-bahasa">${opts([['id', 'Bahasa Indonesia'], ['en', 'English']], bhs.kode)}</select>${sel(tr('Bahasa berkas dan laporan'), 'bahasa_berkas', [['', tr('Ikuti bahasa layar')], ['id', 'Bahasa Indonesia'], ['en', 'English']])}<small>${tr('Dipakai untuk ekspor Excel dan CSV, serta laporan. Saat membuat laporan, bahasanya masih bisa dipilih lagi.')}</small>${sel(tr('Tema'), 'tema', [['terang', tr('Terang')], ['gelap', tr('Gelap')], ['sistem', tr('Ikuti Windows')]])}${sel(tr('Warna penanda'), 'aksen', [['hijau', tr('Hijau Divo')], ['biru', tr('Biru')], ['abu', tr('Abu-abu')]])}${sel(tr('Kepadatan'), 'kepadatan', [['rapat', tr('Rapat')], ['sedang', tr('Sedang')], ['lega', tr('Lega')]])}${sel(tr('Tanda desimal'), 'desimal', [['', tr('Ikuti bahasa')], [',', tr('Koma: 1.234,5')], ['.', tr('Titik: 1,234.5')]], s.desimal_pilihan)}<small>${tr('Dipakai untuk menampilkan dan membaca angka yang diketik atau ditempel.')}</small></div>`, ready: f => { f.onchange = e => { const k = e.target.dataset.look; if (e.target.id === 'l-bahasa') speak(e.target.value).then(() => { $('#dlg').close(); lookDialog(); }).catch(fail); if (k) set({[k]: e.target.value}).then(refresh); }; }}); };
const help = setupHelp({panel: panel.bantuan, screen: () => !S.open ? [tr('Halaman awal')] : ui.view === 'hasil' ? [tr('Hasil'), A.topic()] : ui.view === 'diagram' && ui.dv === 'pfd' ? [tr('Diagram'), tr('Gambar pabrik')] : [ui.view === 'data' && sectionOf(ui.node) === 'energi' ? tr('Pasokan energi') : tr(VIEWS[ui.view])], isOpen: () => !P().tutup.includes('bantuan'), open: () => togglePanel('bantuan', true), close: () => togglePanel('bantuan')});
const keysDialog = () => dlg({title: tr('Pintasan papan ketik'), body: `<table class="list"><tbody>${[['F1', tr('Bantuan untuk layar yang terbuka, atau untuk fungsi di sel ini')], ['Shift+F3', tr('Pilih fungsi untuk sel ini')], ['F9', tr('Hitung skenario yang datanya berubah')], ['Ctrl+S', tr('Simpan')], ['Ctrl+Z, Ctrl+Y', tr('Urungkan, ulangi')], ['Ctrl+H', tr('Cari dan ganti')], ['Ctrl+F', tr('Cari cabang di pohon')], [tr('F2 atau Enter'), tr('Ubah sel, atau nama cabang')], ['Delete', tr('Kosongkan sel, atau hapus cabang')], ['Ctrl+C, Ctrl+V', tr('Salin dan tempel blok, juga dari Excel')], ['Ctrl+R, Ctrl+D', tr('Isi ke kanan, isi ke bawah')], [tr('Shift+panah'), tr('Perluas pilihan')], [tr('Ctrl+1 sampai 8'), tr('Data, Diagram, Skenario, Stok, Perhitungan, Hasil, Dasbor, LCT')], [tr('Panah'), tr('Di Diagram: geser kotak yang dipilih')], ['Ctrl+A, Esc', tr('Di Diagram: pilih semua, batalkan pilihan')]].map(([a, b]) => `<tr><td style="white-space:nowrap"><b>${a}</b></td><td>${b}</td></tr>`).join('')}</tbody></table>`});

// ---- Beranda ---------------------------------------------------------------------
async function drawHome() {
  await loadHome(); if (!S.open) drawStart($('#beranda'), S, {logo: 'logo-terang.svg', tagline: TAGLINE, version: VERSION, when});
}
$('#beranda').onclick = e => {
  if (onHome(e, $('#beranda'), drawHome)) return;
  const g = a => e.target.closest(`[data-${a}]`)?.dataset[a], h = e.target.closest('[data-h0]')?.dataset.h0;
  if (h) return ({new: newProject, open: openDialog, import: () => $('#file').click(), learn: () => help.open('tutorial')})[h]();
  if (g('ex')) return openExample(g('ex'), chosen());
  if (g('op')) return openPath(g('op')); if (g('rec')) return go('recover', {id: g('rec')}, fresh); if (g('fg')) return go('forget', {path: g('fg')});
  if (g('dis')) { const r = S.recover.find(x => x.id === g('dis')); confirm_(tr('Buang pekerjaan?'), tr("Perubahan di '{0}' yang belum disimpan akan hilang dan tidak bisa dikembalikan.", r.nama), tr('Buang'), () => ask('discard', {id: r.id})); }
};

// ---- Menyegarkan layar -------------------------------------------------------------
const finance = setupFinance({S: () => S, ui, api, say, fail, opts, ask, saveAs, confirm: confirm_, run: () => run()});
function take(d) { if (d?.state) { const was = S.settings; S = d.state; if (was) S.settings = {...S.settings, panel: was.panel, ukuran: was.ukuran}; cleanPanels(); applySettings(); if (S.open && !scn(ui.sc)) ui.sc = firstSc(); if (S.open && !node(ui.node)) ui.node = 'proyek'; } return d; }
// Perintah yang mengubah sesuatu: jalankan, ambil keadaan baru, gambar ulang
async function go(name, args = {}, then) { try { await ask(name, args, then); return true; } catch (e) { fail(e); drawTree(); return false; } }
async function refresh() {
  if (S.open) {
    const [t, m] = await Promise.all([api('table', {branch: ui.node, scenario: ui.sc, tab: ui.tab, trl: ui.trl}), api('problems')]).catch(e => { fail(e); return []; });
    if (!t) return; T = t; M = m; ui.node = t.branch; ui.sc = t.scenario;
  }
  draw();
}
// Setiap bagian digambar sendiri: satu yang gagal tidak boleh mengosongkan sisanya
function draw() {
  $('#beranda').hidden = S.open; for (const s of ['#kiri', '#tengah']) $(s).hidden = !S.open;
  for (const f of [drawMenu, drawTool, drawZones, () => help.draw(), ...(S.open ? [drawTree, drawView, drawProps, drawMessages, drawChart] : [drawNav, drawHome]), drawFoot]) try { f(); } catch (e) { fail(e); }
}
function drawView() {
  drawNav();
  ({data: drawData, diagram: drawFlow, skenario: drawScenarios, stok: stock.draw, hitung: drawCalc, hasil: A.drawResult, dasbor: A.drawBoard, lct: () => lctView.draw(), keuangan: finance.draw})[ui.view]();
}
const redrawView = () => ui.view === 'diagram' ? drawFlow() : ui.view === 'stok' ? stock.resize() : ui.view === 'lct' ? null : ui.view === 'keuangan' ? finance.resize() : A.resize();
let seen = '';     // Stok dibuka pada teknologi yang sedang dipilih di pohon
function show(v) { if (v === 'stok' && ui.node !== seen) { seen = ui.node; if (seen?.startsWith('objek:Teknologi/')) stock.pick('teknologi:' + seen.slice(16)); } grid.commit(); $('#toast').hidden = true; ui.view = v; refresh(); }
function drawFoot() {
  const f = $('#foot'); if (!S.open) { f.innerHTML = `<span>${tr('Siap')}</span><span>${tr('Versi {0}', esc(VERSION))}</span>`; return; }
  const n = M.problems.filter(p => p.level === 'salah').length, j = S.job, s = j?.aktif ? tr('Menghitung {0} dari {1}', j.skenario.filter(x => !['menunggu', 'berjalan'].includes(x.status)).length + 1, j.skenario.length) : S.stale.length ? tr('{0} hasil usang', S.stale.length) : S.missing.length ? tr('{0} skenario belum dihitung', S.missing.length) : tr('Semua hasil terkini');
  f.innerHTML = `<button data-ft="hitung">${s}</button><button data-ft="pesan"${n ? ' class="salah"' : ''}>${n ? tr('{0} data salah', n) : tr('Data siap dihitung')}</button>${S.label ? `<span class="tanda" title="${tr('Tertulis di keterangan proyek')}">${esc(S.label)}</span>` : ''}${DEMO ? `<span>${tr('Demo, tidak disimpan')}</span>` : `<span>${S.dirty ? (S.autosaved ? tr('Belum disimpan, cadangan otomatis {0}', esc(when(S.autosaved, true))) : tr('Belum disimpan')) : S.path ? tr('Tersimpan') : tr('Belum ada perubahan')}</span><span>${esc(S.path || tr('Belum punya berkas'))}</span>`}`;
}
$('#foot').onclick = e => { const k = e.target.closest('[data-ft]')?.dataset.ft; if (k === 'hitung') show('hitung'); if (k === 'pesan') { if (['hasil', 'dasbor', 'diagram'].includes(ui.view)) show('data'); togglePanel('pesan', true); } };
const back = d => { const w = d.did.where || {}; if (w.branch && S.tree) { ui.node = w.branch; } if (w.scenario) ui.sc = w.scenario; };
const undo = () => { grid.close(); return go('undo', {}, d => { back(d); say(tr('Diurungkan: {0}', d.did.label)); }); };
const redo = () => { grid.close(); return go('redo', {}, d => { back(d); say(tr('Diulangi: {0}', d.did.label)); }); };

// ---- Kabar dari server: kemajuan hitung, simpan otomatis ----------------------------
let pinging = false, timer, misses = 0;
const lost = () => { $('#putus').hidden = false; };
async function poll() {
  clearTimeout(timer); if (pinging) return; pinging = true;
  try {
    const d = await api('ping'); misses = 0; $('#putus').hidden = true;
    if (S.open && d.job) { S.job = d.job; if (d.job.aktif) { drawJob(); drawFoot(); } }
    if (d.rev !== S.rev) {
      const was = S.job?.aktif || ui.watch, id = S.id; take(await api('state')); const lain = S.id !== id; if (lain) { if ($('#dlg').open) $('#dlg').close(); grid.close(); ui.edit = null; fresh(); } if (S.notice) say(S.notice, true);
      if (was && !S.job?.aktif && ui.watch) { ui.watch = false; const bad = S.job.skenario.filter(s => tone(s.status) === 'salah'), stop = S.job.skenario.some(s => s.status === 'dibatalkan'); if (stop) say(tr('Perhitungan dihentikan.')); else if (bad.length) { say(tr('{0} skenario perlu diperiksa.', bad.length), true, [tr('Lihat pesannya'), () => { ui.calc = 'riwayat'; show('hitung'); }]); if (bad.some(s => s.status === 'data salah')) { ui.calc = 'riwayat'; ui.view = 'hitung'; } } else { say(tr('Selesai dalam {0} detik.', num(S.job.detik, 2)), false, ['hasil', 'dasbor'].includes(ui.view) ? null : [tr('Lihat hasil'), () => show('hasil')]); } }
      if (lain || !grid.ed && !$('#dlg').open && !ui.edit && !document.activeElement?.closest?.('#p-properti,#p-bantuan,#fx')) await refresh(); else { M = await api('problems'); drawTool(); drawFoot(); }
    }
  } catch (e) { if (++misses > 1) lost(); } finally { pinging = false; clearTimeout(timer); timer = setTimeout(poll, S.job?.aktif ? 250 : 2000); }
}

addEventListener('keydown', e => {
  const x = e.ctrlKey || e.metaKey, k = e.key.toLowerCase(), typing = e.target.closest?.('input[type=text],input[type=search],textarea') && !e.target.readOnly;
  const did = f => { e.preventDefault(); f(); };
  if ($('#dlg').open) { if (x && ['r', 's', 'o'].includes(k)) e.preventDefault(); return; }
  if (e.key === 'F1') return did(helpHere);
  if (e.key === 'F3' && e.shiftKey) return did(() => S.open && ui.view === 'data' && openFx());
  if (e.key === 'F9') return did(() => S.open && !S.job?.aktif && run());
  if (e.key === 'Escape' && !$('#pop').hidden) return did(shut);
  if (e.key === 'Escape' && S.job?.aktif) return did(cancel);
  if (x && k === 's') return did(() => { document.activeElement?.blur?.(); save(e.shiftKey); });
  if (x && k === 'o') return did(openDialog);
  if (x && e.altKey && k === 'n') return did(newProject);
  if (x && k === 'h') return did(() => S.open && findDialog());
  if (x && k === 'f') return did(() => { if (S.open) { togglePanel('model', true); $('#q')?.focus(); } });
  if (x && /^[1-9]$/.test(k)) return did(() => S.open && show(Object.keys(VIEWS)[k - 1]));
  if (x && k === 'r') return e.preventDefault();
  if (typing) return;
  if (x && k === 'z' && !e.shiftKey) return did(() => S.undo && undo());
  if (x && (k === 'y' || k === 'z')) return did(() => S.redo && redo());
});
addEventListener('beforeunload', e => { if (S.open && S.dirty && $('#putus').hidden) e.preventDefault(); });
addEventListener('pagehide', bye);
addEventListener('error', e => { if (e.error) fail(e.error); }); addEventListener('unhandledrejection', e => fail(e.reason));
$('#pohon').onclick = () => { togglePanel('model', true); nodes.focus(); };
addEventListener('pageshow', e => { if (e.persisted) poll(); });
let rs; addEventListener('resize', () => { clearTimeout(rs); rs = setTimeout(() => { if (!S.settings) return; drawZones(); if (S.open) { if (ui.view === 'data' && T) drawTabs(); drawChart(); redrawView(); } else drawHome(); }, 120); });

const first = await api('state'); await language(first.state.settings.bahasa); take(first); drawPanelNames(); if (S.open) ui.sc = firstSc(); await refresh(); poll(); functions().then(() => S.open && ui.view === 'data' && drawFx()).catch(() => {}); if (S.notice) say(S.notice, true);
