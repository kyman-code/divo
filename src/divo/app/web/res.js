// RES, Reference Energy System (T10-5): sumber, pemasok, energi final, permintaan, lalu produk. Klik kotak membuka datanya.
import {tr} from './bahasa.js';
import {esc, ic, num} from './dasar.js';
import {layers, arrange} from './gambar.js';
import {curve, place} from './kanvas.js';

const BW = 168, BH = 42, GAPX = 58, GAPY = 16, PAD = 16, HEAD = 26, BACK = 8;
const ICON = {beli: 'beli', jaringan: 'beli', kontrak: 'kontrak', rec: 'rec', teknologi: 'teknologi', proses: 'proses', sumber: 'sumber'};

// Kolom setiap kotak: modul pasokan selalu di kiri, modul permintaan di kanannya
function columns(d) {
  const half = side => { const N = d.nodes.filter(n => n.side === side), own = new Set(N.map(n => n.id)), L = d.links.filter(l => own.has(l.a) && own.has(l.b)).map(l => ({...l})); return [N, L, N.length ? layers(N.map(n => n.id), L) : new Map()]; };
  const [N, L, at] = half('pasokan'), [M, , to] = half('permintaan'), last = Math.max(0, ...at.values());
  // Energi final, yaitu yang tidak diolah lagi di dalam pasokan, berjajar di kolom terakhirnya
  for (const n of N) if (n.id.startsWith('f:') && !L.some(l => l.a === n.id)) at.set(n.id, last);
  const low = Math.min(0, ...at.values()), start = N.length ? last - low + 1 : 0, first = Math.min(0, ...to.values());
  const out = new Map(); N.forEach(n => out.set(n.id, at.get(n.id) - low)); M.forEach(n => out.set(n.id, to.get(n.id) - first + start));
  return [out, start];
}

export function resHtml(d, bad) {
  const [at, start] = columns(d), N = new Map(d.nodes.map(n => [n.id, n])), links = d.links.map(l => ({...l, back: at.get(l.a) >= at.get(l.b)}));
  const cols = []; d.nodes.forEach(n => (cols[at.get(n.id)] ||= []).push(n.id)); const C = cols.map(c => c || []);
  const max = Math.max(1e-12, ...links.map(l => l.v || 0)), width = l => d.year === null || l.v === null || l.dash ? 1.5 : l.v ? 1.5 + 12 * l.v / max : 1.2;
  // Garis yang melompati kolom mendapat tempat kosong di setiap kolom yang dilewati, supaya tidak lewat di belakang kotak lain
  const via = new Map(), high = new Map(d.nodes.map(n => [n.id, BH])), steps = [];
  links.forEach((l, i) => { if (l.back) return steps.push(l); let from = l.a; const stops = []; for (let c = at.get(l.a) + 1; c < at.get(l.b); c++) { const id = `lewat:${i}:${c}`; C[c].push(id); high.set(id, Math.max(8, width(l))); stops.push(id); steps.push({a: from, b: id}); from = id; } steps.push({a: from, b: l.b}); via.set(l, stops); });
  const all = c => c.reduce((a, i) => a + high.get(i), 0) + GAPY * (c.length - 1), H = Math.max(180, ...C.map(all)), y = arrange(C.filter(c => c.length), steps, i => high.get(i), GAPY, H);
  const backs = links.filter(l => l.back).length, two = start > 0 && start < C.length, col = c => PAD + c * (BW + GAPX) + (two && c >= start ? PAD : 0), x = i => col(at.get(i)), top = HEAD + PAD;
  const W = PAD * 2 + C.length * BW + (C.length - 1) * GAPX + (two ? PAD : 0), T = top + H + PAD + (backs ? 10 + backs * BACK : 0);
  // Setiap garis punya tempatnya sendiri di sisi kotak, berurutan menurut letak ujung satunya
  const spot = new Map(links.map(l => [l, {}]));
  const next = (l, side) => l.back ? 1e6 : y.get((side === 'a' ? via.get(l)[0] : via.get(l).at(-1)) || l[side === 'a' ? 'b' : 'a']) + high.get((side === 'a' ? via.get(l)[0] : via.get(l).at(-1)) || l[side === 'a' ? 'b' : 'a']) / 2;
  for (const n of d.nodes) for (const side of ['a', 'b']) { const L = links.filter(l => l[side] === n.id).sort((p, q) => next(p, side) - next(q, side)), sum = L.reduce((a, l) => a + width(l) + 3, -3), k = Math.min(1, (BH - 8) / Math.max(sum, 1)); let p = top + y.get(n.id) + (BH - sum * k) / 2;
    for (const l of L) { spot.get(l)[side] = p + width(l) * k / 2; p += (width(l) + 3) * k; } }
  // Letak dibulatkan dan garisnya ikut, lalu letak yang digeser pengguna dipasang di atasnya
  for (const n of d.nodes) { const exact = top + y.get(n.id); Object.assign(n, {w: BW, h: BH, x: x(n.id), y: Math.round(exact)}); n.ax = n.x; n.ay = n.y; for (const side of ['a', 'b']) for (const l of links) if (l[side] === n.id) spot.get(l)[side] -= exact; }
  place(d.nodes, d.letak); links.filter(l => l.back).forEach((l, i) => { l.lane = top + H + 10 + i * BACK; }); const still = n => n.x === n.ax && n.y === n.ay;
  const path = l => { const A = N.get(l.a), B = N.get(l.b), s = {a: A.y + spot.get(l).a, b: B.y + spot.get(l).b}; if (!still(A) || !still(B)) return curve(A, B, s.a, s.b, width(l) > 3 ? 0 : 5);
     const x0 = A.x + BW, x1 = B.x - (width(l) > 3 ? 0 : 5); if (l.back) { const yb = l.lane; return `M${x0} ${s.a}C${x0 + 30} ${s.a} ${x0 + 30} ${yb} ${x0} ${yb}H${x1}C${x1 - 30} ${yb} ${x1 - 30} ${s.b} ${x1} ${s.b}`; } let px = x0, py = s.a, out = `M${px} ${py}`; const to = (nx, ny) => { const m = (nx - px) / 2; out += `C${px + m} ${py} ${nx - m} ${ny} ${nx} ${ny}`; px = nx; py = ny; };
    for (const id of via.get(l)) { const c = +id.split(':')[2], left = col(c), h = top + y.get(id) + high.get(id) / 2; to(left, h); out += `H${left + BW}`; px = left + BW; } to(x1, s.b); return out; };
  const about = l => tr('{0} ke {1}', N.get(l.a).n, N.get(l.b).n) + `: ${l.flow}` + (l.amount === null ? '' : `, ${num(l.amount, 4)} ${l.unit}`);
  const zero = n => d.year !== null && links.some(l => l.a === n.id || l.b === n.id) && links.every(l => l.a !== n.id && l.b !== n.id || !l.amount);
  const box = n => { const sub = n.amount !== undefined ? `${num(n.amount, 4)} ${n.unit}` : n.sub; return `<button class="rs ${n.id.startsWith('f:') ? 'alir' : ''}${n.free ? ' bebas' : ''}${zero(n) ? ' nol' : ''}" data-id="${esc(n.id)}"${n.k ? ` data-go="${esc(n.k)}"` : ''} style="left:${n.x}px;top:${n.y}px;width:${BW}px;height:${BH}px" title="${esc(n.n)}${n.free ? tr(', keputusan solver') : ''}${zero(n) ? tr(', tidak dipakai di tahun ini') : ''}">${ic(ICON[n.kind] || n.kind)}<span><b>${esc(n.n)}</b>${sub ? `<i>${esc(sub)}</i>` : ''}</span>${bad[n.k] ? `<b class="salah" title="${esc(bad[n.k])}" aria-label="${tr('Bermasalah')}">!</b>` : ''}</button>`; };
  const split = two ? PAD + start * (BW + GAPX) - GAPX / 2 + PAD / 2 : W, panel = (a, b, name, cls) => b - a > 1 ? `<div class="rp ${cls}" style="left:${a}px;width:${b - a}px;height:${T}px"><b>${name}</b></div>` : '';
  return {W, H: T, links, nodes: d.nodes, path, html: panel(0, start ? split - 4 : 0, tr('Modul pasokan'), 'pas') + panel(start ? split + 4 : 0, start < C.length ? W : 0, tr('Modul permintaan'), 'min') + `<svg><defs><marker id="ujung-r" viewBox="0 0 8 8" refX="6" refY="4" markerWidth="7" markerHeight="7" markerUnits="userSpaceOnUse" orient="auto"><path d="M0 0l8 4-8 4z" fill="var(--axis)"/></marker></defs>${links.map((l, i) => { const w = width(l); return `<path data-l="${i}" class="${l.dash ? 'putus' : ''}${l.amount === 0 ? ' nol' : ''}" d="${path(l)}" fill="none" stroke="var(--axis)" stroke-width="${w}"${w > 3 ? ' stroke-opacity=".55"' : ' marker-end="url(#ujung-r)"'}${l.dash ? ' stroke-dasharray="5 4"' : ''}><title>${esc(about(l))}</title></path>`; }).join('')}</svg>` + d.nodes.map(box).join('')};
}
