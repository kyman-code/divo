// Kanvas bersama untuk Proses, RES, dan PFD (T8): menggeser, memilih beberapa kotak, garis bantu, memperbesar, dan menjadikannya gambar.
// Kotak adalah elemen HTML ber-atribut data-id di dalam `.dg`; garis digambar pemanggilnya lewat `redraw`.
import {tr} from './bahasa.js';
import {esc} from './dasar.js';
import {cut, wide} from './gambar.js';

const KISI = 4, DEKAT = 6;
let active = null;                                      // seretan yang sedang berlangsung
export const zoomed = {k: -1};                          // 0: dipaskan ke jendela; -1: dipaskan, tetapi tulisannya tetap terbaca
export const busy = () => !!active;
export const zooms = () => `<span class="grup"><button data-z="-" title="${tr('Perkecil')}" aria-label="${tr('Perkecil')}">−</button><button data-z="+" title="${tr('Perbesar')}" aria-label="${tr('Perbesar')}">+</button><button data-z="0" title="${tr('Seluruh gambar terlihat')}">${tr('Paskan')}</button></span>`;

// Letak tersimpan dipakai; kotak yang belum punya letak memakai susunan bawaan, lalu turun sampai tidak menindih yang lain
export function place(nodes, saved) {
  if (!saved) return false;
  const old = nodes.filter(n => saved[n.id]), fresh = nodes.filter(n => !saved[n.id]); if (!old.length) return false;
  for (const n of old) [n.x, n.y] = saved[n.id];
  for (const n of fresh) for (let i = 0; i < 400; i++) { const hit = nodes.find(m => m !== n && (old.includes(m) || m.set) && n.x < m.x + m.w + 8 && n.x + n.w + 8 > m.x && n.y < m.y + m.h + 8 && n.y + n.h + 8 > m.y); if (!hit) { n.set = true; break; } n.y = hit.y + hit.h + 12; }
  return true;
}
export const extent = (nodes, W, H, pad = 0) => [Math.max(W, ...nodes.map(n => n.x + n.w + pad)), Math.max(H, ...nodes.map(n => n.y + n.h + pad))];

// Garis lengkung antara dua kotak yang sudah digeser: keluar dan masuk di sisi yang paling dekat
export function curve(a, b, ya, yb, gap = 5) {
  const ax = a.x + a.w, bx = b.x + b.w, ca = a.x + a.w / 2, cb = b.x + b.w / 2;
  if (b.x - ax >= 16) { const x1 = b.x - gap, m = Math.max(20, (x1 - ax) / 2); return `M${ax} ${ya}C${ax + m} ${ya} ${x1 - m} ${yb} ${x1} ${yb}`; }
  if (a.x - bx >= 16) { const x1 = bx + gap, m = Math.max(20, (a.x - x1) / 2); return `M${a.x} ${ya}C${a.x - m} ${ya} ${x1 + m} ${yb} ${x1} ${yb}`; }
  if (b.y - a.y - a.h >= 8 || a.y - b.y - b.h >= 8) { const down = b.y > a.y, y0 = down ? a.y + a.h : a.y, y1 = down ? b.y - gap : b.y + b.h + gap, m = (y1 - y0) / 2; return `M${ca} ${y0}C${ca} ${y0 + m} ${cb} ${y1 - m} ${cb} ${y1}`; }
  return `M${ax} ${ya}C${ax + 40} ${ya} ${b.x - gap - 40} ${yb} ${b.x - gap} ${yb}`;
}

/* o: {nodes: [{id, x, y, w, h}], W, H, pad, redraw(ids | null), save(letak), picked(Set), remove(ids), empty() , sel: Set, click: kotak dipilih saat diklik}
   Pemanggil mengirim kotak yang sudah diletakkan; kanvas mengurus tetikus, papan ketik, dan perbesaran. */
export function canvas(v, o) {
  const sc = v.querySelector('.dscroll'), g = v.querySelector('.dg'), c = v.querySelector('.dcanvas'), N = new Map(o.nodes.map(n => [n.id, n])), box = new Map([...g.querySelectorAll('[data-id]')].map(e => [e.dataset.id, e]));
  const sel = o.sel; for (const i of [...sel]) if (!N.has(i) && !o.other?.has(i)) sel.delete(i);
  let W = o.W, H = o.H, k = 1, space = false;
  const main = g.querySelector(':scope>svg'), guide = document.createElement('div'); guide.className = 'pandu'; guide.dataset.tanpa = ''; g.append(guide);
  const size = () => { [W, H] = extent(o.nodes, o.W, o.H, o.pad || 0); g.style.width = W + 'px'; g.style.height = H + 'px'; if (main) { main.setAttribute('width', W); main.setAttribute('height', H); } o.sized?.(W, H); };
  const fit = () => { k = zoomed.k > 0 ? zoomed.k : Math.max(zoomed.k ? .68 : .3, Math.min(1.15, (sc.clientWidth - 36) / W, (sc.clientHeight - (o.below || 36)) / H)); g.style.transform = `scale(${k})`; c.style.width = W * k + 'px'; c.style.height = H * k + 'px'; return k; };
  const zoom = (z, e) => { const r = c.getBoundingClientRect(), px = e ? e.clientX : sc.getBoundingClientRect().left + sc.clientWidth / 2, py = e ? e.clientY : sc.getBoundingClientRect().top + sc.clientHeight / 2, x = (px - r.left) / k, y = (py - r.top) / k;
    zoomed.k = z === '0' ? 0 : Math.max(.3, Math.min(2.5, k * (z === '+' ? 1.2 : z === '-' ? 1 / 1.2 : z))); fit(); if (z === '0') return; const n = c.getBoundingClientRect(); sc.scrollLeft += n.left + x * k - px; sc.scrollTop += n.top + y * k - py; };
  const at = e => { const r = g.getBoundingClientRect(); return [(e.clientX - r.left) / k, (e.clientY - r.top) / k]; };
  const put = n => { const e = box.get(n.id); if (e) { e.style.left = n.x + 'px'; e.style.top = n.y + 'px'; } };
  const mark = () => { box.forEach((e, i) => e.classList.toggle('pilihan', sel.has(i))); o.picked?.(sel); };
  const setSel = ids => { sel.clear(); ids.forEach(i => sel.add(i)); mark(); };

  // Garis bantu: tepi atau tengah kotak yang diseret diluruskan dengan kotak lain
  const snap = (n, dx, dy, still) => {
    const own = d => d === 'x' ? [n.x0 + dx, n.x0 + dx + n.w / 2, n.x0 + dx + n.w] : [n.y0 + dy, n.y0 + dy + n.h / 2, n.y0 + dy + n.h], out = {};
    for (const d of ['x', 'y']) { let best = null; for (const m of still) { const s = d === 'x' ? [m.x, m.x + m.w / 2, m.x + m.w] : [m.y, m.y + m.h / 2, m.y + m.h]; own(d).forEach((p, i) => s.forEach((q, j) => { const by = Math.abs(q - p) + (i === j ? 0 : .5) + (i === 1 ? -.2 : 0); if (Math.abs(q - p) * k <= DEKAT && (!best || by < best.by)) best = {by, move: q - p, line: q, m}; })); } out[d] = best; }
    const x = out.x ? dx + out.x.move : Math.round((n.x0 + dx) / KISI) * KISI - n.x0, y = out.y ? dy + out.y.move : Math.round((n.y0 + dy) / KISI) * KISI - n.y0; return [x, y, out];
  };
  const lines = (n, s) => { const L = []; if (s?.x) { const a = Math.min(n.y, s.x.m.y) - 12, b = Math.max(n.y + n.h, s.x.m.y + s.x.m.h) + 12; L.push(`left:${s.x.line}px;top:${a}px;width:1px;height:${b - a}px`); } if (s?.y) { const a = Math.min(n.x, s.y.m.x) - 12, b = Math.max(n.x + n.w, s.y.m.x + s.y.m.w) + 12; L.push(`left:${a}px;top:${s.y.line}px;width:${b - a}px;height:1px`); } guide.innerHTML = L.map(p => `<i style="${p}"></i>`).join(''); };

  function store() {      // letak tidak boleh negatif, jadi seluruh gambar digeser bila ada yang keluar di kiri atau atas
    const p = o.min ?? 0, mx = Math.min(...o.nodes.map(n => n.x)), my = Math.min(...o.nodes.map(n => n.y)), sx = mx < p ? p - mx : 0, sy = my < (o.top ?? p) ? (o.top ?? p) - my : 0;
    if (sx || sy) { o.nodes.forEach(n => { n.x += sx; n.y += sy; put(n); }); sc.scrollLeft += sx * k; sc.scrollTop += sy * k; o.redraw(null); }
    size(); fit(); o.save(Object.fromEntries(o.nodes.map(n => [n.id, [Math.round(n.x), Math.round(n.y)]])));
  }
  // Satu seretan: `move(e)` setiap gerak, `end(ok)` saat dilepas atau dibatalkan dengan Escape. Kanvas ikut bergulir di tepinya
  function track(e0, move, end, still = false) {
    let last = e0, raf = 0; active = v;
    const step = () => { const r = sc.getBoundingClientRect(), by = (p, a, b) => p < a + 24 ? -10 : p > b - 24 ? 10 : 0, dx = by(last.clientX, r.left, r.right), dy = by(last.clientY, r.top, r.bottom); if (!still && (dx || dy) && last !== e0) { const x = sc.scrollLeft, y = sc.scrollTop; sc.scrollBy(dx, dy); if (sc.scrollLeft !== x || sc.scrollTop !== y) move(last); } raf = requestAnimationFrame(step); };
    const on = e => { last = e; move(e); }, done = ok => { cancelAnimationFrame(raf); removeEventListener('pointermove', on); removeEventListener('pointerup', up); removeEventListener('pointercancel', no); removeEventListener('keydown', key, true); active = null; end(ok); };
    const up = () => done(true), no = () => done(false), key = e => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); done(false); } };
    addEventListener('pointermove', on); addEventListener('pointerup', up); addEventListener('pointercancel', no); addEventListener('keydown', key, true); raf = requestAnimationFrame(step);
  }
  let swallow = false;                                  // klik sesudah menyeret tidak membuka data
  g.addEventListener('click', e => { const id = e.target.closest('[data-id]')?.dataset.id; if (swallow) { swallow = false; e.stopPropagation(); e.preventDefault(); return; }
    if (id && (e.shiftKey || e.ctrlKey || e.metaKey)) { e.stopPropagation(); e.preventDefault(); sel.has(id) ? sel.delete(id) : sel.add(id); mark(); } }, true);

  sc.onpointerdown = e => {
    if (active || e.target.closest('input,select,textarea,[data-tangan]')) return; swallow = false;
    const r = sc.getBoundingClientRect(); if (e.clientX > r.left + sc.clientWidth || e.clientY > r.top + sc.clientHeight) return;      // batang gulir
    if (e.button === 1 || e.button === 0 && space) { e.preventDefault(); const x = sc.scrollLeft, y = sc.scrollTop; sc.classList.add('geser'); return track(e, m => { sc.scrollLeft = x + e.clientX - m.clientX; sc.scrollTop = y + e.clientY - m.clientY; }, () => { sc.classList.remove('geser'); swallow = true; setTimeout(() => { swallow = false; }); }); }
    if (e.button) return; const id = e.target.closest('[data-id]')?.dataset.id;
    if (id && N.has(id)) return dragBoxes(e, id);
    if (e.target.closest('button,a,[data-l]')) return;
    // Bingkai pilihan di tempat kosong
    const [x0, y0] = at(e), keep = e.shiftKey || e.ctrlKey ? new Set(sel) : new Set(); let band = null;
    track(e, m => { const [x, y] = at(m), a = Math.min(x0, x), b = Math.min(y0, y), w = Math.abs(x - x0), h = Math.abs(y - y0); if (!band && Math.hypot(w, h) * k < 4) return; if (!band) { band = document.createElement('div'); band.className = 'bingkai'; g.append(band); } Object.assign(band.style, {left: a + 'px', top: b + 'px', width: w + 'px', height: h + 'px'});
      setSel([...keep, ...o.nodes.filter(n => n.x < a + w && n.x + n.w > a && n.y < b + h && n.y + n.h > b).map(n => n.id)]); }, () => { if (band) band.remove(); else if (!keep.size && sel.size) setSel([]); });
  };
  function dragBoxes(e, id) {
    const n = N.get(id), from = [sc.scrollLeft, sc.scrollTop]; let ids = null, still, snaps = null;
    track(e, m => {
      const dx = (m.clientX - e.clientX) / k, dy = (m.clientY - e.clientY) / k;
      if (!ids) { if (Math.hypot(dx, dy) * k < 4) return; if (!sel.has(id)) setSel(o.click ? [id] : []); ids = sel.has(id) ? [...sel].filter(i => N.has(i)) : [id]; still = o.nodes.filter(x => !ids.includes(x.id)); ids.forEach(i => { const x = N.get(i); x.x0 = x.x; x.y0 = x.y; box.get(i)?.classList.add('angkat'); }); g.classList.add('seret'); }
      const [x, y, s] = snap(n, dx + (sc.scrollLeft - from[0]) / k, dy + (sc.scrollTop - from[1]) / k, m.altKey ? [] : still); snaps = s;
      ids.forEach(i => { const q = N.get(i); q.x = q.x0 + x; q.y = q.y0 + y; put(q); }); lines(n, snaps); o.redraw(new Set(ids));
    }, ok => { if (!ids) { o.idle?.(); return; } swallow = true; setTimeout(() => { swallow = false; }); g.classList.remove('seret'); guide.innerHTML = ''; ids.forEach(i => box.get(i)?.classList.remove('angkat'));
      if (!ok) { ids.forEach(i => { const q = N.get(i); q.x = q.x0; q.y = q.y0; put(q); }); o.redraw(null); return; }
      if (ids.some(i => N.get(i).x !== N.get(i).x0 || N.get(i).y !== N.get(i).y0)) store(); });
  }
  sc.onwheel = e => { if (e.ctrlKey || e.metaKey) { e.preventDefault(); zoom(e.deltaY < 0 ? 1.1 : 1 / 1.1, e); } };
  let later;
  sc.onkeydown = e => {
    if (e.target.closest('input,select,textarea')) return;
    const step = {ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1]}[e.key], ids = [...sel].filter(i => N.has(i));
    if (step && ids.length) { e.preventDefault(); const by = e.shiftKey ? 20 : KISI; ids.forEach(i => { const n = N.get(i); n.x += step[0] * by; n.y += step[1] * by; put(n); }); o.redraw(new Set(ids)); clearTimeout(later); active = v; later = setTimeout(() => { active = null; store(); }, 500); }
    if (e.key === 'Escape' && sel.size && !active) { e.preventDefault(); setSel([]); }
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'a') { e.preventDefault(); setSel(o.nodes.map(n => n.id)); }
    if (e.key === ' ' && !e.target.closest('button')) { e.preventDefault(); space = true; sc.classList.add('siap'); }
    if ((e.key === 'Delete' || e.key === 'Backspace') && sel.size && o.remove) { e.preventDefault(); o.remove([...sel]); }
  };
  sc.onkeyup = e => { if (e.key === ' ') { space = false; sc.classList.remove('siap'); } }; sc.tabIndex = -1;
  sc.addEventListener('pointerdown', e => { if (!e.target.closest('button,input,select')) sc.focus({preventScroll: true}); });
  size(); fit(); mark();
  return {sc, g, N, box, at, fit, zoom, setSel, mark, put, track, scale: () => k, size: () => [W, H]};
}

// ---- Kanvas menjadi SVG (T8-4): kotak, tulisan, ikon, dan garisnya ditulis ulang seperti yang tampil, dengan warna tema terang
const SIFAT = ['fill', 'stroke', 'stroke-width', 'stroke-dasharray', 'stroke-opacity', 'stroke-linecap', 'stroke-linejoin', 'fill-opacity', 'opacity', 'paint-order'], TULIS = ['font-size', 'font-weight', 'text-anchor'];
export function photo(g, {title = '', sub = '', foot = ''} = {}) {
  const root = document.documentElement, was = root.dataset.tema, form = g.style.transform, P = 20, W = g.offsetWidth, H = g.offsetHeight, states = [g, ...g.querySelectorAll('.on,.pilihan')].map(e => [e, e.className.baseVal ?? e.className]);
  root.dataset.tema = 'terang'; g.style.transform = 'none'; states.forEach(([e]) => e.classList.remove('dim', 'on', 'pilihan'));
  try {
    const O = g.getBoundingClientRect(), f = n => +n.toFixed(2), clear = c => !c || c === 'transparent' || /, 0\)$/.test(c);
    const drawing = (s, r) => { const copy = s.cloneNode(true), A = [s, ...s.querySelectorAll('*')], B = [copy, ...copy.querySelectorAll('*')]; A.forEach((a, i) => { const cs = getComputedStyle(a), b = B[i]; if (a.hasAttribute('data-tanpa')) { b.setAttribute('data-buang', ''); return; } if (i) { for (const p of [...SIFAT, ...(/^(text|tspan)$/.test(a.tagName) ? TULIS : [])]) { const x = cs.getPropertyValue(p); if (x && !(p === 'paint-order' && x === 'normal') && !(p.endsWith('opacity') && x === '1') && !(p === 'stroke-dasharray' && x === 'none')) b.setAttribute(p, x); } } b.removeAttribute('class'); b.removeAttribute('style'); for (const x of [...b.attributes]) if (x.name.startsWith('data-') || x.name.startsWith('aria-')) b.removeAttribute(x.name); });
      copy.querySelectorAll('[data-buang]').forEach(x => x.remove()); copy.setAttribute('x', f(r.left - O.left)); copy.setAttribute('y', f(r.top - O.top)); copy.setAttribute('width', f(r.width)); copy.setAttribute('height', f(r.height)); copy.setAttribute('overflow', 'visible'); return new XMLSerializer().serializeToString(copy); };
    const words = (t, cs, box) => { const range = document.createRange(); range.selectNodeContents(t); const r = range.getClientRects()[0], text = t.data.replace(/\s+/g, ' ').trim(); if (!r || !text) return ''; const px = parseFloat(cs.fontSize), bold = +cs.fontWeight >= 600, room = box.right - r.left + 1, show = wide(text, px, bold) > room + 2 ? cut(text, room, px * (bold ? 1.06 : 1)) : text;
      return `<text x="${f(r.left - O.left)}" y="${f(r.top - O.top + r.height * .8)}" font-size="${px}"${bold ? ` font-weight="${cs.fontWeight}"` : ''} fill="${cs.color}">${esc(show)}</text>`; };
    const walk = el => {
      if (el.hasAttribute('data-tanpa')) return ''; const cs = getComputedStyle(el); if (cs.display === 'none' || cs.visibility === 'hidden') return '';
      const r = el.getBoundingClientRect(), tag = el.tagName.toLowerCase(); if (tag === 'svg') return drawing(el, r); if (tag === 'img') return `<image href="${esc(el.src)}" x="${f(r.left - O.left)}" y="${f(r.top - O.top)}" width="${f(r.width)}" height="${f(r.height)}"/>`;
      let out = ''; const less = [...el.children].filter(x => x.hasAttribute('data-tanpa') && x.offsetParent && getComputedStyle(x).position === 'static').reduce((a, x) => a + x.offsetHeight, 0), h = r.height - less;
      const sides = ['Top', 'Right', 'Bottom', 'Left'].map(s => cs[`border${s}Style`] === 'none' ? 0 : parseFloat(cs[`border${s}Width`])), all = sides.every(x => x > 0), w = all ? sides[0] : 0, bg = cs.backgroundColor;
      if (el !== g && (all || !clear(bg))) out += `<rect x="${f(r.left - O.left + w / 2)}" y="${f(r.top - O.top + w / 2)}" width="${f(Math.max(0, r.width - w))}" height="${f(Math.max(0, h - w))}" rx="${f(Math.min(parseFloat(cs.borderTopLeftRadius) || 0, h / 2, r.width / 2))}" fill="${clear(bg) ? 'none' : bg}"${all ? ` stroke="${cs.borderTopColor}" stroke-width="${w}"${cs.borderTopStyle === 'dashed' ? ' stroke-dasharray="5 4"' : ''}` : ''}/>`;
      if (!all && sides[2] && el !== g) out += `<path d="M${f(r.left - O.left)} ${f(r.top - O.top + r.height - sides[2] / 2)}h${f(r.width)}" stroke="${cs.borderBottomColor}" stroke-width="${sides[2]}"/>`;
      for (const n of el.childNodes) out += n.nodeType === 3 ? words(n, cs, r) : n.nodeType === 1 ? walk(n) : ''; return out;
    };
    const body = walk(g), css = getComputedStyle(root), ink = css.getPropertyValue('--ink').trim(), mute = css.getPropertyValue('--mute').trim(); let y = P, head = '';
    const full = Math.max(W, 320); if (title) { y += 15; head += `<text x="${P}" y="${y}" font-size="16" font-weight="600" fill="${ink}">${esc(cut(title, full, 17))}</text>`; y += 6; } if (sub) { y += 13; head += `<text x="${P}" y="${y}" fill="${mute}">${esc(cut(sub, full))}</text>`; y += 6; } y += 10;
    const T = y + H + (foot ? 34 : P), F = full + 2 * P; if (foot) head += `<text x="${P}" y="${T - 12}" font-size="11" fill="${mute}">${esc(cut(foot, full, 11))}</text>`;
    return `<svg xmlns="http://www.w3.org/2000/svg" width="${F}" height="${Math.ceil(T)}" viewBox="0 0 ${F} ${Math.ceil(T)}" font-family="Segoe UI,Arial,sans-serif" font-size="12"><rect width="100%" height="100%" fill="#fff"/>${head}<g transform="translate(${P} ${y})">${body}</g></svg>`;
  } finally { states.forEach(([e, c]) => e.setAttribute('class', c)); g.style.transform = form; if (was === undefined) delete root.dataset.tema; else root.dataset.tema = was; }
}
