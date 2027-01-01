// Tabel seperti spreadsheet: pilih, ketik, salin, tempel blok, isi ke kanan dan ke bawah (F-06).
import {tr} from './bahasa.js';
import {esc, num, raw, twist} from './dasar.js';

// v2.0: baris yang isiannya berbeda antarpabrik
const plantMark = r => r.khusus ? `<em class="tanda-pabrik">${tr('khusus')}</em>` : r.beda ? `<em class="tanda-pabrik lain" title="${esc(tr('Berbeda di: {0}', r.beda.join(', ')))}">${tr('beda')}</em>` : '';

const CLASS = {e: 'e', i: 'i', c: 'k', x: 'x', y: 'y', h: 'h'};
let copied = null;                       // salinan terakhir beserta angka penuhnya

export class Grid {
  // hooks: edit(changes, label), select(), menu(event), pick(el, options, current, done), say(text)
  constructor(hooks) { this.h = hooks; this.sel = {r: 0, c: 1, r2: 0, c2: 1}; this.data = null; }

  mount(el, bar) {
    this.el = el; this.bar = bar;
    el.onpointerdown = e => this.down(e);
    el.ondblclick = e => { if (e.target.closest('td.c')) this.edit(); };
    el.oncontextmenu = e => { const t = e.target.closest('td.c,td.n'); if (!t) return; e.preventDefault(); const p = this.at(t); if (!this.inside(p.r, p.c)) this.go(p.r, p.c); this.h.menu(e); };
    el.onkeydown = e => this.key(e);
    el.oncopy = e => this.copy(e);
    el.oncut = e => { this.copy(e); this.clear(); };
    el.onpaste = e => this.paste(e);
  }
  home() { this.close(); this.sel = {r: 0, c: 1, r2: 0, c2: 1}; this.data = null; this.shown = []; const s = this.el?.querySelector('.scroll'); if (s) { s.scrollLeft = 0; s.scrollTop = 0; } }      // cabang lain: mulai dari awal
  get rows() { return this.shown || []; }
  get cols() { return this.data?.cols || []; }
  col(c) { return this.cols[c]; }
  cell(r, c) { return this.rows[r]?.c[this.col(c)?.k] || ['', 'x']; }
  box() { const s = this.sel; return {t: Math.min(s.r, s.r2), b: Math.max(s.r, s.r2), l: Math.min(s.c, s.c2), n: Math.max(s.c, s.c2)}; }
  inside(r, c) { const b = this.box(); return r >= b.t && r <= b.b && c >= b.l && c <= b.n; }
  picked() { const b = this.box(); return this.rows.slice(b.t, b.b + 1); }

  // look: {query, shut}. Kelompok yang ditutup tetap terlihat judul dan jumlah barisnya
  render(data, {query = '', shut = new Set()} = {}) {
    const keep = this.ed && {id: this.rows[this.er]?.id, k: this.col(this.ec)?.k, v: this.ed.value, a: this.ed.selectionStart}, focus = this.el.contains(document.activeElement);
    const old = {id: this.rows[this.sel.r]?.id, k: this.col(this.sel.c)?.k, tall: this.sel.r2 - this.sel.r, wide: this.sel.c2 - this.sel.c};
    const at = this.el.querySelector('.scroll'), sx = at?.scrollLeft || 0, sy = at?.scrollTop || 0;
    this.ed = null; this.data = data; const q = query.trim().toLowerCase(), found = data.rows.filter(r => !r.hid && (!q || data.tab !== '*' || `${r.name} ${r.group} ${r.help}`.toLowerCase().includes(q)));
    this.shown = [];
    let group = '', h = ''; const roles = data.kind === 'data';
    found.forEach(r => {
      if (r.group && r.group !== group) { group = r.group; const closed = shut.has(group) && !q, n = found.filter(x => x.group === group), own = n.filter(x => x.isi).length; h += `<tr class="g"><td><button data-g="${esc(group)}" aria-expanded="${!closed}">${twist}${esc(group)} <small>${own ? tr('{0} dari {1} diisi', own, n.length) : n.length}</small></button></td><td colspan="${data.cols.length + roles}"></td></tr>`; }
      if (r.group && shut.has(r.group) && !q) return;
      const i = this.shown.push(r) - 1;
      h += `<tr><td class="n${r.err ? ' r' : ''}" data-r="${i}" title="${esc(r.err || r.help || r.name)}">${esc(r.name)}${plantMark(r)}</td>${roles ? `<td class="pr ${r.calc ? 'ht' : ['batas', 'periksa'].includes(r.role) ? 'bt' : ''}">${esc(r.peran)}</td>` : ''}` + data.cols.map((c, j) => {
        const [v, f] = r.c[c.k] || ['', 'x'], text = c.type === 'text' || c.type === 'pick' || typeof v === 'string';
        const pick = this.choices(r, c), shown = typeof v === 'number' ? num(v, /[ei]/.test(f) || c.k === 'nilai' ? 10 : 5) : pick || c.k === 'cara' ? tr(v) : v;
        return `<td class="c ${[...f].map(x => CLASS[x]).join(' ')}${text && (c.type !== 'num') ? ' t' : ''}${pick ? ' pk' : ''}" data-r="${i}" data-c="${j}"${c.type === 'text' && v ? ` title="${esc(v)}"` : ''}>${esc(shown)}</td>`;
      }).join('') + '</tr>';
    });
    const table = `<table class="sheet" role="grid"><thead><tr><th>${tr('Nama')}</th>${roles ? `<th class="l" title="${tr('Siapa yang menentukan angkanya di mode skenario ini')}">${tr('Peran')}</th>` : ''}${data.cols.map((c, j) => `<th data-c="${j}"${c.type === 'num' ? '' : ' class="l"'}${c.past ? ` title="${tr('Tahun historis: diisi di Data dasar')}"` : ''}>${esc(c.label)}</th>`).join('')}</tr></thead><tbody>${h}</tbody></table>`;
    this.el.querySelector('.sheetbox').innerHTML = table;
    if (at) { at.scrollLeft = sx; at.scrollTop = sy; }
    const r = Math.max(0, this.rows.findIndex(x => x.id === old.id)), c = this.cols.findIndex(x => x.k === old.k);
    this.sel = {r, c: c < 0 ? Math.min(1, this.cols.length - 1) : c}; this.sel.r2 = Math.min(this.rows.length - 1, Math.max(0, r + old.tall)); this.sel.c2 = Math.min(this.cols.length - 1, Math.max(0, this.sel.c + old.wide));
    this.paint();
    if (keep?.id) {                      // pengguna sudah mengetik di sel berikutnya saat data disegarkan
      const er = this.rows.findIndex(x => x.id === keep.id), ec = this.cols.findIndex(x => x.k === keep.k);
      if (er >= 0 && ec >= 0) { this.sel = {r: er, c: ec, r2: er, c2: ec}; this.paint(); this.edit(keep.v); this.ed.setSelectionRange(keep.a, keep.a); return; }
    }
    if (focus) this.el.focus({preventScroll: true});
  }
  choices(r, c) {
    if (c.k === 'cara') return r.ways?.length > 1 ? r.ways : null;
    if (c.k === 'nilai' && r.form === 'pilihan') return r.choices;
    return null;
  }
  td(r, c) { return this.el.querySelector(`td.c[data-r="${r}"][data-c="${c}"]`); }
  at(td) { return {r: +td.dataset.r, c: td.dataset.c === undefined ? 0 : +td.dataset.c}; }

  paint(follow) {
    const s = this.sel, b = this.box();
    this.el.querySelectorAll('.inr,.cur,.on').forEach(x => x.classList.remove('inr', 'cur', 'on'));
    this.el.querySelector('#fill')?.remove();
    if (!this.rows.length) return this.h.select();
    for (let r = b.t; r <= b.b; r++) { this.el.querySelector(`td.n[data-r="${r}"]`)?.classList.add('on'); for (let c = b.l; c <= b.n; c++) this.td(r, c)?.classList.add('inr'); }
    for (let c = b.l; c <= b.n; c++) this.el.querySelector(`th[data-c="${c}"]`)?.classList.add('on');
    const cur = this.td(s.r, s.c), end = this.td(b.b, b.n);
    cur?.classList.add('cur');
    if (end) {
      const box = this.el.querySelector('.sheetbox'), o = box.getBoundingClientRect(), p = end.getBoundingClientRect(), f = document.createElement('div');
      f.id = 'fill'; f.title = tr('Seret untuk mengisi ke kanan atau ke bawah'); f.style.left = p.right - o.left - 5 + 'px'; f.style.top = p.bottom - o.top - 5 + 'px';
      box.append(f);
    }
    if (follow && cur) {
      const w = this.el.querySelector('.scroll'), v = this.td(s.r2, s.c2) || cur, q = v.getBoundingClientRect(), o = w.getBoundingClientRect(), name = this.el.querySelector('td.n').offsetWidth, head = this.el.querySelector('thead').offsetHeight;
      if (q.left < o.left + name) w.scrollLeft -= o.left + name - q.left; else if (q.right > o.left + w.clientWidth) w.scrollLeft += q.right - o.left - w.clientWidth;
      if (q.top < o.top + head) w.scrollTop -= o.top + head - q.top; else if (q.bottom > o.top + w.clientHeight) w.scrollTop += q.bottom - o.top - w.clientHeight;
    }
    this.h.select();
  }
  go(r, c, extend) {
    const R = Math.max(0, Math.min(this.rows.length - 1, r)), C = Math.max(0, Math.min(this.cols.length - 1, c));
    if (extend) { this.sel.r2 = R; this.sel.c2 = C; } else this.sel = {r: R, c: C, r2: R, c2: C};
    this.paint(true);
  }

  down(e) {
    if (e.button > 1) return;
    if (e.target.id === 'fill') return this.fillDrag(e);
    if (this.ed?.contains(e.target)) return;
    const head = e.target.closest('th[data-c]'), name = e.target.closest('td.n'), td = e.target.closest('td.c');
    if (!head && !name && !td) return;
    if (this.ed) this.commit();
    e.preventDefault(); this.el.focus({preventScroll: true});
    const last = this.rows.length - 1;
    if (head) { const c = +head.dataset.c; if (e.shiftKey) { this.sel.c2 = c; this.sel.r = 0; this.sel.r2 = last; } else this.sel = {r: 0, r2: last, c, c2: c}; return this.paint(); }
    if (name) { const r = +name.dataset.r; if (e.shiftKey) this.sel = {...this.sel, r2: r, c2: this.cols.length - 1}; else this.sel = {r, r2: r, c: 0, c2: this.cols.length - 1}; return this.paint(); }
    const p = this.at(td), again = p.r === this.sel.r && p.c === this.sel.c;
    this.go(p.r, p.c, e.shiftKey);
    const box = td.getBoundingClientRect();
    if (td.classList.contains('pk') && (again || e.clientX > box.right - 18)) return this.edit();
    const move = m => { const t = document.elementFromPoint(m.clientX, m.clientY)?.closest?.('td.c'); if (t && this.el.contains(t)) { const q = this.at(t); if (q.r !== this.sel.r2 || q.c !== this.sel.c2) { this.sel.r2 = q.r; this.sel.c2 = q.c; this.paint(); } } };
    const up = () => { removeEventListener('pointermove', move); removeEventListener('pointerup', up); };
    addEventListener('pointermove', move); addEventListener('pointerup', up);
  }
  fillDrag(e) {
    e.preventDefault();
    const b = this.box(), start = {...this.sel};
    const move = m => {
      const t = document.elementFromPoint(m.clientX, m.clientY)?.closest?.('td.c');
      if (!t || !this.el.contains(t)) return;
      const q = this.at(t), dx = q.c - b.n, dy = q.r - b.b;
      this.sel = {r: b.t, c: b.l, r2: dy > 0 && dy >= dx ? q.r : b.b, c2: dx > 0 && dx > dy ? q.c : b.n};
      this.paint();
    };
    const up = () => {
      removeEventListener('pointermove', move); removeEventListener('pointerup', up);
      const now = this.box();
      if (now.n > b.n) this.fill('kanan', b); else if (now.b > b.b) this.fill('bawah', b); else { this.sel = start; this.paint(); }
    };
    addEventListener('pointermove', move); addEventListener('pointerup', up);
  }

  key(e) {
    if (this.ed || !this.rows.length) return;
    const s = this.sel, x = e.ctrlKey || e.metaKey, page = 12;
    const step = {ArrowLeft: [0, -1], ArrowRight: [0, 1], ArrowUp: [-1, 0], ArrowDown: [1, 0], PageUp: [-page, 0], PageDown: [page, 0]}[e.key];
    if (step) { e.preventDefault(); const far = x ? 9999 : 1; return this.go((e.shiftKey ? s.r2 : s.r) + step[0] * far, (e.shiftKey ? s.c2 : s.c) + step[1] * far, e.shiftKey); }
    if (e.key === 'Home' || e.key === 'End') { e.preventDefault(); return this.go(x ? (e.key === 'Home' ? 0 : 9999) : (e.shiftKey ? s.r2 : s.r), e.key === 'Home' ? 0 : 9999, e.shiftKey); }
    if (e.key === 'Tab') { const c = s.c + (e.shiftKey ? -1 : 1); if (c < 0 || c >= this.cols.length) return; e.preventDefault(); return this.go(s.r, c); }
    if (x && e.key.toLowerCase() === 'r') { e.preventDefault(); return this.fill('kanan'); }
    if (x && e.key.toLowerCase() === 'd') { e.preventDefault(); return this.fill('bawah'); }
    if (x && e.key.toLowerCase() === 'a') { e.preventDefault(); this.sel = {r: 0, c: 0, r2: this.rows.length - 1, c2: this.cols.length - 1}; return this.paint(); }
    if (e.key === 'Enter' || e.key === 'F2') { e.preventDefault(); return this.edit(); }
    if (e.key === 'Delete' || e.key === 'Backspace') { e.preventDefault(); return this.clear(); }
    if (e.key.length === 1 && !x && !e.altKey) { e.preventDefault(); this.edit(e.key); }
  }

  // ---- Mengetik
  locked(r, c) { return this.cell(r, c)[1].includes('x'); }
  why(r, c) {
    const row = this.rows[r], col = this.col(c);
    return row.calc ? tr('Baris ini hasil perhitungan, jadi tidak diisi. Untuk membatasinya, tambahkan Batas.') : row.base ? tr('Data ini berlaku untuk semua skenario, jadi diisi di Data dasar.') : col.past ? tr('Tahun {0} adalah data historis, jadi diisi di Data dasar.', col.k) : tr('Sel ini tidak dipakai. Data ini hanya punya satu angka di kolom Nilai.');
  }
  edit(text) {
    const {r, c} = this.sel, td = this.td(r, c);
    if (!td) return;
    if (this.locked(r, c)) return this.h.say(this.why(r, c), this.rows[r].base || this.col(c).past);
    const pick = this.choices(this.rows[r], this.col(c));
    if (pick && (text === undefined || this.col(c).k !== 'nilai')) {
      const {id} = this.rows[r], {k} = this.col(c), same = () => this.rows[r]?.id === id && this.col(c)?.k === k;      // daftarnya bisa masih terbuka sesudah layar berganti
      return this.h.pick(td, pick, this.cell(r, c)[0], v => { if (!same()) return; this.el.focus({preventScroll: true}); this.send([[r, c, v]]); });
    }
    const i = document.createElement('input');
    i.id = 'ed'; i.type = 'text'; i.autocomplete = 'off'; i.spellcheck = false; i.setAttribute('aria-label', `${this.rows[r].name}, ${this.col(c).label}`);
    i.value = text ?? raw(this.cell(r, c)[0]);
    td.style.overflow = 'visible'; td.append(i); this.ed = i; this.er = r; this.ec = c;
    i.focus(); if (text === undefined) i.select(); this.h.typing?.(i, this.rows[r], this.col(c));
    i.oninput = () => { if (this.bar) this.bar.value = i.value; };
    i.onkeydown = e => {
      e.stopPropagation();
      if (e.key === 'Escape') { e.preventDefault(); this.close(); this.el.focus({preventScroll: true}); this.h.select(); }
      if (e.key === 'Enter' || e.key === 'Tab') { e.preventDefault(); this.commit(); this.el.focus({preventScroll: true}); e.key === 'Enter' ? this.go(r + (e.shiftKey ? -1 : 1), c) : this.go(r, c + (e.shiftKey ? -1 : 1)); }
    };
    i.onblur = () => setTimeout(() => { if (this.ed === i && document.activeElement !== i && document.activeElement !== this.bar) this.commit(); });
    for (const k of ['oncopy', 'oncut', 'onpaste', 'onpointerdown', 'ondblclick']) i[k] = e => e.stopPropagation();
  }
  // Isian ditolak server: selnya dibuka lagi dengan tulisan yang sama, dan bagian yang salah terpilih (T6-4)
  back({id, col, v}, at) { const r = this.rows.findIndex(x => x.id === id), c = this.cols.findIndex(x => x.k === col); if (r < 0 || c < 0 || this.ed) return; this.go(r, c); this.edit(String(v)); this.ed.setSelectionRange(...at); if (this.bar) this.bar.value = v; }
  close() { const i = this.ed; this.ed = null; this.h.typing?.(null); if (i) { i.parentElement && (i.parentElement.style.overflow = ''); i.remove(); } }
  commit() {
    const i = this.ed; if (!i) return;
    const v = i.value, r = this.er, c = this.ec, before = raw(this.cell(r, c)[0]);
    this.close();
    if (v !== before) this.send([[r, c, v]]);
  }
  type(v) { const {r, c} = this.sel; if (this.locked(r, c)) return this.h.say(this.why(r, c), true); this.send([[r, c, v]]); }

  send(list, label) {
    const changes = list.map(([r, c, v]) => ({id: this.rows[r].id, col: this.col(c).k, v: v === '' ? null : v}));
    if (changes.length) this.h.edit(changes, label);
  }
  clear() {
    const b = this.box(), out = [];
    for (let r = b.t; r <= b.b; r++) for (let c = b.l; c <= b.n; c++) { const [v, f] = this.cell(r, c); if (v !== '' && f.includes('e') && (this.col(c).k !== 'cara' || b.l === b.n) && this.col(c).k !== 'satuan') out.push([r, c, '']); }
    // Mengosongkan Nilai sudah melepas seluruh baris, jadi kolom lain di baris itu tidak perlu dikirim
    const whole = new Set(out.filter(x => ['nilai', 'cara'].includes(this.col(x[1]).k)).map(x => x[0]));
    const send = out.filter(x => !whole.has(x[0]) || ['nilai', 'cara'].includes(this.col(x[1]).k));
    if (send.length) this.send(send, tr('Kosongkan sel')); else this.h.say(tr('Tidak ada isian di sini yang bisa dikosongkan. Hanya angka biru yang diisi di skenario ini.'));
  }
  reset() { const rows = this.picked().filter(r => r.own); rows.length ? this.h.edit(rows.map(r => ({id: r.id, col: 'cara', v: null})), tr('Kembalikan ke induk')) : this.h.say(tr('Baris ini sudah mengikuti induknya.')); }

  // ---- Salin, tempel, isi
  copy(e) {
    if (this.ed || !this.rows.length) return;
    e.preventDefault();
    const b = this.box(), rows = [];
    for (let r = b.t; r <= b.b; r++) rows.push(Array.from({length: b.n - b.l + 1}, (_, i) => this.cell(r, b.l + i)[0]));
    const text = rows.map(r => r.map(raw).join('\t')).join('\r\n');
    // Baris utuh membawa cara mengisinya, jadi tahun yang dihitung tidak ikut ditempel sebagai angka
    const whole = b.l === 0 && this.data.kind === 'data' && b.n > 1;
    copied = {text, rows: whole ? rows.map((x, i) => x.map((v, j) => this.col(j).type === 'num' && !/[ei]/.test(this.cell(b.t + i, j)[1]) ? undefined : v)) : rows};
    e.clipboardData.setData('text/plain', text);
  }
  paste(e) {
    if (this.ed || !this.rows.length) return;
    e.preventDefault();
    const text = e.clipboardData.getData('text/plain'), norm = t => t.replace(/\r\n?/g, '\n').replace(/\n$/, '');
    const src = copied && norm(copied.text) === norm(text) ? copied.rows : norm(text).split('\n').map(l => l.split('\t').map(x => x.trim()));
    const b = this.box(), h = src.length, w = Math.max(...src.map(r => r.length)), tall = b.b - b.t + 1, wide = b.n - b.l + 1;
    const H = tall % h === 0 ? tall : h, W = wide % w === 0 ? wide : w, out = [];
    let cut = 0;
    for (let i = 0; i < H; i++) for (let j = 0; j < W; j++) {
      const r = b.t + i, c = b.l + j, v = src[i % h][j % w];
      if (v === undefined) continue;
      if (r >= this.rows.length || c >= this.cols.length) { cut++; continue; }
      if (v !== '' || this.cell(r, c)[0] !== '') out.push([r, c, v]);
    }
    if (cut) return this.h.say(tr('Blok yang ditempel {0} baris × {1} kolom, lebih besar daripada tabel mulai sel ini. Tidak ada yang diubah.', h, w));
    this.sel = {r: b.t, c: b.l, r2: b.t + H - 1, c2: b.l + W - 1};
    this.send(out, tr('Tempel {0} sel', out.length));
  }
  fill(way, from) {
    const b = from || this.box(), now = this.box(), out = [], right = way === 'kanan';
    const w = from ? b.n - b.l + 1 : 1, h = from ? b.b - b.t + 1 : 1;
    if (right ? now.n < b.l + w : now.b < b.t + h) return this.h.say(right ? tr('Pilih dulu selnya sampai ke kolom terakhir yang ingin diisi, lalu tekan Ctrl+R.') : tr('Pilih dulu selnya sampai ke baris terakhir yang ingin diisi, lalu tekan Ctrl+D.'));
    for (let r = now.t; r <= now.b; r++) for (let c = now.l; c <= now.n; c++) {
      const sr = right ? r : now.t + (r - now.t) % h, sc = right ? now.l + (c - now.l) % w : c;
      if (sr === r && sc === c) continue;
      if (right && this.col(sc).type !== this.col(c).type && !(this.col(sc).k === 'nilai' && this.col(c).type === 'num')) return this.h.say(tr('Isi ke kanan hanya untuk kolom angka.'));
      const v = this.cell(sr, sc)[0];
      if (v !== '' && !(!right && this.col(c).type === 'num' && !/[ei]/.test(this.cell(sr, sc)[1]) && this.data.kind === 'data')) out.push([r, c, v]);
    }
    this.send(out, right ? tr('Isi ke kanan') : tr('Isi ke bawah'));
  }
}
