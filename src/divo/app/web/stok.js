// Layar Stok (T7-5 sampai T7-7): kapasitas menurut tahun pasang, umurnya, dan cara pergantiannya.
import {tr} from './bahasa.js';
import {$, esc, cap, num, ic} from './dasar.js';
import {plot} from './grafik.js';
import {tableHtml} from './gambar.js';

const WAYS = [['alami', 'Menunggu umurnya habis'], ['dini', 'Boleh dipensiunkan lebih awal'], ['perpanjang', 'Umurnya boleh diperpanjang dengan biaya']];

export function setupStock({S, ui, api, opts, fail, go, run, open}) {
  let D = null, pick = '', year = null, ticket = 0, slow;
  const load = async () => { const t = ++ticket, {stock} = await api('stock', {scenario: ui.sc, pick, year}); if (t !== ticket || ui.view !== 'stok') return null; pick = stock.pick || ''; year = stock.year || null; return stock; };
  async function draw(fetchIt = true) {
    const v = $('#view'); if (fetchIt || !D) { try { const got = await load(); if (!got) return; D = got; } catch (e) { return fail(e); } }
    const y0 = v.querySelector('#stk')?.scrollTop || 0, had = document.activeElement?.id;
    if (!D.options) { v.innerHTML = `<div class="empty">${esc(D.empty)}</div>`; return; }
    const Y = D.years || [];
    v.innerHTML = `${D.usang ? `<div class="note">${tr('Hasil {0} tidak sesuai lagi dengan data terakhir.', esc(ui.sc))}<button data-c="run">${tr('Hitung (F9)')}</button></div>` : ''}<div class="ctl one"><label><span>${tr('Teknologi')}</span><select id="st-p">${opts(D.options, D.pick)}</select></label>${Y.length ? `<label class="yr"><span>${tr('Keadaan tahun')}</span><button class="f" data-sy="-1" aria-label="${tr('Tahun sebelumnya')}">‹</button><input type="range" id="st-y" min="${Y[0]}" max="${Y.at(-1)}" value="${D.year}" aria-label="${tr('Keadaan tahun')}"><button class="f" data-sy="1" aria-label="${tr('Tahun berikutnya')}">›</button><output>${D.year}</output></label>` : ''}</div><div class="scroll pad" id="stk">${D.empty ? `<p class="empty">${esc(D.empty)}</p>` : `<div id="st-b"></div>`}${ways()}${D.empty ? '' : '<div id="st-t"></div>'}</div>`;
    if (!D.empty) { chart(); tables(); } $('#stk').scrollTop = y0; if (had?.startsWith('st-')) document.getElementById(had)?.focus();
  }
  function chart() {
    const el = $('#st-b'); if (!el) return;
    el.innerHTML = `<b>${tr('Kapasitas terpasang menurut tahun pasang')}</b>${D.hasil ? '' : `<p class="mute nt">${tr('Baru aset yang sudah ada yang terlihat. Hitung skenario ini untuk melihat tambahan kapasitas dan kapasitas yang dibutuhkan.')} <button data-c="run">${ic('hitung')}${tr('Hitung')}</button></p>`}<div class="plot"></div>`;
    plot(el.querySelector('.plot'), {years: D.years, unit: D.unit, kind: 'batang', height: 270, series: D.chart.series, title: tr('Kapasitas terpasang menurut tahun pasang'), line: D.chart.need && {n: tr('Kapasitas yang dibutuhkan'), y: D.chart.need}});
  }
  // Isian yang menentukan setiap cara pergantian, dengan tab tempatnya
  const links = c => [...(c.rencana ? [[tr('Isi rencananya'), 'Rencana analis']] : []), ...(c.way === 'dini' ? [[tr('Biaya operasi tetap'), 'Biaya']] : []), [c.way === 'perpanjang' ? tr('Biaya dan lama perpanjangan') : tr('Biaya pembongkaran dan nilai sisa'), 'Pergantian aset']];
  function ways() {
    return `<h3>${tr('Cara pergantian')}</h3><table class="list pas"><thead><tr><th>${tr('Teknologi')}</th><th>${tr('Saat umurnya habis atau sebelum itu')}</th><th></th></tr></thead><tbody>${D.cara.map((c, i) => `<tr><td>${esc(c.tech)}</td><td><select id="st-w${i}" data-way="${i}" aria-label="${tr('Cara pergantian {0}', esc(c.tech))}">${opts(WAYS.map(([k, n]) => [k, tr(n)]), c.way)}</select></td><td>${links(c).map(([n, tab]) => `<button class="link" data-go="${i}" data-tab="${tab}">${n}</button>`).join(' ')}</td></tr>`).join('')}</tbody></table>
    <p class="mute nt">${D.mode === 'optimasi' ? D.horizon === 'seluruh' ? tr('Optimasi seluruh periode. Pensiun dini dinilai dari penghematan di semua tahun yang tersisa dalam masa simulasi.') : tr('Optimasi berjalan tahun demi tahun. Pensiun dini karena itu dinilai dari penghematan tahun itu saja, bukan dari seluruh sisa umur aset. Pilih periode Seluruh periode bila semua tahun ingin ditimbang sekaligus.') : tr('Pangsa teknologi ini Anda tentukan sendiri, jadi kapasitas yang dipensiunkan dini atau diperpanjang juga Anda isi per tahun.')}</p>`;
  }
  function tables() { const el = $('#st-t'); if (!el) return; el.innerHTML = [D.angkatan, D.tahunan].map((t, i) => `<h3>${esc(t.title)}</h3>${i || !t.rows.length ? '' : `<p class="mute nt">${tr('Berdiri {0} {1}, umur rata-rata {2} tahun.', num(D.total), esc(D.unit), D.umur === null ? '–' : num(D.umur, 3))}${D.bertahap ? ' ' + tr('Sebagian pensiun bertahap, jadi sisa umurnya memakai umur acuan.') : ''}</p>`}${t.rows.length ? `<div class="tw">${tableHtml(t)}</div>` : `<p class="mute">${tr('Tidak ada kapasitas yang berdiri di tahun ini.')}</p>`}`).join(''); }
  const slide = y => { year = y; const o = $('#view .yr output'); if (o) o.textContent = y; clearTimeout(slow); slow = setTimeout(async () => { try { const got = await load(); if (got) { D = got; tables(); } } catch (e) { fail(e); } }, 40); };
  const view = $('#view');
  view.addEventListener('input', e => { if (ui.view === 'stok' && e.target.id === 'st-y') slide(+e.target.value); });
  view.addEventListener('change', e => { if (ui.view !== 'stok' || !D) return; const w = e.target.dataset.way; if (e.target.id === 'st-p') { pick = e.target.value; draw(); }
    if (w !== undefined) { const c = D.cara[w]; go('edit', {branch: c.branch, scenario: ui.sc, changes: [{id: c.id, col: 'nilai', v: e.target.value}]}).then(ok => ok || draw()); } });
  // Selagi data Stok dimuat, layar sebelumnya masih tampil: kliknya bukan urusan layar ini
  view.addEventListener('click', e => { if (ui.view !== 'stok' || !D) return; const s = e.target.closest('[data-sy]')?.dataset.sy, g = e.target.closest('#stk [data-go]')?.dataset.go;
    if (s) { const i = $('#st-y'), n = Math.max(+i.min, Math.min(+i.max, +i.value + +s)); i.value = n; slide(n); }
    if (g !== undefined && D.cara[g]) { const tab = e.target.closest('[data-go]').dataset.tab; open(D.cara[g].branch, tab, D.cara[g].isi[tab]); } });
  return {draw, resize: () => { if (ui.view === 'stok' && D && !D.empty) chart(); }, reset: () => { D = null; pick = ''; year = null; }, pick: k => { pick = k; }};
}
