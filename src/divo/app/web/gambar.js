// Gambar analisis sebagai SVG: batang mendatar, Sankey, kurva abatement, dan gambar siap simpan.
// Dipakai layar Hasil, dasbor, ekspor, dan halaman laporan, jadi tidak tahu apa-apa tentang aplikasinya.
import {tr} from './bahasa.js';
import {esc, num} from './dasar.js';
import {plot, fold, ticks, yearMarks} from './grafik.js';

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

// ---- Sebaran hasil Monte Carlo: berapa hitungan jatuh di setiap rentang nilai
const DASHED = 'repeating-linear-gradient(90deg,var(--ink) 0 4px,transparent 4px 7px)';
export function histogram(el, {values, unit, marks = [], base = null, title = '', height = 260}) {
  const v = values.filter(x => x !== null);
  let lo = Math.min(...v), hi = Math.max(...v);
  const flat = hi - lo <= 1e-9 * Math.max(1, Math.abs(hi));              // semua hitungan sama: satu batang di tengah
  if (flat) { const pad = Math.abs(hi) * .01 || 1; lo -= pad; hi += pad; }
  const K = flat ? 5 : Math.max(8, Math.min(30, Math.round(Math.sqrt(v.length) * 1.3))), step = (hi - lo) / K, count = Array(K).fill(0);
  v.forEach(x => count[Math.min(K - 1, Math.max(0, Math.floor((x - lo) / step)))]++);
  const W = Math.max(260, el.clientWidth || 640), H = height, top = 46, bottom = 22;
  const T = ticks(0, Math.max(...count), 4), most = T.at(-1), left = 14 + 7 * Math.max(...T.map(t => num(t).length)), right = 16;
  const X = x => left + (x - lo) / (hi - lo) * (W - left - right), Y = c => top + (1 - c / most) * (H - top - bottom);
  let g = `<text x="2" y="12" class="m">${tr('Hitungan')}</text>`, tail = -99;
  for (const t of T) g += `<path d="M${left} ${Y(t)}H${W - right}" stroke="var(--grid)"/><text x="${left - 6}" y="${Y(t) + 4}" text-anchor="end" class="m">${num(t)}</text>`;
  for (const t of ticks(lo, hi, Math.max(2, Math.floor((W - left) / 110)))) {
    const text = num(t, 4), w = wide(text) / 2;
    if (t < lo || t > hi || X(t) - w < tail + 10 || X(t) + w > W) continue;
    tail = X(t) + w; g += `<text x="${X(t)}" y="${H - 6}" text-anchor="middle" class="m">${text}</text>`;
  }
  count.forEach((c, i) => { if (c) g += `<rect x="${X(lo + i * step) + 1}" y="${Y(c)}" width="${Math.max(1, X(lo + step) - X(lo) - 2)}" height="${Y(0) - Y(c)}" fill="var(--s0)"/>`; });
  g += `<path d="M${left} ${Y(0)}H${W - right}" stroke="var(--axis)"/>`;
  if (base !== null) g += `<path d="M${X(base)} ${top - 4}V${Y(0)}" stroke="var(--ink)" stroke-width="2" stroke-dasharray="4 3"/>`;
  marks.forEach(([name, x], i) => { const y = 12 + (i % 2) * 15, half = wide(name, 11) / 2;       // berselang-seling supaya tidak bertumpuk
    g += `<path d="M${X(x)} ${y + 4}V${Y(0)}" stroke="var(--ink)"/><text x="${Math.max(left + half, Math.min(W - half, X(x)))}" y="${y + 1}" text-anchor="middle" font-size="11">${esc(name)}</text>`; });
  el.innerHTML = legend([['var(--s0)', tr('Hitungan')], [DASHED, tr('Tanpa perubahan'), true]]) + svg(W, H, tr('Grafik {0} dalam {1}', title, unit), g);
  hover(el, e => {
    if (!e) return null;
    const x = e.clientX - el.querySelector('svg').getBoundingClientRect().left, i = Math.floor((lo + (x - left) / (W - left - right) * (hi - lo) - lo) / step);
    if (i < 0 || i >= K) return null;
    return `<b>${num(lo + i * step, 5)} … ${num(lo + (i + 1) * step, 5)}</b> ${esc(unit)}${lines([[tr('Hitungan'), num(count[i])], [tr('Persen'), num(100 * count[i] / v.length, 3)]])}`;
  });
}

// ---- Pita: rentang P10 sampai P90 dan nilai tengah per tahun
export function band(el, {years, lo, mid, hi, base, unit, height = 260}) {
  const n = years.length, W = Math.max(260, el.clientWidth || 640), H = height, top = 24, bottom = 22;
  const min = Math.min(...lo, ...base), max = Math.max(...hi, ...base);
  const T = ticks(min < max * .6 ? Math.min(0, min) : min, max > min ? max : min + 1, Math.max(3, Math.floor(H / 46)));
  const left = 14 + 7 * Math.max(...T.map(t => num(t, 4).length)), right = 16;
  const X = i => left + (W - left - right) * (n > 1 ? i / (n - 1) : .5), Y = y => top + (T.at(-1) - y) / (T.at(-1) - T[0]) * (H - top - bottom);
  const path = y => y.map((v, i) => `${i ? 'L' : 'M'}${X(i)} ${Y(v)}`).join('');
  let g = `<text x="2" y="12" class="m">${esc(unit)}</text>`;
  for (const t of T) g += `<path d="M${left} ${Y(t)}H${W - right}" stroke="var(--grid)"/><text x="${left - 6}" y="${Y(t) + 4}" text-anchor="end" class="m">${num(t, 4)}</text>`;
  const every = Math.ceil(44 / Math.max(1, (W - left - right) / Math.max(1, n - 1)));
  years.forEach((y, i) => { if (i === n - 1 || i % every === 0 && X(n - 1) - X(i) > 46) g += `<text x="${X(i)}" y="${H - 6}" text-anchor="${i === n - 1 && n > 1 ? 'end' : 'middle'}" class="m">${y}</text>`; });
  g += `<path d="${path(hi)}${lo.map((v, i) => `L${X(i)} ${Y(v)}`).reverse().join('')}Z" fill="var(--s0)" opacity=".25"/>`;
  g += `<path d="${path(mid)}" fill="none" stroke="var(--s0)" stroke-width="2"/><path d="${path(base)}" fill="none" stroke="var(--ink)" stroke-width="2" stroke-dasharray="4 3"/>`;
  el.innerHTML = legend([['color-mix(in srgb,var(--s0) 30%,transparent)', tr('P10 sampai P90')], ['var(--s0)', 'P50', true], [DASHED, tr('Tanpa perubahan'), true]]) + svg(W, H, tr('Grafik {0} dalam {1}', tr('Emisi per tahun'), unit), g + `<path class="h" stroke="var(--ink)" stroke-dasharray="2 2" visibility="hidden"/>`);
  const rule = el.querySelector('.h');
  hover(el, e => { if (!e) { rule.setAttribute('visibility', 'hidden'); return null; }
    const x = e.clientX - el.querySelector('svg').getBoundingClientRect().left, i = years.reduce((b, _, k) => Math.abs(X(k) - x) < Math.abs(X(b) - x) ? k : b, 0);
    rule.setAttribute('d', `M${X(i)} ${top}V${H - bottom}`); rule.setAttribute('visibility', 'visible');
    return `<b>${years[i]}</b> ${esc(unit)}${lines([['P90', num(hi[i])], ['P50', num(mid[i])], ['P10', num(lo[i])], [tr('Tanpa perubahan'), num(base[i])]])}`; });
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
  g += `<text x="${W - right}" y="${H - 5}" text-anchor="end" class="m">${d.cara === 'urut' ? tr('Potensi berurutan, tanpa hitung ganda ({0})', esc(d.satuan_potensi)) : tr('Potensi setiap langkah, berjajar ({0})', esc(d.satuan_potensi))}</text>`;
  L.forEach((s, i) => { const x = X(at), w = Math.max(2, X(at + s.potensi) - x), y = Math.min(Y(0), Y(s.biaya)), h = Math.max(1.5, Math.abs(Y(s.biaya) - Y(0))); at += s.potensi;
    const cx = Math.max(x + w / 2, tail + 13), ty = s.biaya >= 0 ? y - 6 : y + h + 14; tail = cx + wide(String(s.no)) / 2;
    g += `<g data-i="${i}"><rect x="${x}" y="${top}" width="${Math.max(6, w)}" height="${H - top - bottom}" fill="transparent"/><rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${C(KINDS.indexOf(s.jenis))}" stroke="var(--panel)" stroke-width="${w > 6 ? 1.5 : 0}"/>${w > 130 && h > 24 ? `<text x="${x + 8}" y="${s.biaya >= 0 ? y + 17 : y + h - 8}" fill="var(--panel)" class="on">${esc(cut(s.langkah, w - 16))}</text>` : ''}</g>`; top_ += `<text x="${cx}" y="${ty}" text-anchor="middle" font-weight="600" stroke="var(--panel)" stroke-width="3" paint-order="stroke">${s.no}</text>`; });
  g += top_;
  g += `<path d="M${left} ${Y(0)}H${W - right}" stroke="var(--axis)"/>`;
  el.innerHTML = legend(KINDS.filter(j => L.some(s => s.jenis === j)).map(j => [C(KINDS.indexOf(j)), tr(KIND[j])])) + svg(W, H, tr('Kurva biaya abatement {0}', title), g);
  hover(el, e => { const i = e?.target.closest?.('[data-i]')?.dataset.i; if (i === undefined) return null; const s = L[i]; return `<b>${s.no}. ${esc(s.langkah)}</b>${lines([[tr('Biaya'), `${num(s.biaya, 4)} ${esc(d.satuan)}`], [tr('Potensi'), `${num(s.potensi, 4)} ${esc(d.satuan_potensi)}`], [tr('Teknologi acuan'), esc(s.acuan)]])}`; });
}

// ---- Wedge: jarak dari garis acuan ke garis skenario, satu lapisan untuk tiap kelompok teknologi
let hatches = 0;
export function wedge(el, d, {height = 340, title = '', at = null} = {}) {
  const w = d.wedge, years = w.tahun, n = years.length, W = Math.max(250, el.clientWidth || 720), H = height, top = 24, bottom = 22;
  const low = w.skenario.map((s, i) => s - w.naik[i]), T = ticks(Math.min(0, ...low), Math.max(0, ...w.acuan, ...w.skenario) || 1, Math.max(3, Math.floor(H / 46))), lo = T[0], hi = T.at(-1);
  const names = w.nama.map(x => cut(x, 120)), right = 10 + Math.max(...names.map(x => wide(x))), left = 14 + 7 * Math.max(...T.map(v => num(v, 4).length));
  const X = i => left + (W - left - right) * (n > 1 ? i / (n - 1) : .5), Y = v => top + (hi - v) / (hi - lo) * (H - top - bottom);
  const path = v => v.map((y, i) => `${i ? 'L' : 'M'}${X(i)} ${Y(y)}`).join(''), back = v => v.map((y, i) => `L${X(i)} ${Y(y)}`).reverse().join('');
  const keep = new Set(w.lapisan.map((l, j) => [j, Math.max(0, ...l.y)]).sort((a, b) => b[1] - a[1]).slice(0, 8).map(a => a[0]));
  const colors = w.lapisan.map((_, j) => keep.has(j) ? C(j) : 'var(--sx)'), up = [...low], any = w.naik.some(v => v > (hi - lo) / 400), id = `arsir-${++hatches}`;
  let g = `<defs><pattern id="${id}" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="3" height="7" fill="var(--ink)" opacity=".55"/></pattern></defs><text x="2" y="12" class="m">${esc(d.satuan)}</text>`;
  for (const v of T) g += `<path d="M${left} ${Y(v)}H${W - right}" stroke="var(--grid)"/><text x="${left - 6}" y="${Y(v) + 4}" text-anchor="end" class="m">${num(v, 4)}</text>`;
  const every = Math.ceil(44 / Math.max(1, (W - left - right) / Math.max(1, n - 1)));
  years.forEach((y, i) => { if (i === n - 1 || i % every === 0 && X(n - 1) - X(i) > 46) g += `<text x="${X(i)}" y="${H - 6}" text-anchor="${i === n - 1 && n > 1 ? 'end' : 'middle'}" class="m">${y}</text>`; });
  g += `<path d="${path(low)}L${X(n - 1)} ${Y(0)}L${X(0)} ${Y(0)}Z" fill="var(--strip)"/>`;
  w.lapisan.forEach((l, j) => { if (!l.y.some(v => v > 0)) return; const a = [...up]; l.y.forEach((v, i) => up[i] += v); g += `<path d="${path(up)}${back(a)}Z" fill="${colors[j]}" stroke="var(--panel)" stroke-width="1.5"/>`; });
  if (any) g += `<path d="${path(w.skenario)}${back(low)}Z" fill="url(#${id})"/>`;
  g += `<path d="${path(w.acuan)}" fill="none" stroke="var(--ink)" stroke-width="2" stroke-dasharray="6 4"/><path d="${path(w.skenario)}" fill="none" stroke="var(--ink)" stroke-width="2"/>`;
  g += `<path d="M${left} ${Y(0)}H${W - right}" stroke="var(--axis)"/>`;
  const ends = [[names[0], Y(w.acuan.at(-1))], [names[1], Y(w.skenario.at(-1))]].sort((a, b) => a[1] - b[1]);
  if (ends[1][1] - ends[0][1] < 15) { const mid = (ends[0][1] + ends[1][1]) / 2; ends[0][1] = mid - 8; ends[1][1] = mid + 8; }
  ends.forEach(([t, y]) => g += `<text x="${W - right + 7}" y="${y + 4}">${esc(t)}</text>`);
  g += yearMarks(d.catatan, years, X, top, H - bottom, W);
  const mark = years.indexOf(at); if (mark >= 0) g += `<path d="M${X(mark)} ${top}V${H - bottom}" stroke="var(--ink)" opacity=".45"/>`;
  const items = [...w.lapisan.map((l, j) => [colors[j], l.n, l.y.some(v => v > 0)]).filter(x => x[2]), ...(any ? [['repeating-linear-gradient(45deg,var(--ink) 0 2px,var(--strip) 2px 4px)', tr('Diarsir: tambahan dari proses yang emisinya naik')]] : []), ['var(--strip)', tr('Emisi yang tersisa')]];
  el.innerHTML = legend(items.map(([c, t]) => [c, t])) + svg(W, H, tr('Grafik wedge {0}', title), g + `<path class="h" stroke="var(--ink)" stroke-dasharray="2 2" visibility="hidden"/>`);
  const rule = el.querySelector('.h');
  hover(el, e => { if (!e) { rule.setAttribute('visibility', 'hidden'); return null; }
    const x = e.clientX - el.querySelector('svg').getBoundingClientRect().left, i = years.reduce((b, _, k) => Math.abs(X(k) - x) < Math.abs(X(b) - x) ? k : b, 0);
    rule.setAttribute('d', `M${X(i)} ${top}V${H - bottom}`); rule.setAttribute('visibility', 'visible');
    return `<b>${years[i]}</b> ${esc(d.satuan)}${lines([[esc(w.nama[0]), num(w.acuan[i])], ...w.lapisan.map((l, j) => [`<i style="background:${colors[j]}"></i> ${esc(l.n)}`, l.y[i] ? '−' + num(l.y[i]) : '']).filter(r => r[1]), ...(w.naik[i] ? [[tr('Kenaikan'), '+' + num(w.naik[i])]] : []), [`<b>${esc(w.nama[1])}</b>`, `<b>${num(w.skenario[i])}</b>`]])}`; });
}

// ---- Tangga: dari emisi awal ke emisi akhir, satu anak tangga untuk tiap penyebab
export function steps(el, d, {title = ''} = {}) {
  const B = d.batang, W = Math.max(250, el.clientWidth || 640), RH = 30, top = 26, H = top + B.length * RH + 6, signed = v => v > 0 ? '+' + num(v, 4) : num(v, 4);
  const side = Math.min(W * .38, Math.max(...B.map(b => wide(b.n, 12, true))) + 14), right = 72;
  let run = 0; const rows = B.map(b => { const from = b.jenis === 'total' ? 0 : run, to = b.jenis === 'total' ? b.v : run + b.v; run = to; return {...b, from, to}; });
  const T = ticks(Math.min(0, ...rows.map(r => r.to)), Math.max(0, ...rows.map(r => r.to)) || 1, Math.max(3, Math.floor((W - side - right) / 90))), lo = T[0], hi = T.at(-1);
  const X = v => side + (v - lo) / (hi - lo) * (W - side - right), color = r => r.jenis === 'total' ? 'var(--axis)' : r.v < 0 ? C(0) : C(1);
  let g = `<text x="0" y="${top - 12}" class="m">${esc(cut(d.satuan, side - 8))}</text>`, tail = -99;
  for (const v of T) { const t = num(v, 4), half = wide(t) / 2, ok = X(v) - half > tail + 8; if (ok) tail = X(v) + half; g += `<path d="M${X(v)} ${top - 4}V${H - 6}" stroke="var(--grid)"/>${ok ? `<text x="${X(v)}" y="${top - 9}" text-anchor="middle" class="m">${t}</text>` : ''}`; }
  g += `<path d="M${X(0)} ${top - 4}V${H - 6}" stroke="var(--axis)"/>`;
  rows.forEach((r, i) => {
    const y = top + i * RH, mid = y + RH / 2, a = X(Math.min(r.from, r.to)), size = Math.abs(X(r.to) - X(r.from)), total = r.jenis === 'total';
    g += `<g data-i="${i}"><rect x="0" y="${y}" width="${W}" height="${RH}" fill="transparent"/><text x="0" y="${mid + 4}"${total ? ' font-weight="600"' : ''}>${esc(cut(r.n, side - 10))}</text>`;
    if (r.v) g += `<rect x="${a}" y="${mid - 8}" width="${Math.max(1, size)}" height="16" fill="${color(r)}"/>`;
    if (i < rows.length - 1) g += `<path d="M${X(r.to)} ${mid + 8}V${mid + RH - 8}" stroke="var(--axis)" stroke-dasharray="2 2"/>`;
    g += `<text x="${a + size + 6}" y="${mid + 4}" stroke="var(--panel)" stroke-width="4" paint-order="stroke"${total ? ' font-weight="600"' : ''}>${total ? num(r.v, 4) : signed(r.v) || '0'}</text></g>`;
  });
  el.innerHTML = legend([[C(0), tr('Menurunkan')], [C(1), tr('Menaikkan')], ['var(--axis)', tr('Jumlah emisi')]]) + svg(W, H, tr('Grafik {0} dalam {1}', title, d.satuan), g);
  const diff = B.at(-1).v - B[0].v;
  hover(el, e => { const i = e?.target.closest?.('[data-i]')?.dataset.i; if (i === undefined) return null; const r = rows[i];
    return `<b>${esc(r.n)}</b>${lines([[r.jenis === 'total' ? tr('Emisi') : tr('Perubahan'), `${r.jenis === 'total' ? num(r.v) : signed(r.v) || '0'} ${esc(d.satuan)}`], ...(r.jenis === 'total' || !diff ? [] : [[tr('Bagian dari selisih'), `${num(100 * r.v / diff, 3)}%`]])])}`; });
}

// ---- Memilih gambar untuk satu tampilan
const stacks = q => q.measure !== 'umur' && !!q.total || q.value === 'persen';      // yang tidak dijumlahkan tidak boleh ditumpuk
export const kindsOf = q => q.by === 'total' ? [['garis', tr('Garis')], ['batang', tr('Batang')]] : stacks(q) ? [['area', tr('Area bertumpuk')], ['batang', tr('Batang bertumpuk')], ['garis', tr('Garis')]] : [['garis', tr('Garis')], ['kelompok', tr('Batang')]];
export const kindOf = (q, wish) => { const K = kindsOf(q); return K.some(k => k[0] === wish) ? wish : stacks(q) && (q.years.length <= 8 || ['pensiun', 'sisa_nilai'].includes(q.measure)) ? 'batang' : K[0][0]; };
export const drawn = v => !v.empty && ['grafik', 'sankey', 'manfaat', 'abatement', 'teknologi', 'penyebab'].includes(v.what);
export function draw(el, v, {kind = '', height = 300, move = null, open = null} = {}) {
  const d = v.data, title = `${v.title} ${v.sub || ''}`;
  if (v.what === 'grafik') return plot(el, {years: d.years, series: fold(d.series), unit: d.unit, kind: kindOf(d, kind), net: d.total, title, height, marks: d.catatan});
  if (v.what === 'sankey') return sankey(el, d, {height, title, move, open});
  if (v.what === 'abatement') return macc(el, d, {height, title});
  if (v.what === 'penyebab') return d.chart === 'wedge' ? wedge(el, d, {height, title, at: v.choice.year}) : steps(el, d, {title});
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
  for (const s of items) { const i = s.querySelector('i'), t = s.textContent, w = wide(t) + (i ? 16 : 0) + 16; if (x + w > W + P && x > P) { x = P; y += 18; } const thin = i?.style.height === '2px'; const bg = i?.style.background || '', fill = bg.includes('gradient') ? 'var(--axis)' : bg; if (i) g += `<rect x="${x}" y="${y - (thin ? 5 : 9)}" width="10" height="${thin ? 2 : 10}" fill="${esc(fill)}"/>`; g += `<text x="${x + (i ? 15 : 0)}" y="${y}">${esc(t)}</text>`; x += w; }
  y += 8; inner.setAttribute('x', P); inner.setAttribute('y', y); inner.removeAttribute('role'); const all = y + H + (foot ? 26 : 10); if (foot) g += `<text x="${P}" y="${all - 9}" class="m" font-size="11">${esc(foot)}</text>`;
  const text = `<svg xmlns="http://www.w3.org/2000/svg" width="${W + 2 * P}" height="${all}" viewBox="0 0 ${W + 2 * P} ${all}" font-family="Segoe UI,Arial,sans-serif" font-size="12"><style>text{fill:${vars['--ink']}}.m{fill:${vars['--mute']}}.on{fill:#fff}</style><rect width="100%" height="100%" fill="#fff"/>${g}${new XMLSerializer().serializeToString(inner)}</svg>`;
  return text.replace(/var\((--\w+)\)/g, (_, v) => vars[v] || '#000');
}
export async function png(text, scale = 2) {
  const img = new Image(), url = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(text); await new Promise((ok, no) => { img.onload = ok; img.onerror = () => no(new Error(tr('Gambar tidak bisa dibuat.'))); img.src = url; });
  const c = document.createElement('canvas'); c.width = Math.round(img.naturalWidth * scale); c.height = Math.round(img.naturalHeight * scale); const x = c.getContext('2d'); x.fillStyle = '#fff'; x.fillRect(0, 0, c.width, c.height); x.drawImage(img, 0, 0, c.width, c.height); return c.toDataURL('image/png');
}
