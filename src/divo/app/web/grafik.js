// Grafik per tahun sebagai SVG. series: [{n, y:[...], c: nomor warna, ref: garis pembanding}]
import {tr} from './bahasa.js';
import {esc, num} from './dasar.js';

const color = s => typeof s.c === 'string' ? `var(--${s.c})` : s.ref ? 'var(--axis)' : s.c >= 0 && s.c < 8 ? `var(--s${s.c})` : 'var(--sx)';
export function ticks(lo, hi, n) {
  const span = hi - lo || Math.abs(hi) || 1, base = 10 ** Math.floor(Math.log10(span / n));
  const step = [1, 2, 2.5, 5, 10].map(k => k * base).find(s => span / s <= n) || 10 * base;
  const out = [];
  for (let i = Math.floor(lo / step + 1e-9); ; i++) { const v = i * step; out.push(Math.abs(v) < step * 1e-9 ? 0 : v); if (v >= hi - step * 1e-9) break; }
  return out;
}
// Catatan tahun (D5-2): garis putus-putus di tahunnya, tulisannya bertingkat supaya tidak saling menimpa
export function yearMarks(marks, years, X, top, bottom, W) {
  return (marks || []).filter(([y]) => years.includes(y)).map(([y, text], k) => {
    const x = X(years.indexOf(y)), t = `${y} ${text}`, left = x + 6.2 * t.length + 6 > W;
    return `<g class="yn"><path d="M${x} ${top}V${bottom}" stroke="var(--ink)" stroke-width="1" stroke-dasharray="3 3" opacity=".7"/><text x="${left ? x - 4 : x + 4}" y="${top + 11 + 14 * (k % 4)}" text-anchor="${left ? 'end' : 'start'}" font-size="11" stroke="var(--panel)" stroke-width="3" paint-order="stroke">${esc(t)}</text></g>`;
  }).join('');
}

// Lebih dari delapan warna tidak bisa dibedakan: sisanya digabung
export function fold(series, max = 8) {
  if (series.length <= max && series.every(s => s.c < 8)) return series;
  const size = s => s.y.reduce((a, v) => a + Math.abs(v || 0), 0), keep = new Set([...series].sort((a, b) => size(b) - size(a)).slice(0, max - 1));
  const rest = series.filter(s => !keep.has(s)), used = new Set(), out = series.filter(s => keep.has(s)).map(s => ({...s}));
  out.forEach(s => { if (s.c < 8 && !used.has(s.c)) used.add(s.c); else s.c = -1; });
  out.forEach(s => { if (s.c < 0) { s.c = [0, 1, 2, 3, 4, 5, 6, 7].find(i => !used.has(i)); used.add(s.c); } });
  return rest.length ? [...out, {n: tr('Lainnya ({0})', rest.length), c: 99, y: rest[0].y.map((_, i) => rest.reduce((a, s) => a + (s.y[i] || 0), 0))}] : out;
}

export function plot(el, {years, series, unit = '', kind = 'garis', height = 300, net = null, title = '', line = null, marks = null}) {
  if (!years.length || !series.some(s => s.y.some(v => typeof v === 'number'))) { el.innerHTML = `<p class="empty">${tr('Belum ada angka untuk digambar.')}</p>`; return; }
  const W = Math.max(210, el.clientWidth || 640), H = height, stack = kind === 'area' || kind === 'batang', bars = kind === 'batang' || kind === 'kelompok', n = years.length;
  const sum = (i, sign) => series.reduce((a, s) => a + (sign * (s.y[i] || 0) > 0 ? s.y[i] : 0), 0);
  const all = stack ? [...years.flatMap((_, i) => [sum(i, 1), sum(i, -1)]), ...(line?.y || [])] : series.flatMap(s => s.y).filter(v => v !== null && v !== undefined);
  let lo = Math.min(...all), hi = Math.max(...all);
  if (bars || stack || lo > 0 && lo < hi * .6 || lo === hi) lo = Math.min(0, lo);
  if (hi < 0 && (bars || stack)) hi = 0;
  if (lo === hi) hi = lo + 1;
  const T = ticks(lo, hi, Math.max(3, Math.floor(H / 46)));
  lo = T[0]; hi = T.at(-1);
  const label = v => num(v, 4), left = 14 + 7 * Math.max(...T.map(v => label(v).length)), top = 22, bottom = 22;
  const named = kind === 'garis' && series.length > 1 && series.length <= 4 && W > 560, right = named ? 8 + Math.min(170, 7 * Math.max(...series.map(s => s.n.length))) : 14;
  const band = (W - left - right) / (bars ? n : Math.max(1, n - 1)), X = i => left + band * (bars ? i + .5 : i) + (n === 1 && !bars ? (W - left - right) / 2 : 0);
  const Y = v => top + (hi - v) / (hi - lo) * (H - top - bottom);
  let g = `<text x="${left - 6}" y="12" class="m" text-anchor="start" dx="${6 - left + 2}">${esc(unit)}</text>`;
  for (const v of T) g += `<path d="M${left} ${Y(v)}H${W - right}" stroke="var(--grid)"/><text x="${left - 6}" y="${Y(v) + 4}" text-anchor="end" class="m">${label(v)}</text>`;
  const every = Math.ceil(44 / Math.max(1, band)), on = i => i === n - 1 || (i % every === 0 && (n - 1 - i) * band > 46);
  years.forEach((y, i) => { if (on(i)) g += `<text x="${X(i)}" y="${H - 6}" text-anchor="${!bars && i === n - 1 && n > 1 ? 'end' : 'middle'}" class="m">${y}</text>`; });
  const up = years.map(() => 0), down = years.map(() => 0);
  series.forEach((s, j) => {
    const c = color(s);
    if (kind === 'garis') {
      let d = '', pen = false;
      s.y.forEach((v, i) => { if (v === null || v === undefined) { pen = false; return; } d += `${pen ? 'L' : 'M'}${X(i)} ${Y(v)}`; pen = true; });
      g += `<path d="${d}" fill="none" stroke="${c}" stroke-width="2"${s.ref ? ' stroke-dasharray="5 4"' : ''}/>`;
      if (n <= 12 && !s.ref) s.y.forEach((v, i) => { if (typeof v === 'number') g += `<circle cx="${X(i)}" cy="${Y(v)}" r="4" fill="${c}" stroke="var(--panel)" stroke-width="2"/>`; });
    } else if (kind === 'area') {
      const pos = !s.y.some(v => v < 0), acc = pos ? up : down, a = [...acc];
      s.y.forEach((v, i) => acc[i] += v || 0);
      g += `<path d="M${acc.map((v, i) => `${X(i)} ${Y(v)}`).join('L')}L${a.map((v, i) => `${X(i)} ${Y(v)}`).reverse().join('L')}Z" fill="${c}" stroke="var(--panel)" stroke-width="1.5"/>`;
    } else {
      const one = kind === 'batang', bw = one ? Math.min(44, band * .62) : Math.min(24, band * .76 / series.length);
      s.y.forEach((v, i) => {
        if (!v) return;
        const acc = v > 0 ? up : down, a = one ? acc[i] : 0, b = a + v;
        if (one) acc[i] = b;
        g += `<rect x="${one ? X(i) - bw / 2 : X(i) - bw * series.length / 2 + bw * j}" y="${Math.min(Y(a), Y(b))}" width="${bw}" height="${Math.max(.5, Math.abs(Y(a) - Y(b)))}" fill="${c}" stroke="var(--panel)" stroke-width="1.5"/>`;
      });
    }
  });
  const showNet = net && stack && down.some(v => v < 0);
  if (showNet) g += `<path d="M${net.map((v, i) => `${X(i)} ${Y(v || 0)}`).join('L')}" fill="none" stroke="var(--ink)" stroke-width="2"/>` + net.map((v, i) => `<circle cx="${X(i)}" cy="${Y(v || 0)}" r="3" fill="var(--ink)"/>`).join('');
  if (line) g += `<path d="M${line.y.map((v, i) => `${X(i)} ${Y(v || 0)}`).join('L')}" fill="none" stroke="var(--panel)" stroke-width="5"/><path d="M${line.y.map((v, i) => `${X(i)} ${Y(v || 0)}`).join('L')}" fill="none" stroke="var(--ink)" stroke-width="2"/>`;
  g += `<path d="M${left} ${Y(Math.max(lo, Math.min(0, hi)))}H${W - right}" stroke="var(--axis)"/>` + yearMarks(marks, years, X, top, H - bottom, W);
  if (named) {
    const at = series.map((s, j) => ({s, y: Y(s.y.at(-1) ?? 0)})).sort((a, b) => a.y - b.y);
    at.forEach((o, i) => { if (i && o.y < at[i - 1].y + 15) o.y = at[i - 1].y + 15; });
    const over = at.at(-1).y - (H - bottom);
    if (over > 0) at.forEach(o => o.y -= over);
    at.forEach(o => g += `<text x="${W - right + 8}" y="${o.y + 4}">${esc(o.s.n.length > 24 ? o.s.n.slice(0, 23) + '…' : o.s.n)}</text>`);
  }
  const legend = series.length > 1 || showNet || line ? `<div class="leg">${series.map(s => `<span><i style="background:${color(s)}"></i>${esc(s.n)}</span>`).join('')}${showNet ? `<span><i style="background:var(--ink);height:2px"></i>${tr('Bersih')}</span>` : ''}${line ? `<span><i style="background:var(--ink);height:2px"></i>${esc(line.n)}</span>` : ''}</div>` : '';
  el.innerHTML = `${legend}<svg width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(tr('Grafik {0} dalam {1}', title || series.map(s => s.n).join(', '), unit))}" font-family="Segoe UI,Arial,sans-serif" font-size="12">${g}<path class="h" stroke="var(--ink)" stroke-dasharray="2 2" visibility="hidden"/></svg><div class="tip" hidden></div>`;
  const svg = el.querySelector('svg'), tip = el.querySelector('.tip'), rule = svg.querySelector('.h');
  svg.onpointermove = e => {
    const x = e.clientX - svg.getBoundingClientRect().left, i = years.reduce((b, _, k) => Math.abs(X(k) - x) < Math.abs(X(b) - x) ? k : b, 0);
    rule.setAttribute('d', `M${X(i)} ${top}V${H - bottom}`); rule.setAttribute('visibility', 'visible'); tip.hidden = false;
    const rows = (stack ? [...series].reverse() : series).map(s => `<tr><td><i style="background:${color(s)}"></i> ${esc(s.n)}</td><td>${num(s.y[i]) || '–'}</td></tr>`).join('');
    tip.innerHTML = `<b>${years[i]}</b> ${esc(unit)}<table>${rows}${stack && net && series.length > 1 ? `<tr><td><b>${showNet ? tr('Bersih') : tr('Jumlah')}</b></td><td><b>${num(net[i])}</b></td></tr>` : ''}${line ? `<tr><td>${esc(line.n)}</td><td>${num(line.y[i])}</td></tr>` : ''}</table>`;
    const w = tip.offsetWidth, box = svg.getBoundingClientRect(), at = box.left + X(i);      // 'fixed' supaya tidak terpotong tepi panel
    tip.style.left = Math.max(2, at + 12 + w > innerWidth - 4 ? at - w - 10 : at + 12) + 'px'; tip.style.top = Math.max(2, Math.min(box.top + top + 6, innerHeight - tip.offsetHeight - 4)) + 'px';
  };
  svg.onpointerleave = () => { tip.hidden = true; rule.setAttribute('visibility', 'hidden'); };
}
