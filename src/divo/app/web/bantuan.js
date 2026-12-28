// Panel Bantuan (F-09): isinya dari panduan.md dan tutorial.md, dibawa bersama aplikasi, dan mengikuti layar yang aktif.
import {tr, bhs} from './bahasa.js';
import {$, esc} from './dasar.js';
import {example, drawExample, wireExamples} from './rumus.js';

const slug = s => s.toLowerCase().replace(/[^\p{L}\p{N}\s-]/gu, '').trim().replace(/\s+/g, '-');
const inline = s => esc(s).replace(/`([^`]+)`/g, '<code>$1</code>').replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>').replace(/\[([^\]]+)\]\((?:panduan(?:-en)?\.md)?#([^)\s]+)\)/g, '<button class="link" data-topik="$2">$1</button>').replace(/\[([^\]]+)\]\(expression(?:-en)?\.md(?:#([^)\s]+))?\)/g, '<button class="link" data-rumus="$2">$1</button>').replace(/\[([^\]]+)\]\(tutorial(?:-en)?\.md\)/g, '<button class="link" data-topik="tutorial">$1</button>');

// Markdown seperlunya: paragraf, daftar, tabel, blok kode, dan judul kecil
export function render(text) {
  const out = [], L = text.split('\n'); let i = 0;
  const item = /^\s*(?:[-*]|\d+\.)\s+/;
  while (i < L.length) {
    const x = L[i];
    if (!x.trim()) { i++; continue; }
    if (x.startsWith('```')) { const b = []; for (i++; i < L.length && !L[i].startsWith('```'); i++) b.push(L[i]); i++; const ex = /^```coba ?(\w*)/.exec(x); out.push(ex ? example(ex[1], b) : `<pre>${esc(b.join('\n'))}</pre>`); continue; }
    if (/^#{3,4} /.test(x)) { out.push(`<h3>${inline(x.replace(/^#+ /, ''))}</h3>`); i++; continue; }
    if (x.startsWith('|')) { const R = []; for (; i < L.length && L[i].startsWith('|'); i++) R.push(L[i].slice(1, -1).split('|').map(c => inline(c.trim()))); out.push(`<table class="list"><thead><tr>${R[0].map(c => `<th>${c}</th>`).join('')}</tr></thead><tbody>${R.slice(2).map(r => `<tr>${r.map(c => `<td>${c}</td>`).join('')}</tr>`).join('')}</tbody></table>`); continue; }
    if (item.test(x)) { const no = /^\s*(\d+)/.exec(x), tag = no ? 'ol' : 'ul', B = []; for (; i < L.length && item.test(L[i]); i++) B.push(inline(L[i].replace(item, ''))); out.push(`<${tag}${no ? ` start="${no[1]}"` : ''}>${B.map(b => `<li>${b}</li>`).join('')}</${tag}>`); continue; }
    if (x.startsWith('> ')) { const B = []; for (; i < L.length && L[i].startsWith('> '); i++) B.push(L[i].slice(2)); out.push(`<p class="cek">${inline(B.join(' '))}</p>`); continue; }
    const B = []; for (; i < L.length && L[i].trim() && !/^(#|\||```|> )/.test(L[i]) && !item.test(L[i]); i++) B.push(L[i]);
    out.push(`<p>${inline(B.join(' '))}</p>`);
  }
  return out.join('');
}
// Berkas dipecah menurut judul "## " dan "### "; topik "### " tahu induknya
export function topics(text) {
  const T = []; let up = null, code = false;
  for (const x of text.split('\n')) {
    if (x.startsWith('```')) code = !code;
    const m = !code && /^(##|###) (.+)/.exec(x);
    if (m) { const t = {name: m[2], id: slug(m[2]), up: m[1] === '###' ? up : null, body: []}; if (!t.up) up = t.id; T.push(t); } else T.at(-1)?.body.push(x);
  }
  return T.map(t => ({...t, body: t.body.join('\n').trim()}));
}

export function setupHelp({panel, screen, open, close, isOpen}) {
  const el = panel.querySelector('.in'); el.classList.add('bantuan'); el.tabIndex = -1;
  let guide = null, steps = null, xpr = null, tab = 'layar', topic = '', q = '', step = 0, shown = '', loading;
  try { step = +(sessionStorage.getItem('divo-langkah') || 0); } catch { /* penyimpanan sesi boleh tidak ada */ }
  const load = () => loading ||= Promise.all((bhs.kode === 'en' ? ['panduan-en.md', 'tutorial-en.md', 'expression-en.md'] : ['panduan.md', 'tutorial.md', 'expression.md']).map(f => fetch(f).then(r => { if (!r.ok) throw new Error(f); return r.text(); }))).then(([a, b, c]) => { guide = topics(a); xpr = topics(c); steps = topics(b).filter(t => !t.up); });
  const find = id => guide.find(t => t.id === id), findX = id => xpr.find(t => t.id === id);
  const page = t => { const inner = guide.filter(x => x.up === t.id); return `<h2>${esc(t.name)}</h2>${render(t.body)}${inner.length ? `<p class="mute">${tr('Bagian ini:')}</p><ul>${inner.map(x => `<li><button class="link" data-topik="${x.id}">${esc(x.name)}</button></li>`).join('')}</ul>` : ''}`; };
  function content() {
    if (tab === 'tutorial') { step = Math.max(0, Math.min(steps.length - 1, step)); const t = steps[step];
      const nav = `<div class="langkah"><button data-ke="${step - 1}"${step ? '' : ' disabled'}>${tr('‹ Sebelumnya')}</button><select id="bt-langkah" aria-label="${tr('Langkah tutorial')}">${steps.map((x, i) => `<option value="${i}"${i === step ? ' selected' : ''}>${tr('{0} dari {1}. {2}', i + 1, steps.length, esc(x.name))}</option>`).join('')}</select><button data-ke="${step + 1}"${step < steps.length - 1 ? '' : ' disabled'}>${tr('Berikutnya ›')}</button></div>`;
      return `${nav}<h2>${esc(t.name)}</h2>${render(t.body)}`; }
    if (tab === 'rumus' && !topic) { const w = q.trim().toLowerCase(), hit = w && xpr.filter(t => (t.name + ' ' + t.body).toLowerCase().includes(w)).sort((a, b) => b.name.toLowerCase().startsWith(w) - a.name.toLowerCase().startsWith(w)), link = t => `<button class="link" data-topik="${t.id}">${esc(t.name)}</button>`;
      return `<input type="search" id="bt-q" placeholder="${tr('Cari fungsi')}" aria-label="${tr('Cari fungsi')}" value="${esc(q)}">${w ? `<ul class="daftar">${hit.map(t => `<li>${link(t)}</li>`).join('') || `<li class="mute">${tr('Tidak ada yang cocok.')}</li>`}</ul>` : `<h2>${esc(xpr[0].name)}</h2>${render(xpr[0].body)}${xpr.filter(t => !t.up).slice(1).map(t => `<h3>${link(t)}</h3><p class="fungsi">${xpr.filter(x => x.up === t.id).map(link).join(' ')}</p>`).join('')}`}`; }
    if (tab === 'rumus') { const t = findX(topic); return `<p><button class="link" data-topik="">${tr('‹ Daftar Expression')}</button></p><h2>${esc(t.name)}</h2>${render(t.body)}`; }
    if (tab === 'semua' && !topic) { const w = q.trim().toLowerCase(), hit = guide.filter(t => !w || (t.name + ' ' + t.body).toLowerCase().includes(w));
      return `<input type="search" id="bt-q" placeholder="${tr('Cari di bantuan')}" aria-label="${tr('Cari di bantuan')}" value="${esc(q)}"><ul class="daftar">${hit.map(t => `<li${t.up && !w ? ' class="anak"' : ''}><button class="link" data-topik="${t.id}">${esc(t.name)}</button></li>`).join('') || `<li class="mute">${tr('Tidak ada yang cocok.')}</li>`}</ul>`; }
    if (tab === 'semua') return `<p><button class="link" data-topik="">${tr('‹ Semua topik')}</button></p>${page(find(topic))}`;
    const [main, sub] = screen().map(slug), a = find(main), b = sub && guide.find(t => t.id === sub && t.up === main);
    return b ? `<h2>${esc(b.name)}</h2>${render(b.body)}<p><button class="link" data-topik="${main}">${tr('Tentang layar {0}', esc(a.name))}</button></p>` : a ? page(a) : page(guide[0]);
  }
  async function draw(top = false) {
    if (!isOpen()) return;
    try { await load(); } catch { loading = null; el.innerHTML = `<p class="empty">${tr('Bantuan tidak bisa dibuka. Tutup dan buka lagi Divo.')}</p>`; return; }
    const html = `<div class="tabs sub" role="tablist">${[['layar', tr('Layar ini')], ['semua', tr('Semua topik')], ['rumus', tr('Expression')], ['tutorial', tr('Tutorial')]].map(([k, n]) => `<button role="tab" data-bt="${k}" aria-selected="${k === tab}">${n}</button>`).join('')}</div><div class="isi">${content()}</div>`;
    if (html === shown && el.childElementCount) return;
    const at = document.activeElement?.id === 'bt-q' ? document.activeElement.selectionStart : null, y = el.querySelector('.isi')?.scrollTop || 0;
    shown = html; el.innerHTML = html; if (!top) el.querySelector('.isi').scrollTop = y;
    el.querySelectorAll('.coba').forEach(x => drawExample(x));
    if (at !== null) { const i = $('#bt-q'); i?.focus(); i?.setSelectionRange(at, at); }
  }
  const go = n => { step = n; try { sessionStorage.setItem('divo-langkah', n); } catch { /* tidak apa-apa */ } draw(true); };
  el.addEventListener('click', e => {
    const b = e.target.closest('[data-bt]'), r = e.target.closest('[data-rumus]'), t = e.target.closest('[data-topik]'), k = e.target.closest('[data-ke]');
    if (b) { tab = b.dataset.bt; topic = q = ''; draw(true); }
    if (r) { tab = 'rumus'; topic = findX(r.dataset.rumus) ? r.dataset.rumus : ''; draw(true); }
    if (t) { if (t.dataset.topik === 'tutorial') tab = 'tutorial'; else if (tab === 'rumus' && (!t.dataset.topik || findX(t.dataset.topik))) topic = t.dataset.topik; else { tab = 'semua'; topic = find(t.dataset.topik) ? t.dataset.topik : ''; } draw(true); }
    if (k) go(+k.dataset.ke);
  });
  wireExamples(el);
  el.addEventListener('input', e => { if (e.target.id === 'bt-q') { q = e.target.value; draw(); } });
  el.addEventListener('change', e => { if (e.target.id === 'bt-langkah') go(+e.target.value); });
  return {
    draw,
    // Bahasa berganti: judulnya lain, tetapi urutan topiknya sama di kedua panduan
    async reload() { const L = () => tab === 'rumus' ? xpr : guide, at = topic && guide ? L().findIndex(t => t.id === topic) : -1; loading = null; shown = ''; try { await load(); topic = L()[at]?.id || ''; } catch { topic = ''; } draw(); },
    async open(where = 'layar') { tab = where === 'tutorial' ? 'tutorial' : where === 'semua' ? 'semua' : 'layar'; topic = ''; await load().catch(() => {}); if (where && !['tutorial', 'semua', 'layar'].includes(where)) { tab = 'semua'; topic = guide && find(where) ? where : ''; } open(); draw(true); },
    // Halaman satu fungsi (T6-9). Ditekan lagi saat halamannya sudah terbuka: panelnya ditutup
    async rumus(name = '') { const id = name.toLowerCase(); if (isOpen() && tab === 'rumus' && topic === id && id) return close(); await load().catch(() => {}); tab = 'rumus'; topic = xpr && findX(id) ? id : ''; q = ''; open(); draw(true); },
    toggle() { if (isOpen() && tab === 'layar') close(); else this.open('layar'); }};
}