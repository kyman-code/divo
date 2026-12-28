// Diagram (D-08, T8): tampilan Proses, RES, dan PFD di kanvas yang sama. Klik membuka datanya, seret memindahkannya.
import {tr} from './bahasa.js';
import {$, esc, ic} from './dasar.js';
import {layers, arrange, png} from './gambar.js';
import {canvas, curve, place, extent, photo, zooms, busy} from './kanvas.js';
import {resHtml} from './res.js';
import {drawPfd} from './pfd.js';

const PW = 188, FW = 122, HEAD = 28, ROW = 25, FH = 30, GAP = 38, KIND = {semua: null, energi: ['energi'], bahan: ['bahan', 'antara', 'produk']};
const picks = {}, chosen = key => picks[key] ||= new Set();      // kotak yang sedang dipilih di setiap tampilan

// Tampilan di kanvas yang sama: RES (sistem energi), Proses (susunan model), dan PFD (gambar pabrik)
const views = ui => `<span class="pilih" role="group" aria-label="${tr('Tampilan diagram')}">${[['res', tr('RES'), tr('Dari sumber energi sampai produk')], ['proses', tr('Proses##tampilan'), tr('Susunan proses, teknologi, dan alirannya')], ['pfd', tr('PFD'), tr('Gambar pabrik dengan alat, neraca massa, dan neraca energi')]].map(([k, n, t]) => `<button data-dv="${k}" aria-pressed="${k === ui.dv}" title="${t}">${n}</button>`).join('')}</span>`;
const tidy = on => `<button data-rapi${on ? '' : ' disabled'} title="${on ? tr('Kembalikan semua kotak ke susunan bawaan') : tr('Susunannya sudah bawaan')}">${ic('rapi')}<span>${tr('Rapikan otomatis')}</span></button>`;
const shot = () => `<button data-foto title="${tr('Simpan gambar')}" aria-label="${tr('Simpan gambar')}">${ic('gambar')}</button>`;
const hint = () => `<span>${tr('Seret kotak untuk memindahkannya. Shift+klik atau bingkai pilihan memilih beberapa sekaligus.')}</span>`;
// Gambar PNG atau SVG dari kanvas yang tampil, termasuk letak yang sudah digeser
function photoMenu(e, v, {popup, saveAs, api, S}, name, sub) {
  const b = e.target.closest('[data-foto]'); if (!b) return false; const r = b.getBoundingClientRect(), g = v.querySelector('.dg');
  const save = ext => () => saveAs({title: tr('Simpan gambar'), kinds: ext, name: `${S.name} - ${name} - ${sub}`.replace(/[\\/:*?"<>|]/g, '-') + '.' + ext, put: async (path, overwrite) => { const s = photo(g, {title: name, sub, foot: [S.name, S.label.toLowerCase(), tr('dibuat dengan Divo')].filter(Boolean).join(', ')}); return api('save_image', {path, overwrite, data: ext === 'png' ? await png(s, 2) : s}); }});
  popup([[tr('Gambar PNG…'), save('png'), '', {off: !g}], [tr('Gambar SVG…'), save('svg'), '', {off: !g}]], r.left, r.bottom); return true;
}
// Yang sama di ketiga tampilan: ganti tampilan, perbesaran, simpan gambar, dan rapikan
function common(e, v, p, C, key, name) {
  const z = e.target.closest('[data-z]')?.dataset.z; if (turn(e, v, p) || photoMenu(e, v, p, name, [p.own(p.ui.sc), v.querySelector('#ry')?.value].filter(Boolean).join(', '))) return true;
  if (z) { C?.zoom(z); return true; } if (e.target.closest('[data-rapi]')) { chosen(key).clear(); p.go('letak', {tampilan: key, isi: null}); return true; } return false;
}
const keep = v => { const o = v.querySelector('.dscroll'); return o && [o.scrollLeft, o.scrollTop]; };

async function drawRes(v, p) {
  const {api, ui, bad, pick, supply, go} = p, d = await api('diagram', {scenario: ui.sc, what: 'res', year: ui.ry || null, detail: ui.rd ||= 'proses'}); if (ui.view !== 'diagram' || ui.dv !== 'res') return; if (busy()) return;
  const old = keep(v), pic = d.nodes.length ? resHtml(d, bad) : null, Y = d.years, key = `res:${ui.rd}`;
  v.innerHTML = `<div class="ctl one">${views(ui)}<label>${tr('Rincian permintaan')}<select id="rd">${[['proses', tr('Per proses')], ['teknologi', tr('Per teknologi')]].map(([k, n]) => `<option value="${k}"${k === ui.rd ? ' selected' : ''}>${n}</option>`).join('')}</select></label>${Y.length ? `<label>${tr('Tahun')}<select id="ry">${Y.map(y => `<option${y === d.year ? ' selected' : ''}>${y}</option>`).join('')}</select></label>` : ''}${zooms()}<span class="r">${tidy(!!d.letak)}${shot()}<button data-pasok>${ic('tambah')}${tr('Tambah pemasok…')}</button></span></div>
  <div class="scroll dscroll">${d.usang ? `<div class="note">${tr('Tebal garis berasal dari hasil sebelum data terakhir diubah.')}<button data-c="run">${tr('Hitung (F9)')}</button></div>` : ''}${pic ? `<div class="dcanvas"><div class="dg res">${pic.html}</div></div>
  <p class="mute rket"><span class="rs bebas contoh"></span>${tr('Dipilih solver')}<span class="rs contoh"></span>${tr('Ditentukan data atau pangsa Anda')}${Y.length ? `<span>${tr('Tebal garis mengikuti besar aliran energi di tahun {0}.', d.year)}</span>` : `<span>${ui.sc === 'Data dasar' ? tr('Pilih salah satu skenario untuk melihat tebal garis menurut besar aliran.') : tr('Hitung skenario ini supaya tebal garis mengikuti besar aliran.')}</span>`}${d.rec ? `<span>${tr('Garis putus-putus: REC mengubah emisi listrik berbasis pasar, bukan jumlah listrik yang mengalir.')}</span>` : ''}${hint()}</p>` : `<p class="empty">${tr('Belum ada energi yang terhubung. Tambahkan pemasok, atau teknologi yang memakai energi.')}</p>`}${d.loose.length ? `<div class="dloose"><span class="mute">${tr('Belum terhubung ke teknologi mana pun:')}</span>${d.loose.map(f => `<button class="df ${f.kind}" data-go="${esc(f.k)}">${ic(f.kind)}<span>${esc(f.n)}</span></button>`).join('')}</div>` : ''}</div>`;
  const sc = v.querySelector('.dscroll'), g = v.querySelector('.dg'); let C = null;
  if (pic) { const P = [...g.querySelectorAll('[data-l]')], B = [...g.querySelectorAll('.rs')], R = [...g.querySelectorAll('.rp')];
    C = canvas(v, {nodes: pic.nodes, W: pic.W, H: pic.H, pad: 16, min: 16, top: 42, below: 74, sel: chosen(key), redraw: ids => pic.links.forEach((l, i) => { if (!ids || ids.has(l.a) || ids.has(l.b)) P[i].setAttribute('d', pic.path(l)); }), sized: (W, H) => { R.forEach(r => { r.style.height = H + 'px'; }); const last = R.at(-1); if (last) last.style.width = W - last.offsetLeft + 'px'; }, idle: () => {}, save: isi => go('letak', {tampilan: key, isi})});
    const mark = id => { const near = new Set([id]); g.classList.toggle('dim', !!id); P.forEach((p, i) => { const l = pic.links[i], on = !!id && (l.a === id || l.b === id); p.classList.toggle('on', on); if (on) near.add(l.a).add(l.b); }); B.forEach(b => b.classList.toggle('on', !!id && near.has(b.dataset.id))); };
    g.onpointerover = g.onfocusin = e => busy() || mark(e.target.closest('.rs')?.dataset.id); g.onpointerleave = g.onfocusout = () => mark(); }
  if (old) [sc.scrollLeft, sc.scrollTop] = old;
  v.onclick_ = e => { if (common(e, v, p, C, key, tr('RES'))) return; const to = e.target.closest('[data-go]')?.dataset.go; if (to) pick(to); if (e.target.closest('[data-pasok]')) supply(); };
  v.querySelector('#rd').onchange = e => { ui.rd = e.target.value; drawRes(v, p); }; const ry = v.querySelector('#ry'); if (ry) ry.onchange = e => { ui.ry = +e.target.value; drawRes(v, p); };
}
const turn = (e, v, p) => { const k = e.target.closest('[data-dv]')?.dataset.dv; if (!k || k === p.ui.dv) return !!k; p.ui.dv = k; v.innerHTML = ''; drawDiagram(v, p); return true; };
const tools = {views, tidy, shot, hint, common, keep, chosen};

export async function drawDiagram(v, all) {
  const {api, S, ui, bad, pick, menu, add, go} = all; v.onclick_ = null; if ((ui.dv ||= 'proses') === 'res') return drawRes(v, all); if (ui.dv === 'pfd') return drawPfd(v, all, tools);
  const d = await api('diagram', {scenario: ui.sc}); if (ui.view !== 'diagram' || ui.dv !== 'proses' || busy()) return;
  const show = KIND[ui.dg ||= 'semua'], flows = d.flows.filter(f => !show || show.includes(f.kind)), names = new Set(flows.map(f => f.n));
  const links = [], nodes = [];
  for (const p of d.procs) { nodes.push({id: p.k, p, w: PW, h: HEAD + ROW * Math.max(1, p.techs.length) + 30});
    for (const [dir, key] of [['in', 'uses'], ['out', 'makes']]) for (const f of new Set(p.techs.flatMap(t => t[key]))) if (names.has(f)) links.push(dir === 'in' ? {a: 'f:' + f, b: p.k, f, dir} : {a: p.k, b: 'f:' + f, f, dir}); }
  const linked = new Set(links.map(l => l.f)), loose = flows.filter(f => !linked.has(f.n));
  flows.filter(f => linked.has(f.n)).forEach(f => nodes.push({id: 'f:' + f.n, f, w: FW, h: FH}));
  const N = new Map(nodes.map(n => [n.id, n])), at = nodes.length ? layers(nodes.map(n => n.id), links) : new Map(), cols = [];
  nodes.forEach(n => (cols[at.get(n.id)] ||= []).push(n.id)); const C = cols.filter(Boolean), tall = C.map(c => c.reduce((a, i) => a + N.get(i).h, 0) + 26 * (c.length - 1)), H = Math.max(120, ...tall) + 10;
  const y = arrange(C, links, i => N.get(i).h, 26, H); let at_ = 0;
  C.forEach(c => { const w = Math.max(...c.map(i => N.get(i).w)); c.forEach(i => { const n = N.get(i); n.x = n.ax = Math.round(at_ + (w - n.w) / 2); n.y = n.ay = Math.round(y.get(i)); }); at_ += w + GAP; });
  const backs = links.filter(l => l.back), W = Math.max(300, at_ - GAP), T = H + (backs.length ? 24 + backs.length * 14 : 0), key = `proses:${ui.dg}`, moved = place(nodes, d.letak[ui.dg]);
  // Setiap garis masuk atau keluar di ketinggiannya sendiri, supaya tidak menumpuk
  const port = new Map(links.map(l => [l, {}])); for (const n of nodes) for (const side of ['a', 'b']) { const o = side === 'a' ? 'b' : 'a', L = links.filter(l => l[side] === n.id).sort((p, q) => (p.back && !moved ? 1e6 : N.get(p[o]).y) - (q.back && !moved ? 1e6 : N.get(q[o]).y)); L.forEach((l, i) => { port.get(l)[side] = n.h * (i + 1) / (L.length + 1); }); }
  backs.forEach((l, i) => { l.lane = H + 12 + 14 * i; }); const still = n => n.x === n.ax && n.y === n.ay;
  const path = l => { const a = N.get(l.a), b = N.get(l.b), s = port.get(l), ya = a.y + s.a, yb = b.y + s.b; if (!l.back || !still(a) || !still(b)) return curve(a, b, ya, yb); const x0 = a.x + a.w, x1 = b.x - 5; return `M${x0} ${ya}C${x0 + 34} ${ya} ${x0 + 34} ${l.lane} ${x0} ${l.lane}H${x1}C${x1 - 34} ${l.lane} ${x1 - 34} ${yb} ${x1} ${yb}`; };
  const flag = k => bad[k] ? `<b class="salah" title="${esc(bad[k])}" aria-label="${tr('Bermasalah')}">!</b>` : '';
  const box = n => { const pos = `left:${n.x}px;top:${n.y}px;width:${n.w}px;height:${n.h}px`;
    return n.f ? `<button class="df ${n.f.kind}" data-id="${esc(n.id)}" data-go="${esc(n.f.k)}" data-f="${esc(n.f.n)}" style="${pos}" title="${tr('Buka data {0}', esc(n.f.n))}">${ic(n.f.kind)}<span>${esc(n.f.n)}</span>${flag(n.f.k)}</button>` :
      `<section class="dp" data-id="${esc(n.id)}" style="${pos}" aria-label="${tr('Proses {0}', esc(n.p.n))}"><button class="dh" data-go="${esc(n.p.k)}" title="${tr('Buka tabel semua teknologi di {0}', esc(n.p.n))}">${ic('proses')}<span>${esc(n.p.n)}</span></button>${n.p.techs.map(t => `<button class="dt" data-go="${esc(t.k)}" data-t="${esc(t.n)}" title="${tr('Buka data {0}', esc(t.n))}">${ic('teknologi')}<span>${esc(t.n)}</span>${flag(t.k)}</button>`).join('') || `<span class="mute dt">${tr('Belum ada teknologi')}</span>`}<button class="da" data-tanpa data-dadd="${esc(n.p.k)}">${ic('tambah')}${tr('Tambah teknologi')}</button></section>`; };
  const old = keep(v);
  v.innerHTML = `<div class="ctl one">${views(ui)}<label>${tr('Aliran')}<select id="dg">${[['semua', tr('Semua')], ['energi', tr('Energi')], ['bahan', tr('Bahan dan produk')]].map(([k, n]) => `<option value="${k}"${k === ui.dg ? ' selected' : ''}>${n}</option>`).join('')}</select></label>${zooms()}<span class="r">${tidy(!!d.letak[ui.dg])}${shot()}<button data-more>${ic('tambah')}${tr('Tambah…')}</button></span></div>
  <div class="scroll dscroll"><div class="dcanvas"><div class="dg"><svg aria-hidden="true"><defs><marker id="ujung" viewBox="0 0 8 8" refX="6" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0l8 4-8 4z" fill="var(--axis)"/></marker></defs>${links.map((l, i) => `<path data-l="${i}" d="${path(l)}" fill="none" stroke="var(--axis)" stroke-width="1.5" marker-end="url(#ujung)"/>`).join('')}</svg>${nodes.map(box).join('')}</div></div>${nodes.length ? `<p class="mute rket">${hint()}</p>` : ''}${loose.length ? `<div class="dloose"><span class="mute">${tr('Belum terhubung ke teknologi mana pun:')}</span>${loose.map(f => `<button class="df ${f.kind}" data-go="${esc(f.k)}" title="${tr('Buka data {0}', esc(f.n))}">${ic(f.kind)}<span>${esc(f.n)}</span></button>`).join('')}</div>` : ''}${d.procs.length ? '' : `<p class="empty">${tr('Belum ada proses. Tambahkan produk, lalu teknologi yang membuatnya.')}</p>`}</div>`;
  const sc = v.querySelector('.dscroll'), g = v.querySelector('.dg');
  const P = [...g.querySelectorAll('[data-l]')], tech = new Map(d.procs.flatMap(p => p.techs.map(t => [t.n, {...t, p: p.k}])));
  const mark = (t, f) => { const on = l => t ? (l.a === t.p && t.makes.includes(l.f)) || (l.b === t.p && t.uses.includes(l.f)) : f ? l.f === f : false, any = t || f; g.classList.toggle('dim', !!any); P.forEach((p, i) => p.classList.toggle('on', !!any && on(links[i])));
    g.querySelectorAll('.df,.dt').forEach(b => b.classList.toggle('on', !!any && (t ? b.dataset.t === t.n || t.uses.includes(b.dataset.f) || t.makes.includes(b.dataset.f) : b.dataset.f === f || !!b.dataset.t && [...tech.get(b.dataset.t).uses, ...tech.get(b.dataset.t).makes].includes(f)))); };
  g.onpointerover = g.onfocusin = e => { if (busy()) return; const b = e.target.closest('button'); mark(tech.get(b?.dataset.t), b?.dataset.f); }; g.onpointerleave = g.onfocusout = () => mark();
  const K = canvas(v, {nodes, W, H: T, below: loose.length ? 100 : 60, sel: chosen(key), redraw: ids => links.forEach((l, i) => { if (!ids || ids.has(l.a) || ids.has(l.b)) P[i].setAttribute('d', path(l)); }), save: isi => go('letak', {tampilan: key, isi})}); if (old) [sc.scrollLeft, sc.scrollTop] = old;
  v.onclick_ = e => { if (common(e, v, all, K, key, tr('Diagram proses'))) return; const to = e.target.closest('[data-go]')?.dataset.go, a = e.target.closest('[data-dadd]')?.dataset.dadd, m = e.target.closest('[data-more]');
    if (to) pick(to); if (a) add(a); if (m) { const r = m.getBoundingClientRect(); menu(r.left, r.bottom); } };
  $('#dg').onchange = e => { ui.dg = e.target.value; drawDiagram(v, all); };
}
