// Gambar analisis sebagai SVG: batang mendatar, Sankey, kurva abatement, dan gambar siap simpan.
// Dipakai layar Hasil, dasbor, ekspor, dan halaman laporan, jadi tidak tahu apa-apa tentang aplikasinya.
import {tr} from './bahasa.js';
import {esc, num} from './dasar.js';
import {plot, fold, ticks} from './grafik.js';

const C = i => i >= 0 && i < 8 ? `var(--s${i})` : 'var(--sx)';
const pen = document.createElement('canvas').getContext('2d');
export const wide = (t, size = 12, bold = false) => { pen.font = `${bold ? '600 ' : ''}${size}px "Segoe UI",Arial,sans-serif`; return pen.measureText(t).width; };
export const cut = (t, max, size = 12) => { if (wide(t, size) <= max) return t; let n = t.length; while (n > 1 && wide(t.slice(0, n) + '…', size) > max) n--; return t.slice(0, n).trimEnd() + '…'; };
const svg = (W, H, label, inside) => `<svg width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(label)}" font-family="Segoe UI,Arial,sans-serif" font-size="12">${inside}</svg><div class="tip" hidden></div>`;
const legend = list => `<div class="leg">${list.map(([c, t, line]) => `<span><i style="background:${c}${line ? ';height:2px' : ''}"></i>${esc(t)}</span>`).join('')}</div>`;

// Nama panjang dipecah menjadi paling banyak dua baris
export const broken = (t, max) => { const W = t.split(' '); let a = W.shift(); while (W.length && wide(a + ' ' + W[0]) <= max) a += ' ' + W.shift(); return (W.length ? [a, W.join(' ')] : [a]).map(x => cut(x, max)); };
// Keterangan yang muncul di dekat penunjuk. `find(e)` mengembalikan HTML atau null
function hover(el, find) {
  const s = el.querySelector('svg'), tip = el.querySelector('.tip');
  s.onpointermove = e => {
    const h = find(e); tip.hidden = !h; if (!h) return; tip.innerHTML = h;
    tip.style.left = Math.max(2, e.clientX + 14 + tip.offsetWidth > innerWidth - 4 ? e.clientX - tip.offsetWidth - 12 : e.clientX + 14) + 'px';
    tip.style.top = Math.max(2, Math.min(e.clientY + 12, innerHeight - tip.offsetHeight - 4)) + 'px';
  };
  s.onpointerleave = () => { tip.hidden = true; find(null); };
}
const lines = rows => `<table>${rows.map(([a, b]) => `<tr><td>${a}</td><td>${b}</td></tr>`).join('')}</table>`;

// ---- Batang mendatar bertumpuk: biaya per teknologi, atau selisih per skenario
export function hbars(el, {rows, parts, unit, line = null, lineLabel = '', title = '', total = tr('Jumlah')}) {
  if (!rows.length) { el.innerHTML = `<p class="empty">${tr('Belum ada angka untuk digambar.')}</p>`; return; }
  const W = Math.max(250, el.clientWidth || 640), many = rows.some(r => r.sub), RH = many ? 38 : 30;
  const side = Math.min(W * .36, Math.max(...rows.map(r => Math.max(wide(r.n, 12, true), wide(r.sub || '', 11)))) + 14), right = 66, own = wide(unit) > side - 24 ? 17 : 0, top = (line === null ? 26 : 42) + own, H = top + rows.length * RH + 8;      // satuan yang panjang mendapat barisnya sendiri
  const ends = rows.map(r => { let a = 0, b = 0; parts.forEach(p => { const v = r.parts[p] || 0; v > 0 ? a += v : b += v; }); return [a, b]; });
  let lo = Math.min(0, ...ends.map(e => e[1])), hi = Math.max(0, line || 0, ...ends.map(e => e[0])); if (lo === hi) hi = 1;
  const T = ticks(lo, hi, Math.max(3, Math.floor((W - side - right) / 90))); lo = T[0]; hi = T.at(-1);
  const X = v => side + (v - lo) / (hi - lo) * (W - side - right);
  let g = '', ends_ = '';
  let tail = -99;      // angka sumbu yang akan bertabrakan dilewati
  for (const v of T) { const t = num(v, 4), w = wide(t) / 2, ok = X(v) - w > tail + 8; if (ok) tail = X(v) + w; g += `<path d="M${X(v)} ${top - 4}V${H - 6}" stroke="var(--grid)"/>${ok ? `<text x="${X(v)}" y="${top - 9}" text-anchor="middle" class="m">${t}</text>` : ''}`; }
  g += `<text x="0" y="${own ? 11 : top - 9}" class="m">${esc(unit)}</text>`;
  rows.forEach((r, i) => {
    const y = top + i * RH, mid = y + RH / 2, sum = r.total ?? parts.reduce((a, p) => a + (r.parts[p] || 0), 0); let a = 0, b = 0;
    g += `<g data-i="${i}"${r.dim ? ' opacity=".62"' : ''}><rect x="0" y="${y}" width="${W}" height="${RH}" fill="transparent"/>`;
    g += r.same ? '' : `<text x="0" y="${r.sub ? mid - 3 : mid + 4}" font-weight="600">${esc(cut(r.n, side - 12))}</text>`;
    if (r.sub) g += `<text x="0" y="${r.same ? mid + 4 : mid + 12}" class="m" font-size="11">${esc(cut(r.sub, side - 12, 11))}</text>`;
    parts.forEach((p, j) => { const v = r.parts[p] || 0; if (!v) return; const s = v > 0 ? a : b, e = s + v; v > 0 ? a = e : b = e; g += `<rect x="${Math.min(X(s), X(e))}" y="${mid - 8}" width="${Math.max(.5, Math.abs(X(e) - X(s)))}" height="16" fill="${C(j)}" stroke="var(--panel)" stroke-width="1.5"/>`; });
    if (b < 0) g += `<path d="M${X(sum)} ${mid - 11}V${mid + 11}" stroke="var(--ink)" stroke-width="2"/>`;
    g += '</g>'; ends_ += `<text x="${X(Math.max(a, 0)) + 6}" y="${mid + 4}" stroke="var(--panel)" stroke-width="4" paint-order="stroke"${r.dim ? ' opacity=".7"' : ''}>${num(sum, 3)}</text>`;
  });
  g += `<path d="M${X(0)} ${top - 4}V${H - 6}" stroke="var(--axis)"/>`;
  if (line !== null) { const x = X(line), t = `${lineLabel} ${num(line, 3)}`, w = wide(t); g += `<path d="M${x} ${top - 22}V${H - 6}" stroke="var(--ink)" stroke-dasharray="5 4"/><text x="${Math.max(0, Math.min(W - w, x - w / 2))}" y="${top - 30}">${esc(t)}</text>`; }
  g += ends_; const neg = ends.some(e => e[1] < 0);
  el.innerHTML = legend([...parts.map((p, j) => [C(j), p]), ...(neg ? [['var(--ink)', total, true]] : [])]) + svg(W, H, tr('Grafik {0} dalam {1}', title, unit), g);
  hover(el, e => { const i = e?.target.closest?.('[data-i]')?.dataset.i; if (i === undefined) return null; const r = rows[i];
    return `<b>${esc(r.n)}</b> ${esc(r.sub || '')}${lines([...parts.filter(p => r.parts[p]).map(p => [`<i style="background:${C(parts.indexOf(p))}"></i> ${esc(p)}`, num(r.parts[p])]), [`<b>${esc(total)}</b>`, `<b>${num(r.total ?? parts.reduce((a, p) => a + (r.parts[p] || 0), 0))}</b>`]])}${esc(unit)}`; });
}

// ---- Tornado: seberapa jauh satu ukuran bergeser saat tiap angka ditaruh di batas bawah (atas) atau atas (bawah)
export function tornado(el, {rows, base, unit, title = '', low = '', high = ''}) {
  if (!rows.length) { el.innerHTML = `<p class="empty">${tr('Tidak ada angka yang mengubah ukuran ini.')}</p>`; return; }
  const W = Math.max(320, el.clientWidth || 640), RH = 34, top = 40, H = top + rows.length * RH + 6, mark = r => (r.changed ? ' ◆' : '') + (r.broken ? ' ✕' : '');
  const side = Math.min(W * .4, Math.max(...rows.map(r => wide(r.n + mark(r), 12, true))) + 14), room = 62;      // tempat angka selisih di ujung batang
  let lo = Math.min(base, ...rows.flatMap(r => [r.lo, r.hi])), hi = Math.max(base, ...rows.flatMap(r => [r.lo, r.hi])); if (lo === hi) { lo -= 1; hi += 1; }
  const x0 = side + room, x1 = Math.max(x0 + 60, W - room), T = ticks(lo, hi, Math.max(2, Math.floor((x1 - x0) / 90)));
  lo = Math.min(lo, T[0]); hi = Math.max(hi, T.at(-1));
  const X = v => x0 + (v - lo) / (hi - lo) * (x1 - x0), delta = v => (v >= base ? '+' : '−') + num(Math.abs(v - base), 3);
  let g = '', ends = '', tail = -99;
  for (const v of T) { const t = num(v, 4), w = wide(t) / 2, ok = X(v) - w > tail + 8; if (ok) tail = X(v) + w; g += `<path d="M${X(v)} ${top - 4}V${H - 6}" stroke="var(--grid)"/>${ok ? `<text x="${X(v)}" y="${top - 9}" text-anchor="middle" class="m">${t}</text>` : ''}`; }
  g += `<text x="0" y="12" class="m">${esc(unit)}</text>`;
  rows.forEach((r, i) => {
    const y = top + i * RH;
    g += `<g data-i="${i}"><rect x="0" y="${y}" width="${W}" height="${RH}" fill="transparent"/><text x="0" y="${y + RH / 2 + 4}" font-weight="600">${esc(cut(r.n, side - 12 - wide(mark(r), 12, true), 12))}${mark(r)}</text>`;
    [r.lo, r.hi].forEach((v, j) => {
      const top_ = y + 5 + j * 13, a = X(Math.min(base, v)), w = Math.abs(X(v) - X(base)), left = v < base;
      if (w < .5) return;
      g += `<rect x="${a}" y="${top_}" width="${w}" height="11" fill="${C(j)}"/>`;
      ends += `<text x="${left ? a - 4 : a + w + 4}" y="${top_ + 9.5}"${left ? ' text-anchor="end"' : ''} font-size="11">${delta(v)}</text>`;
    });
    g += '</g>';
  });
  g += `<path d="M${X(base)} ${top - 4}V${H - 6}" stroke="var(--ink)" stroke-width="1"/>${ends}`;
  const t = `${tr('Tanpa perubahan')} ${num(base, 4)}`, w = wide(t, 11); g += `<text x="${Math.max(0, Math.min(W - w, X(base) - w / 2))}" y="${top - 24}" font-size="11">${esc(t)}</text>`;
  el.innerHTML = legend([[C(0), low], [C(1), high]]) + svg(W, H, tr('Grafik {0} dalam {1}', title, unit), g);
  hover(el, e => { const i = e?.target.closest?.('[data-i]')?.dataset.i; if (i === undefined) return null; const r = rows[i];
    return `<b>${esc(r.n)}</b>${lines([[`<i style="background:${C(0)}"></i> ${esc(r.loAt)}`, `${num(r.lo)} (${delta(r.lo)})`], [`<i style="background:${C(1)}"></i> ${esc(r.hiAt)}`, `${num(r.hi)} (${delta(r.hi)})`]])}${esc(unit)}`; });
}

// ---- Menata simpul ke kolom, juga bila rantainya berputar (panas buang menjadi listrik)
export function layers(ids, links) {
  const out = new Map(ids.map(i => [i, []])), into = new Map(ids.map(i => [i, 0])); links.forEach(l => { out.get(l.a).push(l); into.set(l.b, into.get(l.b) + 1); });
  const state = new Map(), order = [];
  const visit = i => { state.set(i, 1); for (const l of out.get(i)) { const s = state.get(l.b); if (s === 1) l.back = true; else if (!s) visit(l.b); } state.set(i, 2); order.unshift(i); };
  [...ids].sort((a, b) => (into.get(a) ? 1 : 0) - (into.get(b) ? 1 : 0)).forEach(i => state.get(i) || visit(i));
  const at = new Map(ids.map(i => [i, 0]));
  for (const i of order) for (const l of out.get(i)) if (!l.back) at.set(l.b, Math.max(at.get(l.b), at.get(i) + 1));
  // Sumber digeser mendekati pemakainya, supaya garisnya pendek
  for (const i of ids) if (!links.some(l => l.b === i && !l.back)) { const L = out.get(i).filter(l => !l.back).map(l => at.get(l.b)); if (L.length) at.set(i, Math.min(...L) - 1); }
  return at;
}
// Urutan dalam kolom: rata-rata letak tetangganya, beberapa putaran. `size` tinggi simpul, `gap` jarak
export function arrange(cols, links, size, gap, H) {
  const y = new Map(), mid = i => y.get(i) + size(i) / 2;
  const place = L => { const all = L.reduce((a, i) => a + size(i), 0) + gap * (L.length - 1); let at = Math.max(0, (H - all) / 2); L.forEach(i => { y.set(i, at); at += size(i) + gap; }); };
  cols.forEach(place);
  const settle = L => { L.sort((a, b) => y.get(a) - y.get(b)); let at = 0; for (const i of L) { if (y.get(i) < at) y.set(i, at); at = y.get(i) + size(i) + gap; } at = H; for (const i of [...L].reverse()) { if (y.get(i) + size(i) > at) y.set(i, at - size(i)); at = y.get(i) - gap; } };
  for (let k = 0; k < 24; k++) for (const [L, from, to] of (k % 2 ? [...cols].reverse().map(L => [L, 'b', 'a']) : cols.map(L => [L, 'a', 'b']))) {
    for (const i of L) { const N = links.filter(l => !l.back && l[to] === i), w = N.reduce((a, l) => a + (l.v || 1), 0); if (w) y.set(i, y.get(i) + (N.reduce((a, l) => a + mid(l[from]) * (l.v || 1), 0) / w - mid(i)) * .7); }
    settle(L);
  }
  return y;
}

// ---- Sankey (R-09): lebar pita sebanding dengan jumlahnya
const LAST = /^(hilang|salur|lebih|minta:)/;
// `move(id, [x, y])` dan `open(isi)` hanya ada di Hasil: kotaknya bisa digeser, dan kotak atau pita yang diklik membuka rinciannya.
// Letaknya disimpan sebagai bagian dari lebar dan tinggi (0 sampai 1), supaya tetap cocok di dasbor dan laporan
export function sankey(el, d, {height = 380, title = '', move = null, open = null} = {}) {
  if (!d.links.length) { el.innerHTML = `<p class="empty">${tr('Tidak ada aliran di tahun ini.')}</p>`; return; }
  const W = Math.max(420, el.clientWidth || 720), links = d.links.map(l => ({...l, back: false})), N = new Map(d.nodes.map(n => [n.id, n])), at = layers(d.nodes.map(n => n.id), links);
  const max = Math.max(...at.values(), 1); d.nodes.forEach(n => LAST.test(n.id) && at.set(n.id, Math.max(max, at.get(n.id))));
  const cols = [...Array(Math.max(...at.values()) + 1)].map((_, i) => d.nodes.filter(n => at.get(n.id) === i).map(n => n.id)).filter(c => c.length);
  const back = links.filter(l => l.back), bw = 13, pad = 24, top = 18;
  // Tinggi untuk pita yang memutar balik ikut diperhitungkan, jadi semuanya tetap muat
  const load = Math.max(...cols.map(c => c.reduce((a, i) => a + N.get(i).v, 0))) + back.reduce((a, l) => a + l.v, 0), gaps = Math.max(...cols.map(c => c.length - 1)) * pad + (back.length ? 12 * back.length + 8 : 0);
  const k = Math.max(1e-12, (height - top - 6 - gaps) / load * Math.min(1, d.total && d.peak ? d.total / d.peak : 1)), size = i => Math.max(1.5, N.get(i).v * k), below = back.reduce((a, l) => a + l.v * k + 12, back.length ? 8 : 0), y = arrange(cols, links, size, pad, height - top - 6 - below);
  const right = 4 + Math.min(W * .22, Math.max(...cols.at(-1).map(i => wide(N.get(i).name)))), X = i => { const c = cols.findIndex(c => c.includes(i)); return cols.length < 2 ? 0 : c * (W - right - bw - 6) / (cols.length - 1); }, flows = [...new Set(d.order || d.links.map(l => l.flow).filter(Boolean))], tint = f => f ? C(flows.indexOf(f)) : 'var(--sx)';
  const mid = i => y.get(i) + size(i) / 2, port = {a: new Map(), b: new Map()};
  for (const [side, other] of [['a', 'b'], ['b', 'a']]) for (const n of d.nodes) { let p = top + y.get(n.id); links.filter(l => l[side] === n.id).sort((p, q) => (p.back ? 1e9 : 0) - (q.back ? 1e9 : 0) || mid(p[other]) - mid(q[other])).forEach(l => { port[side].set(l, p + l.v * k / 2); p += l.v * k; }); }
  const wideX = Math.max(1, W - right - bw - 6), freeY = i => Math.max(1, height - top - 6 - size(i)), pos = new Map(d.nodes.map(n => [n.id, [X(n.id), top + y.get(n.id)]])), put = new Set();
  const place = (i, x, y) => { const n = pos.get(i), dy = y - n[1]; n[0] = x; n[1] = y; put.add(i); links.forEach(l => { if (l.a === i) port.a.set(l, port.a.get(l) + dy); if (l.b === i) port.b.set(l, port.b.get(l) + dy); }); }, inside = v => Math.min(1, Math.max(0, v));
  for (const [i, [fx, fy]] of Object.entries(d.letak || {})) if (pos.has(i)) place(i, inside(fx) * wideX, top + inside(fy) * freeY(i));
  const make = () => {
  let g = '', lane = height - below + 2;
  links.forEach((l, i) => {
    const x0 = pos.get(l.a)[0] + bw, x1 = pos.get(l.b)[0], y0 = port.a.get(l), y1 = port.b.get(l), w = Math.max(1, l.v * k), c = (x0 + x1) / 2; let p;
    if (put.has(l.a) || put.has(l.b)) { const r = x1 > x0 + 20 ? (x1 - x0) / 2 : Math.max(46, 16 + w); p = `M${x0} ${y0}C${x0 + r} ${y0} ${x1 - r} ${y1} ${x1} ${y1}`; if (l.back) lane += w + 12; }
    else if (l.back) { const r = Math.min(46, 16 + w), yb = lane + w / 2; lane += w + 12; p = `M${x0} ${y0}C${x0 + r} ${y0} ${x0 + r} ${yb} ${x0} ${yb}H${x1}C${x1 - r} ${yb} ${x1 - r} ${y1} ${x1} ${y1}`; }
    else p = `M${x0} ${y0}C${c} ${y0} ${c} ${y1} ${x1} ${y1}`;
    g += `<path data-l="${i}" d="${p}" fill="none" stroke="${tint(l.flow)}" stroke-width="${w}" stroke-opacity=".42"/>`;
  });
  const lastCol = cols.length - 1;
  d.nodes.forEach(n => { const [x, yy] = pos.get(n.id), h = size(n.id), end = cols[lastCol].includes(n.id) && !put.has(n.id), flow = n.id.startsWith('aliran:') ? n.name : n.id.startsWith('beli:') ? n.id.slice(5) : n.id.startsWith('minta:') ? n.id.slice(6) : '';
    const step = cols.length < 2 ? W : (W - right - bw) / (cols.length - 1), room = put.has(n.id) ? Math.min(Math.max(90, step - bw - 8), W - x - bw - 7) : end ? right + 2 : step - bw - 8, left = room < 56, L = broken(n.name, left ? Math.min(140, x - 8) : room).map(t => [t, '']); if (h >= 15 * L.length + 14) L.push([num(n.v, 3), ' class="m"']);
    g += `<g data-n="${esc(n.id)}"${open ? ` tabindex="0" role="button" aria-label="${esc(n.name)}"` : ''}><rect x="${x}" y="${yy}" width="${bw}" height="${h}" fill="${n.kind === 'proses' ? 'var(--il)' : tint(flow)}"/><text${left ? ' text-anchor="end"' : ''} stroke="var(--panel)" stroke-width="3" paint-order="stroke" stroke-linejoin="round">${L.map(([t, c], j) => `<tspan x="${left ? x - 5 : x + bw + 5}" y="${yy + h / 2 + 4 + 15 * (j - (L.length - 1) / 2)}"${c}>${esc(t)}</tspan>`).join('')}</text></g>`; });
  return g; };
  el.innerHTML = `<div class="leg"><span class="mute">${tr('Lebar pita sebanding dengan {0}', esc(d.unit))}</span>${move ? `<small class="mute">${tr('Seret kotak untuk memindahkannya, klik untuk rinciannya.')}</small>` : ''}</div>` + svg(W, height, tr('Sankey {0} dalam {1}', title, d.unit), make());
  const S = el.querySelector('svg'); let P = [...S.querySelectorAll('[data-l]')];
  hover(el, e => { const li = e?.target.closest?.('[data-l]')?.dataset.l, ni = e?.target.closest?.('[data-n]')?.dataset.n;
    P.forEach((p, i) => p.setAttribute('stroke-opacity', li === undefined && ni === undefined ? .42 : +li === i || ni !== undefined && (links[i].a === ni || links[i].b === ni) ? .75 : .15));
    if (li !== undefined) { const l = links[li]; return `<b>${tr('{0} ke {1}', esc(N.get(l.a).name), esc(N.get(l.b).name))}</b>${lines([[esc(l.flow || tr('Hilang atau terpakai')), `${num(l.v)} ${esc(d.unit)}`]])}`; }
    if (ni !== undefined) { const I = links.filter(l => l.b === ni), O = links.filter(l => l.a === ni), n = N.get(ni), part = (t, L, s) => L.length ? `<div>${t}</div>${lines(L.map(l => [`<i style="background:${tint(l.flow)}"></i> ${esc(s === 'a' && l.flow && n.kind === 'proses' ? l.flow : N.get(l[s]).name)}`, num(l.v)]))}` : ''; return `<b>${esc(n.name)}</b> ${num(n.v)} ${esc(d.unit)}${part(tr('Masuk'), I, 'a')}${part(tr('Keluar'), O, 'b')}`; }
    return null; });
  if (!open) return;
  S.classList.add('sk'); const tell = e => { const li = e.target.closest('[data-l]')?.dataset.l, ni = e.target.closest('[data-n]')?.dataset.n; if (li !== undefined) open({link: links[li], N}); else if (ni !== undefined) open({node: N.get(ni), links, N}); };
  let dragged = false; S.onclick = e => { if (!dragged) tell(e); dragged = false; }; S.onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); tell(e); } };
  S.onpointerdown = e => { const id = e.target.closest('[data-n]')?.dataset.n; dragged = false; if (!id || e.button || !move) return; e.preventDefault(); const [x0, y0] = pos.get(id), before = [new Map(port.a), new Map(port.b)], was = put.has(id); let on = false;
    const go = m => { const dx = m.clientX - e.clientX, dy = m.clientY - e.clientY; if (!on && Math.hypot(dx, dy) < 4) return; on = dragged = true; el.querySelector('.tip').hidden = true; place(id, Math.min(wideX, Math.max(0, x0 + dx)), top + Math.min(freeY(id), Math.max(0, y0 + dy - top))); S.innerHTML = make(); P = [...S.querySelectorAll('[data-l]')]; S.classList.add('seret'); };
    const done = ok => { removeEventListener('pointermove', go); removeEventListener('pointerup', up); removeEventListener('pointercancel', no); removeEventListener('keydown', key, true); S.classList.remove('seret'); if (!on) return; if (ok) { const [x, y] = pos.get(id); setTimeout(() => { dragged = false; }); return move(id, [x / wideX, (y - top) / freeY(id)]); } pos.set(id, [x0, y0]); [port.a, port.b] = before; if (!was) put.delete(id); S.innerHTML = make(); P = [...S.querySelectorAll('[data-l]')]; };
    const up = () => done(true), no = () => done(false), key = k => { if (k.key === 'Escape') { k.preventDefault(); k.stopPropagation(); no(); } }; addEventListener('pointermove', go); addEventListener('pointerup', up); addEventListener('pointercancel', no); addEventListener('keydown', key, true); };
}

// ---- Kurva biaya abatement (H-07): lebar = potensi, tinggi = biaya per ton
export const KINDS = ['teknologi', 'retrofit', 'bahan bakar'], KIND = {teknologi: 'Teknologi baru', retrofit: 'Retrofit', 'bahan bakar': 'Ganti bahan bakar'};
export function macc(el, d, {height = 340, title = ''} = {}) {
  const L = d.langkah.map((s, i) => ({...s, no: i + 1})).filter(s => s.dipakai);
  if (!L.length) { el.innerHTML = `<p class="empty">${tr('Tidak ada langkah yang menurunkan emisi di tahun ini.')}</p>`; return; }
  const W = Math.max(230, el.clientWidth || 720), H = height, sum = L.reduce((a, s) => a + s.potensi, 0), top = 34, bottom = 40;
  const T = ticks(Math.min(0, ...L.map(s => s.biaya)), Math.max(0, ...L.map(s => s.biaya)) || 1, Math.max(3, Math.floor((H - top - bottom) / 46))), lo = T[0], hi = T.at(-1), left = 14 + 7 * Math.max(...T.map(v => num(v, 4).length)), right = 12;
  const Y = v => top + (hi - v) / (hi - lo) * (H - top - bottom), X = v => left + v / sum * (W - left - right);
  let g = `<text x="2" y="12" class="m">${esc(d.satuan)}</text>`, at = 0, tail = -99, top_ = '';      // nomor digambar terakhir, supaya tidak tertutup batang sebelahnya
  for (const v of T) g += `<path d="M${left} ${Y(v)}H${W - right}" stroke="var(--grid)"/><text x="${left - 6}" y="${Y(v) + 4}" text-anchor="end" class="m">${num(v, 4)}</text>`;
  const XT = ticks(0, sum, Math.max(2, Math.floor((W - left) / 110))).filter(v => v <= sum * 1.0001);
  for (const v of XT) g += `<path d="M${X(v)} ${H - bottom}v4" stroke="var(--axis)"/><text x="${X(v)}" y="${H - bottom + 17}" text-anchor="middle" class="m">${num(v, 4)}</text>`;
  g += `<text x="${W - right}" y="${H - 5}" text-anchor="end" class="m">${tr('Potensi setiap langkah, berjajar ({0})', esc(d.satuan_potensi))}</text>`;
  L.forEach((s, i) => { const x = X(at), w = Math.max(2, X(at + s.potensi) - x), y = Math.min(Y(0), Y(s.biaya)), h = Math.max(1.5, Math.abs(Y(s.biaya) - Y(0))); at += s.potensi;
    const cx = Math.max(x + w / 2, tail + 13), ty = s.biaya >= 0 ? y - 6 : y + h + 14; tail = cx + wide(String(s.no)) / 2;
    g += `<g data-i="${i}"><rect x="${x}" y="${top}" width="${Math.max(6, w)}" height="${H - top - bottom}" fill="transparent"/><rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${C(KINDS.indexOf(s.jenis))}" stroke="var(--panel)" stroke-width="${w > 6 ? 1.5 : 0}"/>${w > 130 && h > 24 ? `<text x="${x + 8}" y="${s.biaya >= 0 ? y + 17 : y + h - 8}" fill="var(--panel)" class="on">${esc(cut(s.langkah, w - 16))}</text>` : ''}</g>`; top_ += `<text x="${cx}" y="${ty}" text-anchor="middle" font-weight="600" stroke="var(--panel)" stroke-width="3" paint-order="stroke">${s.no}</text>`; });
  g += top_;
  g += `<path d="M${left} ${Y(0)}H${W - right}" stroke="var(--axis)"/>`;
  el.innerHTML = legend(KINDS.filter(j => L.some(s => s.jenis === j)).map(j => [C(KINDS.indexOf(j)), tr(KIND[j])])) + svg(W, H, tr('Kurva biaya abatement {0}', title), g);
  hover(el, e => { const i = e?.target.closest?.('[data-i]')?.dataset.i; if (i === undefined) return null; const s = L[i]; return `<b>${s.no}. ${esc(s.langkah)}</b>${lines([[tr('Biaya'), `${num(s.biaya, 4)} ${esc(d.satuan)}`], [tr('Potensi'), `${num(s.potensi, 4)} ${esc(d.satuan_potensi)}`], [tr('Teknologi acuan'), esc(s.acuan)]])}`; });
}

// ---- Memilih gambar untuk satu tampilan
const stacks = q => q.measure !== 'umur' && !!q.total || q.value === 'persen';      // yang tidak dijumlahkan tidak boleh ditumpuk
export const kindsOf = q => q.by === 'total' ? [['garis', tr('Garis')], ['batang', tr('Batang')]] : stacks(q) ? [['area', tr('Area bertumpuk')], ['batang', tr('Batang bertumpuk')], ['garis', tr('Garis')]] : [['garis', tr('Garis')], ['kelompok', tr('Batang')]];
export const kindOf = (q, wish) => { const K = kindsOf(q); return K.some(k => k[0] === wish) ? wish : stacks(q) && (q.years.length <= 8 || ['pensiun', 'sisa_nilai'].includes(q.measure)) ? 'batang' : K[0][0]; };
export const drawn = v => !v.empty && ['grafik', 'sankey', 'manfaat', 'abatement', 'teknologi'].includes(v.what);
export function draw(el, v, {kind = '', height = 300, move = null, open = null} = {}) {
  const d = v.data, title = `${v.title} ${v.sub || ''}`;
  if (v.what === 'grafik') return plot(el, {years: d.years, series: fold(d.series), unit: d.unit, kind: kindOf(d, kind), net: d.total, title, height});
  if (v.what === 'sankey') return sankey(el, d, {height, title, move, open});
  if (v.what === 'abatement') return macc(el, d, {height, title});
  if (v.what === 'manfaat') return hbars(el, {title, unit: tr('Nilai kini tambahan biaya, {0}', d.uang), total: tr('Tambahan biaya'), parts: [tr('Investasi'), tr('Operasi'), tr('Energi dan bahan')],
    rows: d.baris.filter(r => !r.acuan).map(r => ({n: r.skenario, sub: r.per_ton === null ? tr('Tidak menurunkan emisi') : `${num(r.per_ton, 3)} ${d.satuan}`, total: r.tambahan, parts: {[tr('Investasi')]: r.selisih.investasi, [tr('Operasi')]: r.selisih.operasi, [tr('Energi dan bahan')]: r.selisih.energi_bahan}}))});
  if (v.what === 'teknologi') return hbars(el, {title, unit: d.satuan, parts: d.bagian, line: d.patokan, lineLabel: d.marginal ? tr('Biaya satu satuan tambahan') : tr('Rata-rata'), total: tr('Jumlah'),
    rows: d.batang.map((b, i) => ({n: b.teknologi, same: i > 0 && d.batang[i - 1].teknologi === b.teknologi, sub: b.pilihan, dim: !b.dipakai, parts: b.bagian, total: b.total}))});
}

// ---- Tabel dari tampilan yang sama
export function tableHtml(t, {split = -1, cell = null} = {}) {
  const edge = i => i === split ? ' style="border-left:2px solid var(--axis)"' : '';
  return `<table class="tb"><thead><tr>${t.cols.map(([n, k], i) => `<th class="${k === 'num' ? '' : 'l'}"${edge(i)}>${esc(n)}</th>`).join('')}</tr></thead><tbody>${t.rows.map((r, j) => `<tr${t.bold.includes(j) ? ' class="sum"' : ''}>${r.map((x, i) => { const own = cell?.(j, i, x); return own ?? `<td class="${t.cols[i][1] === 'num' ? '' : String(x ?? '').length < 28 ? 'l satu' : 'l'}"${edge(i)}>${t.cols[i][1] === 'num' ? num(x) || '–' : esc(x ?? '')}</td>`; }).join('')}</tr>`).join('')}</tbody></table>`;
}

// ---- Gambar siap simpan (R-07): judul, skenario, keterangan warna, dan grafiknya dalam satu SVG
function light() {      // berkas gambar selalu berlatar terang, apa pun tema layarnya
  const r = document.documentElement, was = r.dataset.tema; r.dataset.tema = 'terang'; const css = getComputedStyle(r), got = {};
  for (const v of ['chrome', 'strip', 'panel', 'line', 'grid', 'ink', 'mute', 'axis', 'il', 'sel', 'sx', ...Array.from({length: 8}, (_, i) => 's' + i)]) got['--' + v] = css.getPropertyValue('--' + v).trim();
  if (was === undefined) delete r.dataset.tema; else r.dataset.tema = was; return got;
}
export function picture(el, {title = '', sub = '', foot = ''} = {}) {
  const src = el.querySelector('svg'); if (!src) return null;
  const vars = light(), W = +src.getAttribute('width'), H = +src.getAttribute('height'), P = 16, inner = src.cloneNode(true); inner.querySelectorAll('.h').forEach(x => x.remove());
  let y = P, g = '';
  if (title) { y += 15; g += `<text x="${P}" y="${y}" font-size="16" font-weight="600">${esc(title)}</text>`; y += 6; }
  if (sub) { y += 13; g += `<text x="${P}" y="${y}" class="m">${esc(cut(sub, W))}</text>`; y += 6; }
  let x = P; const items = [...el.querySelectorAll('.leg span')]; if (items.length) y += 16;
  for (const s of items) { const i = s.querySelector('i'), t = s.textContent, w = wide(t) + (i ? 16 : 0) + 16; if (x + w > W + P && x > P) { x = P; y += 18; } const thin = i?.style.height === '2px'; if (i) g += `<rect x="${x}" y="${y - (thin ? 5 : 9)}" width="10" height="${thin ? 2 : 10}" fill="${esc(i.style.background)}"/>`; g += `<text x="${x + (i ? 15 : 0)}" y="${y}">${esc(t)}</text>`; x += w; }
  y += 8; inner.setAttribute('x', P); inner.setAttribute('y', y); inner.removeAttribute('role'); const all = y + H + (foot ? 26 : 10); if (foot) g += `<text x="${P}" y="${all - 9}" class="m" font-size="11">${esc(foot)}</text>`;
  const text = `<svg xmlns="http://www.w3.org/2000/svg" width="${W + 2 * P}" height="${all}" viewBox="0 0 ${W + 2 * P} ${all}" font-family="Segoe UI,Arial,sans-serif" font-size="12"><style>text{fill:${vars['--ink']}}.m{fill:${vars['--mute']}}.on{fill:#fff}</style><rect width="100%" height="100%" fill="#fff"/>${g}${new XMLSerializer().serializeToString(inner)}</svg>`;
  return text.replace(/var\((--\w+)\)/g, (_, v) => vars[v] || '#000');
}
export async function png(text, scale = 2) {
  const img = new Image(), url = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(text); await new Promise((ok, no) => { img.onload = ok; img.onerror = () => no(new Error(tr('Gambar tidak bisa dibuat.'))); img.src = url; });
  const c = document.createElement('canvas'); c.width = Math.round(img.naturalWidth * scale); c.height = Math.round(img.naturalHeight * scale); const x = c.getContext('2d'); x.fillStyle = '#fff'; x.fillRect(0, 0, c.width, c.height); x.drawImage(img, 0, 0, c.width, c.height); return c.toDataURL('image/png');
}
