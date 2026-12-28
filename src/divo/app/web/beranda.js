// Halaman awal: mulai bekerja di kiri, dan penjelajah contoh di kanan. Angka penjelajah adalah hasil hitung Divo untuk semua proyek contoh.
import {esc, num, ic, DEMO} from './dasar.js';
import {tr, bhs} from './bahasa.js';

// ---- Gambar alat, satu gaya: badan abu-abu, garis tepi gelap, hijau untuk bagian yang menekan emisi
const E = 'stroke="var(--al-tepi)" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round"';
const b = (d, f = 'badan') => `<path d="${d}" fill="var(--al-${f})" ${E}/>`, l = d => `<path d="${d}" fill="none" ${E}/>`;
const KILN = b('M9 60V13h15v47z') + l('M9 23h15M9 33h15M9 43h15') + b('M24 33l46 11v9L24 43z', 'gelap') + l('M36 36v9.500M50 39.300v9.500M63 42.400v9') + l('M40 47.500V60M57 51.500V60') + b('M69 41h13v19H69z');
const MILL = b('M12 60V20h12v40z') + l('M12 30h12') + b('M30 34h40v18H30z', 'gelap') + b('M26 31h6v24h-6zM68 31h6v24h-6z') + l('M40 34v18M50 34v18M60 34v18M29 55v5M71 55v5');
const ARC = b('M22 34h44l-5 22H27z', 'gelap') + b('M19 27h50v7H19z') + b('M31 8h5v19h-5zM41.500 8h5v19h-5zM52 8h5v19h-5z', 'panas') + l('M30 56v4M58 56v4');
const BLAST = b('M31 60l5-13-7-19 7-18h16l7 18-7 19 5 13z') + l('M29 28h30M36 47h16') + b('M66 60V26q5-6 10 0v34zM12 60V32q5-6 10 0v28z', 'gelap') + l('M66 36h10M12 42h10') + b('M37 50h14v4H37z', 'panas');
const TRAP = b('M71 60V12q6.500-6 13 0v48z', 'hijau') + l('M71 22h13M71 32h13');
const PANEL = (x, y, k = 1) => `<g transform="translate(${x} ${y}) scale(${k})">${b('M0 14L7 0h23l-7 14z', 'hijau') + l('M11.500 14L18.500 0M3.500 7h23')}</g>`;
const DRYER = b('M12 60V30h64v30z') + b('M20 37h48v15H20z', 'gelap') + l('M20 44.500h48M32 37v15M44 37v15M56 37v15') + b('M58 30V17h9v13z');
const CONVEYOR = b('M10 60v-8h68v8z', 'gelap') + `<g fill="var(--al-badan)" ${E}><circle cx="17" cy="56" r="3"/><circle cx="32" cy="56" r="3"/><circle cx="47" cy="56" r="3"/><circle cx="62" cy="56" r="3"/><circle cx="72" cy="56" r="3"/></g>` + b('M28 52V20h28v32z') + l('M28 29h28M35 52V39h14v13') + b('M12 52V42h11v10zM61 52V42h11v10z');
const BOILER = b('M14 56V32q0-7 7-7h42q7 0 7 7v24z') + l('M14 38h56') + b('M22 60v-4h8v4zM54 60v-4h8v4z', 'gelap') + b('M55 25V9h8v16z') + b('M22 43h18v9H22z', 'gelap');
const FLAME = (x, y, c = 'panas') => `<path d="M${x} ${y}q-6 6-3 10 1 2 3 2t3-2q2-4-3-10z" fill="var(--al-${c})" ${E}/>`;
const VESSEL = b('M30 60V18q0-9 14-9t14 9v42z') + l('M30 28h28M30 46h28M44 9V2') + b('M12 60V40h14v20z', 'gelap') + l('M26 46h4');
const ROLLS = b('M10 60V44h68v16z') + `<g fill="var(--al-gelap)" ${E}><circle cx="23" cy="34" r="10"/><circle cx="46" cy="34" r="10"/><circle cx="67" cy="36" r="8"/></g>` + l('M13 24q10 0 10 0L46 44l21-16h9');
const PLANT = b('M16 60V14h13v46z') + b('M36 60V24h12v36z', 'gelap') + b('M54 60V38h22v22z') + l('M16 26h13M16 40h13M36 36h12M29 46h7M48 50h6M22 14V7');
const TANK = b('M14 60V30q17-9 34 0v30z') + l('M14 42h34') + b('M56 60V38h20v22z', 'gelap') + l('M48 50h8M31 25v-9h35v22');
const BADGE = b('M66 22q0-13 17-15-1 15-17 15z', 'hijau');
const ART = {
  'Pengering uap': DRYER + l('M76 40h8v20'), 'Pengering pompa panas': DRYER + b('M22 30V14h26v16z', 'hijau') + l('M35 17v10M30 22h10'),
  'Lini pengolahan lama': CONVEYOR, 'Lini pengolahan hemat energi': CONVEYOR + b('M34 20v-9h16v9z', 'hijau'),
  'Jaringan listrik': l('M44 6L30 60M44 6l14 54M37 32h14M33.500 46h21M37 32l17.500 14M51 32L33.500 46') + b('M24 16h40v4H24zM28 25h32v4H28z', 'gelap') + l('M26 20v4M62 20v4M30 29v4M58 29v4M4 24q12 2 20-6M84 24q-12 2-20-6'),
  'Kontrak PLTS (PPA)': PANEL(6, 26, 1.1) + PANEL(44, 26, 1.1) + PANEL(6, 43, 1.1) + PANEL(44, 43, 1.1) + `<circle cx="70" cy="12" r="6" fill="var(--al-panas)" ${E}/>`,
  'PLTS atap': b('M10 60V34h68v26z') + l('M20 60V46h12v14M42 42h10v8H42zM60 42h10v8H60z') + PANEL(12, 20) + PANEL(44, 20),
  'Kogenerasi gas': b('M12 60V36h22v24z', 'gelap') + b('M34 56l0-16 24-6v28z') + b('M58 60V38h20v22z', 'gelap') + b('M64 38V12h8v26z') + FLAME(23, 40) + l('M42 38v20M50 36v24'),
  'Boiler batu bara': BOILER + `<path d="M24 52q3-6 7-4 5-1 7 4z" fill="var(--al-tepi)"/>`, 'Boiler gas': BOILER + FLAME(31, 41), 'Boiler biomassa': BOILER + FLAME(31, 41) + b('M66 60q0-12 16-14-1 14-16 14z', 'hijau'),
  'Pompa panas uap': b('M12 60V28h64v32z') + `<circle cx="31" cy="44" r="11" fill="var(--al-gelap)" ${E}/>` + l('M31 33v22M20 44h22M23 36l16 16M39 36L23 52') + b('M50 35h19v18H50z', 'hijau') + l('M50 41h19M50 47h19'),
  'Kiln lama': KILN, 'Kiln efisien': KILN + b('M26 26V9h8v17z', 'hijau'), 'Kiln dengan CCS': `<g transform="translate(-6)">${KILN}</g><g transform="translate(17.500 0) scale(.8 1)">${TRAP}</g>`,
  'Semen klinker tinggi': MILL, 'Semen klinker rendah': MILL + b('M44 26V11h13v15l-6.500 7z', 'hijau'),
  'Pembangkit panas buang': b('M12 60V28l22-8v40z') + b('M34 60V34h42v26z', 'gelap') + `<circle cx="55" cy="47" r="8.500" fill="var(--al-hijau)" ${E}/>` + l('M55 38.500v17M46.500 47h17') + l('M20 34v18M27 32v20'),
  'Tanur tinggi': BLAST, 'Tanur tinggi dengan CCS': `<g transform="translate(-9)">${BLAST}</g>${TRAP}`,
  'Tanur reduksi langsung': b('M34 60l5-9-7-8V8h24v35l-7 8 5 9z') + l('M32 18h24M32 31h24') + b('M12 60V38h12v22z', 'hijau') + l('M24 44h8M56 24h14v36'),
  'Konverter oksigen': b('M27 26l8-9h18l8 9v20q0 10-17 10T27 46z', 'gelap') + l('M44 4v24M27 34h34') + b('M38 16h12v4H38z', 'panas') + b('M16 32h11v7H16zM61 32h11v7H61z') + l('M21 39v21M67 39v21'),
  'Busur listrik skrap': ARC, 'Busur listrik besi spons': ARC + b('M70 24V8h12v16l-6 6z', 'hijau'),
  // pulp dan kertas, amonia, tekstil, minuman
  'Digester pulp': VESSEL, 'Digester hemat energi': VESSEL + BADGE, 'Mesin kertas': ROLLS, 'Mesin kertas hemat energi': ROLLS + BADGE,
  'Pabrik amonia gas': PLANT, 'Pabrik amonia hemat energi': PLANT + BADGE, 'Pabrik amonia dengan CCS': `<g transform="translate(-9)">${PLANT}</g>${TRAP}`, 'Pabrik amonia hidrogen hijau': PLANT + PANEL(8, 2),
  'Pabrik asam nitrat': PLANT, 'Pabrik asam nitrat dengan katalis N2O': PLANT + BADGE,
  'Pemintalan': ROLLS, 'Pemintalan efisien': ROLLS + BADGE, 'Pencelupan dan penyelesaian': TANK, 'Pencelupan hemat air': TANK + BADGE,
  'Pengolahan minuman': TANK, 'Pengolahan minuman hemat energi': TANK + BADGE,
  'Pembangkit gas tanur': b('M14 60V24h26v36z') + b('M40 60V36h36v24z', 'gelap') + l('M14 34h26M14 44h26') + `<path d="M59 39l-7 10h5l-2 8 8-11h-5z" fill="var(--al-panas)" ${E}/>`};
const PUFF = '<g class="asap"><circle cx="0" cy="0" r="5"/><circle cx="6" cy="-7" r="7"/><circle cx="-3" cy="-15" r="9"/></g>';

let D = null, at = {ex: 'semen', sc: '', y: 0}, playing = 0;
let W = 600, H = 226;
const L = 46, R = 12, TOP = 14, BOT = 24;
const cur = () => D[at.ex], run = () => cur().skenario[at.sc], years = () => { const [a, z] = cur().tahun; return Array.from({length: z - a + 1}, (_, i) => a + i); };

const own = n => bhs.kode === 'en' ? D.inggris[n] ?? n : n;      // nama di proyek contoh ikut berbahasa Inggris
export async function load() { D ||= await (await fetch('contoh.json')).json(); if (!at.sc) pick('semen'); }
function pick(ex) { at.ex = ex; at.sc = Object.keys(cur().skenario)[3]; at.y = 15; }

function plant() {
  const c = cur(), r = run(), top = Math.max(...Object.values(c.skenario).flatMap(s => Object.values(s.co2).flat()));
  return Object.entries(c.proses).map(([p, list]) => { const all = list.reduce((a, n) => a + r.teknologi[n][at.y], 0);
    return `<div class="pr" style="flex:${list.length}"><div class="als">${list.map(n => { const v = r.teknologi[n][at.y], part = all ? v / all : 0, co = Math.max(0, r.co2[n]?.[at.y] || 0), k = Math.sqrt(co / top);
      return `<div class="al${part < .005 ? ' mati' : ''}"><svg viewBox="2 -28 86 88.800" preserveAspectRatio="xMidYMax meet" aria-hidden="true"><g transform="translate(17 8) scale(${(.25 + k).toFixed(2)})" opacity="${co ? 1 : 0}">${PUFF}</g>${ART[n] ?? PLANT}</svg><div class="ket"><div class="lv"><i style="width:${(part * 100).toFixed(1)}%"></i></div><b>${num(part * 100, 2)}%</b><span>${esc(own(n))}</span></div></div>`; }).join('')}</div><h3>${esc(own(p))}</h3></div>`; }).join('');
}
function chart() {
  const c = cur(), Y = years(), all = Object.values(c.skenario).flatMap(s => s.emisi), max = Math.max(...all) * 1.06, x = i => L + i * (W - L - R) / (Y.length - 1), y = v => TOP + (1 - v / max) * (H - TOP - BOT);
  const step = [10, 20, 50, 100, 200, 500, 1000].find(q => max / q <= 5), line = s => s.emisi.map((v, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)} ${y(v).toFixed(1)}`).join('');
  const names = Object.keys(c.skenario).sort((a, z) => (a === at.sc) - (z === at.sc)), e = run().emisi;
  return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(tr('Emisi setiap skenario, {0} sampai {1}', Y[0], Y.at(-1)))}">
  ${Array.from({length: Math.floor(max / step) + 1}, (_, i) => `<path class="gr" d="M${L} ${y(i * step)}H${W - R}"/><text class="m" x="${L - 7}" y="${y(i * step) + 4}" text-anchor="end">${num(i * step)}</text>`).join('')}
  ${Y.map((v, i) => v % 5 ? '' : `<text class="m" x="${x(i)}" y="${H - 6}" text-anchor="${i === Y.length - 1 ? 'end' : 'middle'}">${v}</text>`).join('')}
  <path class="isi" d="${line(run())}L${x(Y.length - 1)} ${y(0)}L${x(0)} ${y(0)}Z"/>${names.map(n => `<path class="gs${n === at.sc ? ' on' : ''}" data-s="${esc(n)}" d="${line(c.skenario[n])}"/>`).join('')}
  <path class="th" d="M${x(at.y)} ${TOP - 6}V${H - BOT}"/><circle class="tt" cx="${x(at.y)}" cy="${y(e[at.y])}" r="5.500"/></svg>`;
}
function words() {
  const c = cur(), e = run().emisi, d = e[at.y] / e[0] - 1, y = years()[at.y];
  const how = Math.abs(d) < .005 ? tr('sama dengan {0}', c.tahun[0]) : d < 0 ? tr('turun {0}% dari {1}', num(-d * 100, 2), c.tahun[0]) : tr('naik {0}% dari {1}', num(d * 100, 2), c.tahun[0]);
  return `<output>${y}</output><p><b>${num(e[at.y], 3)} ${esc(c.satuan)}</b> ${at.y ? how : tr('emisi awal')}${c.pasar ? `<small>${tr('Scope 1 dan 2, berbasis pasar')}</small>` : ''}</p>`;
}
function redraw(root) {
  const q = k => root.querySelector(k);
  q('.pabrik').innerHTML = plant(); W = Math.max(320, q('.kurva').clientWidth); H = Math.max(200, Math.min(340, innerHeight - 512)); q('.kurva').innerHTML = chart(); q('.kata').innerHTML = words();
  q('#h-th').value = at.y; q('#h-th').setAttribute('aria-valuetext', years()[at.y]);
  root.querySelectorAll('[data-hs]').forEach(x => x.setAttribute('aria-pressed', x.dataset.hs === at.sc));
  q('[data-putar]').innerHTML = `${ic(playing ? 'henti' : 'hitung')}${playing ? tr('Berhenti') : tr('Putar')}`;
}
const stop = root => { clearInterval(playing); playing = 0; if (root) redraw(root); };

export function drawHome(el, S, {logo, tagline, version, when, langs}) {
  stop();
  const name = p => p.split(/[\\/]/).pop().replace(/\.divo$/i, ''), c = cur();
  const start = (k, icon, text, sub, main) => `<button data-h0="${k}"${main ? ' class="utama"' : ''}>${ic(icon)}<span><b>${text}</b><small>${sub}</small></span></button>`;
  el.innerHTML = `<aside><h1><img src="${logo}" alt="Divo"></h1><p class="slogan">${tagline}</p>
  <nav aria-label="${tr('Mulai')}">${start('new', 'baru', tr('Proyek baru'), tr('Beri nama dan tahunnya, lalu isi'), true)}${DEMO ? '' : start('open', 'buka', tr('Buka proyek'), tr('Berkas .divo di komputer ini')) + start('import', 'impor', tr('Mulai dari Excel'), tr('Template Divo yang sudah diisi'))}${start('learn', 'acuan', tr('Tutorial'), tr('Model pertama, langkah demi langkah'))}</nav>
  ${DEMO ? '' : `<h2>${tr('Proyek terakhir')}</h2>${S.recent.length ? `<ul>${S.recent.map(r => `<li><button data-op="${esc(r.path)}"${r.ada ? '' : ' disabled'} title="${esc(r.path)}"><b>${esc(r.name)}</b><small>${r.ada ? esc(r.path) : tr('Tidak ditemukan')}</small></button><button class="x" data-fg="${esc(r.path)}" title="${tr('Hapus dari daftar')}" aria-label="${esc(tr('Hapus {0} dari daftar', r.name))}">×</button></li>`).join('')}</ul>` : `<p class="kosong">${tr('Proyek yang Anda simpan muncul di sini.')}</p>`}`}</aside>
  <div class="isi-h">${S.recover.length ? `<section class="pulih"><h2>${tr('Pekerjaan yang belum disimpan')}</h2>${S.recover.map(r => `<div><span><b>${esc(r.nama)}</b> <small>${tr('Terakhir diubah {0}', esc(when(r.waktu)))}${r.berkas ? tr(', dari {0}', esc(name(r.berkas))) : tr(', belum pernah disimpan')}</small></span><button class="pokok" data-rec="${r.id}">${tr('Pulihkan')}</button><button data-dis="${r.id}">${tr('Buang')}</button></div>`).join('')}</section>` : ''}
  <section class="jelajah"><header><h2>${tr('Jelajahi contoh')}</h2><div class="pilih" role="group" aria-label="${tr('Contoh')}">${S.examples.map(x => `<button data-he="${esc(x.key)}" aria-pressed="${x.key === at.ex}">${esc(x.name)}</button>`).join('')}</div><button class="pokok" data-ex="${at.ex}">${tr('Buka contoh ini')}</button></header>
  <p class="mute">${tr('Pilih skenario, lalu geser tahunnya. Pabriknya berubah menurut hasil hitung Divo; datanya ilustrasi.')}</p>
  <div class="pabrik"></div>
  <div class="bawah-h"><div class="kiri-h"><div class="kata" aria-live="polite"></div><button data-putar></button></div><div class="grafik-h"><div class="kurva"></div><input type="range" id="h-th" min="0" max="${years().length - 1}" step="1" aria-label="${tr('Tahun')}"></div>
  <div class="daftar-h" role="group" aria-label="${tr('Skenario')}">${Object.keys(c.skenario).map(n => `<button data-hs="${esc(n)}">${esc(own(n))}</button>`).join('')}</div></div></section></div>`;
  redraw(el);
  el.oninput = e => { if (e.target.id === 'h-th') { at.y = +e.target.value; stop(el); } };
  const k = el.querySelector('.kurva'), move = e => { const r = k.getBoundingClientRect(), n = years().length - 1, i = Math.round(((e.clientX - r.left) * W / r.width - L) / (W - L - R) * n); at.y = Math.max(0, Math.min(n, i)); stop(el); };
  k.onpointerdown = e => { const s = e.target.closest('[data-s]'); if (s) at.sc = s.dataset.s; move(e); k.setPointerCapture(e.pointerId); };
  k.onpointermove = e => { if (e.buttons) move(e); };
  el.onpointerover = e => { const n = e.target.closest('[data-hs]')?.dataset.hs; k.querySelectorAll('.gs').forEach(p => p.classList.toggle('lihat', p.dataset.s === n)); };
}
// Tindakan milik penjelajah; true bila sudah ditangani
export function onHome(e, el, again) {
  const g = a => e.target.closest(`[data-${a}]`)?.dataset[a];
  if (g('he')) { pick(g('he')); again(); return true; }
  if (g('hs')) { at.sc = g('hs'); redraw(el); return true; }
  if (e.target.closest('[data-putar]')) {
    if (playing) { stop(el); return true; }
    if (at.y >= years().length - 1) at.y = 0;
    playing = setInterval(() => { if (!el.isConnected || el.hidden || at.y >= years().length - 1) return stop(el); at.y++; redraw(el); }, 220); redraw(el); return true;
  }
  return false;
}
export const chosen = () => own(at.sc);
