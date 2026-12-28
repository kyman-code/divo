// Rumus di layar: pemilih fungsi (tombol fx), saran saat mengetik, dan letak kesalahan. Daftar fungsinya dari server, jadi sama dengan yang dihitung.
import {tr, bhs} from './bahasa.js';
import {$, esc, num, api} from './dasar.js';
import {plot} from './grafik.js';

let list = null, lang = '';
export async function functions() {
  if (!list || lang !== bhs.kode) { list = await api('fx_list'); lang = bhs.kode; list.by = Object.fromEntries(list.fungsi.map(f => [f.n.toLowerCase(), f])); }
  return list;
}
const WORD = /[\p{L}_][\p{L}\p{N}_]*/gu;

// Fungsi tempat kursor berada: {f, start, arg}. Tanpa kursor: fungsi pertama yang tertulis
export function functionAt(text, at = null) {
  if (!list) return null;
  if (at === null) return [...text.matchAll(WORD)].map(m => list.by[m[0].toLowerCase()]).find(Boolean) || null;
  const open = []; let quote = false, square = false;
  for (let i = 0; i < at; i++) {
    const c = text[i];
    if (c === '"') quote = !quote; if (quote) continue;
    if (c === '[') square = true; if (c === ']') square = false; if (square) continue;
    if (c === '(') open.push({i, arg: 0}); else if (c === ')') open.pop(); else if ((c === ',' || c === ';') && open.length) open.at(-1).arg++;
  }
  for (const o of open.reverse()) { const m = /([\p{L}_][\p{L}\p{N}_]*)\s*$/u.exec(text.slice(0, o.i)), f = m && list.by[m[1].toLowerCase()]; if (f) return {f, arg: o.arg}; }
  return null;
}
const signature = (f, arg) => {
  const loop = f.lagi.length, first = f.isi.filter(x => !x.ulang && !x.boleh).length, on = i => i === arg || loop && arg >= first && i >= first && i < first + loop && (arg - first) % loop === i - first;
  const args = [...f.isi.filter(x => !x.ulang && !x.boleh), ...f.lagi].map((x, i) => on(i) ? `<b>${esc(x.n)}</b>` : esc(x.n));
  return `${esc(f.n)}(${[...args, ...(loop ? ['…'] : []), ...f.isi.filter(x => x.boleh).map(x => `<i>${esc(x.n)}</i>`)].join(', ')})`;
};

// Nama cabang yang panjang dipotong di tengah, supaya variabelnya tetap terbaca
const two = x => { const i = x.ref ? x.n.lastIndexOf(':', x.n.indexOf(':')) : -1; return i > 0 ? `<b title="${esc(x.n)}"><i>${esc(x.n.slice(0, i))}</i><u>${esc(x.n.slice(i))}</u></b>` : `<b title="${esc(x.n)}">${esc(x.n)}</b>`; };

// ---- Saran saat mengetik (T6-3). `names()` memberi janji daftar nama; `help(nama)` membuka halaman fungsinya
export function suggest(input, {names, help, only = false}) {
  const box = document.createElement('div'); box.className = 'saran'; box.hidden = true; (input.closest('dialog') || document.body).append(box);
  let items = [], on = -1, from = 0, dead = false;
  const hide = () => { box.hidden = true; items = []; on = -1; };
  const place = () => {
    const r = input.getBoundingClientRect(), w = box.offsetWidth, h = box.offsetHeight, up = r.bottom + h > innerHeight - 4 && r.top > h;
    // Dialog memakai lapisan sendiri; letaknya tetap dihitung dari layar
    box.style.left = Math.max(2, Math.min(r.left, innerWidth - w - 4)) + 'px'; box.style.top = (up ? r.top - h - 2 : r.bottom + 2) + 'px';
  };
  const paint = () => { box.querySelectorAll('button[data-s]').forEach((b, i) => b.classList.toggle('on', i === Math.max(0, on))); box.querySelector('.on')?.scrollIntoView({block: 'nearest'}); };
  const take = k => {
    const x = items[k]; if (!x) return;
    let end = input.selectionStart; if (x.ref && input.value[end] === ']') end++;
    const text = x.ref ? `[${x.n}]` : x.f.polos && !x.f.isi.some(a => !a.boleh) ? x.f.n : `${x.f.n}(`;
    input.setRangeText(text, from, end, 'end'); hide(); input.dispatchEvent(new Event('input', {bubbles: true}));
  };
  async function look() {
    const text = input.value, at = input.selectionStart, L = await functions(), head = text.slice(0, at);
    if (dead || input.value !== text) return;
    const square = head.lastIndexOf('[') > head.lastIndexOf(']') ? head.lastIndexOf('[') : -1, quoted = (head.match(/"/g) || []).length % 2;
    let words = [], word = '';
    if (square >= 0) { from = square; word = head.slice(square + 1).trimStart().toLowerCase(); }
    else if (!quoted) { const m = /(^|[^\p{L}\p{N}_.])((?:[\p{L}_][\p{L}\p{N}_.]*)(?:(?: +|:)[\p{L}\p{N}_.()&-]*)*)$/u.exec(head); if (m) { from = at - m[2].length; word = m[2].toLowerCase(); } }
    items = [];
    if (word || square >= 0) {
      const known = await names(); if (dead || input.value !== text) return;
      const starts = square >= 0 ? [[from, word]] : [...word.matchAll(/(?:^|[ :])(?=[\p{L}_])/gu)].map(m => m.index + m[0].length).map(i => [from + i, word.slice(i)]);
      for (const [i, w] of starts) {
        if (w.length < 1 && square < 0) continue;
        const near = known.filter(n => n[0].toLowerCase().startsWith(w)), own = known.filter(n => n[2] && n[0].toLowerCase().split(':').slice(1).join(':').startsWith(w)), in_ = w.length > 1 ? known.filter(n => n[0].toLowerCase().includes(w)) : [];
        const fn = square < 0 && !only ? L.fungsi.filter(f => f.n.toLowerCase().startsWith(w)) : [];
        const got = [...fn.map(f => ({f, n: f.n, t: f.t})), ...[...new Set([...near, ...own, ...in_])].map(n => ({ref: true, n: n[0], t: n[1]}))].slice(0, 60);
        if (got.length) { items = got; from = i; break; }
      }
      if (items.length === 1 && !items[0].ref && items[0].n.toLowerCase() === text.slice(from, at).toLowerCase() && items[0].f.polos) items = [];
    }
    on = -1;
    const here = !items.length && square < 0 && functionAt(text, at);
    if (!items.length && !here || document.activeElement !== input) return hide();
    box.innerHTML = items.length ? `<div class="isi">${items.map((x, i) => `<button type="button" tabindex="-1" data-s="${i}">${two(x)}<span>${esc(x.t)}</span></button>`).join('')}</div><small>${tr('Tab untuk memakai, panah untuk memilih')}</small>`
      : `<div class="tanda"><span>${signature(here.f, here.arg)}</span>${help ? `<button type="button" tabindex="-1" data-tanya="${here.f.n}" title="${tr('Penjelasan {0}', here.f.n)}">?</button>` : ''}</div>`;
    box.hidden = false; place(); if (items.length) paint();
  }
  const key = e => {
    if (box.hidden) return;
    const stop = () => { e.preventDefault(); e.stopImmediatePropagation(); };
    if (e.key === 'Escape' && items.length) { stop(); return hide(); }
    if (!items.length) return;
    if (e.key === 'ArrowDown') { stop(); on = Math.min(items.length - 1, on + 1); return paint(); }
    if (e.key === 'ArrowUp' && on >= 0) { stop(); on = Math.max(0, on - 1); return paint(); }
    if (e.key === 'Tab' && !e.shiftKey || e.key === 'Enter' && on >= 0) { stop(); take(Math.max(0, on)); }
  };
  const soon = e => { if (e.type === 'keyup' && !['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(e.key)) return; look().catch(hide); };
  const gone = () => setTimeout(() => { if (document.activeElement !== input) hide(); }, 120);
  box.onpointerdown = e => { e.preventDefault(); const b = e.target.closest('[data-s]'), q = e.target.closest('[data-tanya]'); if (b) take(+b.dataset.s); if (q) { hide(); help(q.dataset.tanya); } };
  input.addEventListener('keydown', key, true); input.addEventListener('input', soon); input.addEventListener('keyup', soon); input.addEventListener('pointerup', soon); input.addEventListener('blur', gone);
  return {close() { dead = true; box.remove(); input.removeEventListener('keydown', key, true); input.removeEventListener('input', soon); input.removeEventListener('keyup', soon); input.removeEventListener('pointerup', soon); input.removeEventListener('blur', gone); }};
}

// ---- Pemilih fungsi (T6-2)
const split = s => { const out = ['']; let d = 0, q = false, sq = false; for (const c of s) { if (c === '"') q = !q; if (!q) { if (c === '[') sq = true; if (c === ']') sq = false; if (!sq) { if (c === '(') d++; if (c === ')') d--; if (c === ',' && !d) { out.push(''); continue; } } } out[out.length - 1] += c; } return out.map(x => x.trim()); };
const call = t => { const m = /^\s*=?\s*([\p{L}_][\p{L}\p{N}_]*)\s*\(([\s\S]*)\)\s*$/u.exec(t), f = m && list.by[m[1].toLowerCase()]; if (!f) return null; let d = 0; for (const c of m[2]) { if (c === '(') d++; if (c === ')' && --d < 0) return null; } return {f, args: split(m[2])}; };

export async function picker({dlg, scenario, id, text = '', done, help}) {
  const L = await functions(), O = await api('fx_names', {scenario, id});
  text = text.replace(/^=\s*/, '');
  const had = call(text);
  let f = had?.f || null, args = had?.args || [], slot = [0, text.length], timer = 0, ticket = 0, tools = [];
  const isRef = x => x.x.startsWith('['), pick = (x, i, v) => f.n === 'ScenarioValue' && i === 0 ? O.skenario : f.n === 'Lookup' && i === 0 ? ['Linear', 'Step'] : null;
  // Isian untuk banyaknya argumen sekarang: wajib, ulangan, lalu pilihan
  const slots = () => {
    const must = f.isi.filter(x => !x.ulang && !x.boleh), may = f.isi.filter(x => x.boleh), n = f.lagi.length;
    const times = n ? Math.max(1 * !!f.isi.some(x => x.ulang), Math.floor((args.length - must.length) / n)) : 0;
    return [...must, ...Array.from({length: times}, () => f.lagi).flat().map(x => ({...x, ulang: true})), ...may];
  };
  // Titik awal deret waktu diisi angka sel ini sekarang, supaya pratinjaunya berangkat dari keadaan yang dikenal pengguna
  const year = x => /^(19|20|21)\d\d$/.test(x), here = y => { const v = O.sekarang?.[y - O.awal]; return typeof v === 'number' ? String(+v.toPrecision(3)) : null; };
  const fresh = () => { const a = f.isi.filter(x => !x.boleh).map(x => isRef(x) ? '' : f.n === 'ScenarioValue' ? `[${O.skenario[0] || ''}]` : x.x);
    if (f.k === 'deret') a.forEach((x, i) => { if (i % 2) return; if (+x > O.akhir) a[i] = String(O.akhir); a[i + 1] = here(+a[i]) ?? a[i + 1]; });
    return a; };
  const write = () => { const S_ = slots(), a = args.slice(); while (a.length && !a.at(-1) && S_[a.length - 1]?.boleh) a.pop(); return !a.length && f.polos ? f.n : `${f.n}(${a.join(', ')})`; };
  dlg({title: tr('Rumus untuk {0}', O.judul), wide: true, label: tr('Pakai rumus'), body: `<div class="fx"><div class="kiri"><input type="search" id="fx-q" placeholder="${tr('Cari fungsi')}" aria-label="${tr('Cari fungsi')}" autocomplete="off"><div class="daftar" role="listbox" aria-label="${tr('Fungsi')}"></div></div><div class="kanan"><div class="ket"></div><div class="isian"></div><label for="fx-t">${tr('Rumus')}</label><input type="text" id="fx-t" name="text" autocomplete="off" spellcheck="false" value="${esc(text)}"><p class="salah" role="alert"></p><div class="plot"></div></div></div>`,
    ok: v => done('=' + v.text.trim().replace(/^=\s*/, '')),
    ready: form => {
      const at = s => form.querySelector(s), box = at('#fx-t'), q = at('#fx-q'), err = at('.kanan .salah'), chart = at('.kanan .plot');
      const names = async () => O.nama, helped = help && (n => { $('#dlg').close(); help(n); });
      const watch = suggest(box, {names, help: helped}); $('#dlg').addEventListener('close', () => { watch.close(); tools.forEach(t => t.close()); clearTimeout(timer); ticket++; }, {once: true});
      const show = () => {
        const w = q.value.trim().toLowerCase(), hit = L.fungsi.filter(x => !w || (x.n + ' ' + x.t).toLowerCase().includes(w));
        at('.daftar').innerHTML = L.kelompok.map(([k, n]) => { const M = hit.filter(x => x.k === k); return M.length ? `<em>${esc(n)}</em>${M.map(x => `<button type="button" role="option" aria-selected="${x === f}" data-f="${x.n}">${x.n}</button>`).join('')}` : ''; }).join('') || `<p class="empty">${tr('Tidak ada yang cocok.')}</p>`;
      };
      const fields = () => {
        tools.forEach(t => t.close()); tools = [];
        at('.ket').innerHTML = f ? `<b>${f.n}</b> ${esc(f.t)} ${help ? `<button type="button" class="link" data-buka>${tr('Penjelasan dan contoh')}</button>` : ''}` : `<span class="mute">${tr('Pilih fungsi di sebelah kiri, atau tulis rumusnya langsung.')}</span>`;
        if (!f) return at('.isian').innerHTML = '';
        const S_ = slots(), n = f.lagi.length;
        at('.isian').innerHTML = S_.map((x, i) => { const L_ = pick(x, i), nm = `${esc(x.n)}${x.boleh ? ` <small>${tr('(boleh kosong)')}</small>` : ''}`; return `<label><span>${nm}</span>${L_ ? `<select data-i="${i}">${L_.map(o => `<option${(args[i] || '').replace(/^\[|\]$/g, '').toLowerCase() === o.toLowerCase() ? ' selected' : ''}>${esc(o)}</option>`).join('')}</select>` : `<input type="text" data-i="${i}" value="${esc(args[i] || '')}" autocomplete="off" spellcheck="false" placeholder="${isRef(x) ? tr('Ketik nama cabang') : esc(x.x)}">`}</label>`; }).join('')
          + (n ? `<div class="ulang"><button type="button" data-tambah>${n > 1 ? tr('Tambah pasangan') : tr('Tambah isian')}</button><button type="button" data-kurang>${tr('Kurangi')}</button></div>` : '');
        at('.isian').querySelectorAll('input[data-i]').forEach(i => tools.push(suggest(i, {names, only: isRef(S_[+i.dataset.i])})));
      };
      const put = () => { const t = write(); box.setRangeText(t, slot[0], slot[1], 'end'); slot = [slot[0], slot[0] + t.length]; tryNow(); };
      const tryNow = () => { clearTimeout(timer); timer = setTimeout(attempt, 180); };
      async function attempt() {
        const mine = ++ticket, t = box.value.trim(), S_ = f && slot[1] > slot[0] ? slots() : [], miss = S_.findIndex((x, i) => !x.boleh && !(args[i] || '').trim());
        if (!t || miss >= 0) { err.textContent = t ? tr('Isi dulu: {0}.', S_[miss].n) : ''; chart.innerHTML = ''; return; }
        let r; try { r = await api('fx_try', {scenario, id, text: box.value}); } catch (e) { if (mine === ticket) err.textContent = e.message; return; }
        if (mine !== ticket) return;
        const c = r.coba; err.innerHTML = c.error ? mark(box.value, c.at) + esc(c.error) : '';
        if (c.error) { chart.innerHTML = ''; return; }
        const now = r.sekarang?.every(x => x === null) ? null : r.sekarang, same = now && c.values.every((v, i) => Math.abs((v ?? 0) - (now[i] ?? 0)) < 1e-9 * Math.max(1, Math.abs(v ?? 0)));
        plot(chart, {years: c.years, unit: c.unit, title: tr('Pratinjau rumus'), height: 190, series: [{n: tr('Rumus ini'), y: c.values, c: 0}, ...(now && !same ? [{n: tr('Sekarang'), y: now, c: 1}] : [])]});
      }
      at('.daftar').onclick = e => { const b = e.target.closest('[data-f]'); if (!b) return; const next = L.by[b.dataset.f.toLowerCase()];
        if (!f || slot[1] === slot[0]) { const s = box.selectionStart ?? box.value.length; slot = /^[\s\d.,%-]*$/.test(box.value) ? [0, box.value.length] : [s, box.selectionEnd ?? s]; }
        f = next; args = fresh(); show(); fields(); put(); at('.isian input,.isian select')?.focus(); };
      at('.isian').addEventListener('input', e => { const i = e.target.dataset.i; if (i === undefined) return; args[+i] = f.n === 'ScenarioValue' && e.target.tagName === 'SELECT' ? `[${e.target.value}]` : e.target.value; put(); });
      at('.isian').addEventListener('click', e => { const n = f?.lagi.length, must = f?.isi.filter(x => !x.ulang && !x.boleh).length, reps = n && slots().filter(x => x.ulang).length;
        if (e.target.closest('[data-tambah]')) { const ends = must + reps, prev = args.slice(ends - n, ends), before = args[ends - 2 * n], full = n > 1 && year(prev[0]) && +prev[0] >= O.akhir && year(before) && prev[0] - before > 1;
          // Tahun terakhir sudah di ujung proyek: pasangan baru disisipkan di tengahnya
          const y = full ? Math.round((+prev[0] + +before) / 2 / 5) * 5 || 0 : 0, mid = full ? (y > +before && y < +prev[0] ? y : +before + 1) : 0;
          if (full) args.splice(ends - n, 0, String(mid), here(mid) ?? prev[1]); else args.splice(ends, 0, ...(n > 1 && year(prev[0]) ? [String(+prev[0] + 5), prev[1]] : f.lagi.map(x => x.x))); fields(); put(); }
        if (e.target.closest('[data-kurang]') && reps > n) { args.splice(must + reps - n, n); fields(); put(); } });
      at('.ket').addEventListener('click', e => { if (e.target.closest('[data-buka]')) helped(f.n); });
      box.addEventListener('input', () => { const t = f && write(), i = f ? box.value.indexOf(t) : -1; if (i >= 0) slot = [i, i + t.length]; else { const c = call(box.value); if (c) { f = c.f; args = c.args; slot = [0, box.value.length]; } else { f = null; args = []; slot = [0, 0]; } show(); fields(); } tryNow(); });
      q.oninput = show; q.onkeydown = e => { if (e.key === 'Enter') { e.preventDefault(); at('.daftar [data-f]')?.click(); } };
      show(); fields(); if (text) tryNow(); setTimeout(() => (text ? box : q).focus());
    }});
}
// Rumus dengan bagian yang salah diberi garis bawah (T6-4)
export const mark = (text, at) => at && at[1] > at[0] ? `<code class="letak">${esc(text.slice(0, at[0]))}<u>${esc(text.slice(...at))}</u>${esc(text.slice(at[1]))}</code>` : '';

// ---- Contoh di panduan, dengan tombol Coba (T6-8)
export const example = (cell, lines) => {
  const [f, want = ''] = lines, v = want.split('|').map(x => x.split(':').map(y => +y));
  return `<div class="coba" data-sel="${esc(cell || 'latihan')}" data-f="${esc(f)}" data-thn="${v.map(x => x[0]).join(',')}"><pre>${esc(f)}</pre><input type="text" class="tulis" value="${esc(f)}" aria-label="${tr('Rumus')}" autocomplete="off" spellcheck="false" hidden><p class="salah" role="alert"></p>${years(v)}<div class="plot"></div><div class="aksi"><button data-coba>${tr('Coba')}</button><button data-balik hidden>${tr('Kembalikan contoh')}</button></div></div>`;
};
const years = v => `<table class="thn"><tbody><tr>${v.map(x => `<th>${x[0]}</th>`).join('')}</tr><tr>${v.map(x => `<td>${num(x[1])}</td>`).join('')}</tr></tbody></table>`;
export async function drawExample(el, text = el.dataset.f) {
  const mine = el.mine = (el.mine || 0) + 1, {coba: c} = await api('fx_practice', {text, cell: el.dataset.sel}).catch(() => ({coba: null}));
  if (!c || mine !== el.mine || !el.isConnected) return;
  el.querySelector('.salah').innerHTML = c.error ? mark(text, c.at) + esc(c.error) : ''; el.querySelector('.thn').hidden = el.querySelector('.plot').hidden = !!c.error;
  if (c.error) return;
  el.querySelector('.thn').outerHTML = years(el.dataset.thn.split(',').map(y => [y, c.values[c.years.indexOf(+y)]]));
  plot(el.querySelector('.plot'), {years: c.years, unit: c.unit, title: text, height: 130, series: [{n: text, y: c.values, c: 0}]});
}
export function wireExamples(root) {
  let timer;
  root.addEventListener('click', e => {
    const t = e.target.closest('[data-coba],[data-balik]'), el = t?.closest('.coba'); if (!el) return;
    const i = el.querySelector('.tulis'), open = t.hasAttribute('data-coba');
    el.querySelector('pre').hidden = open; i.hidden = !open; el.querySelector('[data-coba]').hidden = open; el.querySelector('[data-balik]').hidden = !open; i.value = el.dataset.f; drawExample(el);
    if (open) { i.focus(); i.setSelectionRange(i.value.length, i.value.length); }
  });
  root.addEventListener('input', e => { if (!e.target.matches('.tulis')) return; clearTimeout(timer); timer = setTimeout(() => drawExample(e.target.closest('.coba'), e.target.value), 200); });
}
