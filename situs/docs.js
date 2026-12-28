const me = document.querySelector('script[data-salin]'), el = id => document.getElementById(id), esc = s => s.replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'})[c]);

// Menu di layar kecil
const menu = el('menu'), open = document.querySelector('.buka-menu');
open.onclick = () => open.setAttribute('aria-expanded', menu.classList.toggle('buka'));
const here = menu.querySelector('[aria-current]');
if (here && here.offsetTop > menu.clientHeight - 80) menu.scrollTop = here.offsetTop - menu.clientHeight / 2;

// Tombol salin
document.querySelectorAll('pre[data-salin]').forEach(p => {
  const box = document.createElement('div'), b = document.createElement('button');
  box.className = 'kotak-kode'; p.replaceWith(box); box.append(p, b);
  b.className = 'salin'; b.textContent = me.dataset.salin;
  b.onclick = async () => { await navigator.clipboard.writeText(p.textContent); b.textContent = me.dataset.tersalin; setTimeout(() => { b.textContent = me.dataset.salin; }, 1500); };
});

// Bagian yang sedang dibaca
const toc = [...document.querySelectorAll('aside a')], heads = toc.map(a => el(decodeURIComponent(a.hash.slice(1))));
const mark = () => { let k = -1; heads.forEach((h, i) => { if (h.getBoundingClientRect().top < 140) k = i; }); toc.forEach((a, i) => a.classList.toggle('kini', i === k)); };
if (toc.length) { addEventListener('scroll', mark, {passive: true}); mark(); }

// Pencarian: indeksnya diambil saat kotak cari pertama kali dipakai
const box = el('cari'), list = el('temuan');
let index = null, on = 0;
const fold = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
box.onfocus = async () => { if (!index) { index = (await (await fetch('cari.json')).json()).map(([p, t, h, a, x]) => ({p, t, h, a, x, fh: fold(h), ft: fold(t), fx: fold(x)})); if (box.value) find(); } };
function find() {
  const words = fold(box.value).split(/\s+/).filter(w => w.length > 1);
  if (!index || !words.length) return close();
  const hits = index.map(s => {
    let score = 0;
    for (const w of words) { const v = (s.fh === w ? 60 : 0) + (s.fh.includes(w) ? 30 : 0) + (s.ft.includes(w) ? 8 : 0) + Math.min(8, s.fx.split(w).length - 1); if (!v) return null; score += v; }
    return {s, score};
  }).filter(Boolean).sort((a, b) => b.score - a.score).slice(0, 12);
  on = 0;
  list.innerHTML = hits.map(({s}, i) => {
    const at = Math.max(0, s.fx.indexOf(words[0])), from = at < 50 ? 0 : s.x.lastIndexOf(' ', at - 35) + 1, cut = esc(s.x.slice(from, from + 130));
    const lit = cut.replace(new RegExp(words.map(w => w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|'), 'gi'), '<mark>$&</mark>');
    return `<a role="option" id="h${i}" href="${s.p}.html${s.a ? '#' + s.a : ''}" aria-selected="${!i}"><b>${esc(s.h)}</b>${s.h === s.t ? '' : `<small>${esc(s.t)}</small>`}<small>${from ? '…' : ''}${lit}…</small></a>`;
  }).join('') || `<p>${box.dataset.kosong}</p>`;
  list.hidden = false; box.setAttribute('aria-expanded', true); aim();
}
const aim = () => { const all = list.querySelectorAll('a'); all.forEach((a, i) => a.setAttribute('aria-selected', i === on)); all[on]?.scrollIntoView({block: 'nearest'}); box.setAttribute('aria-activedescendant', all.length ? `h${on}` : ''); };
const close = () => { list.hidden = true; box.setAttribute('aria-expanded', false); };
box.oninput = find;
box.onkeydown = e => {
  const n = list.querySelectorAll('a').length;
  if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); if (n) { on = (on + (e.key === 'ArrowDown' ? 1 : n - 1)) % n; aim(); } }
  else if (e.key === 'Enter' && !list.hidden) list.querySelectorAll('a')[on]?.click();
  else if (e.key === 'Escape') { close(); box.value = ''; }
};
list.onclick = e => { if (e.target.closest('a')) close(); };
document.addEventListener('pointerdown', e => { if (!e.target.closest('.cari')) close(); });
document.addEventListener('keydown', e => { if (e.key === '/' && !/INPUT|TEXTAREA/.test(document.activeElement.tagName)) { e.preventDefault(); box.focus(); } });
