// Layar Hasil, Dasbor, dan dialog yang memakai hasil: variabel sendiri, ekstrak data, dan laporan.
import {tr} from './bahasa.js';
import {$, esc, cap, num, raw, locale, ic} from './dasar.js';
import {draw, drawn, kindsOf, kindOf, tableHtml, picture, png} from './gambar.js';
import {setupSens} from './sensitivitas.js';

const WHAT = {grafik: 'Grafik', neraca: 'Neraca', sankey: 'Sankey', manfaat: 'Biaya-manfaat', abatement: 'Kurva abatement', teknologi: 'Pilihan teknologi', penyebab: 'Penyebab', kalibrasi: 'Kalibrasi', sensitivitas: 'Sensitivitas'};
const BASE = 'Data dasar', own = n => n === BASE ? tr(BASE) : n, clean = s => String(s).replace(/[\\/:*?"<>|\n]/g, '-').replace(/\s+/g, ' ').trim().slice(0, 110);

const needsPlant = () => `<p class="empty">${tr('Tampilan ini butuh data satu pabrik. Pilih pabriknya di bilah atas.')}</p>`;

export function setup(app) {
  const {api, ui, dlg, menu, say, fail, go, ask, opts, field, choose, many} = app, S = () => app.S();
  let what = 'grafik', pick = {}, R = null, more = false, ticket = 0;
  const C = () => pick[what] ||= {}, reset = () => { what = 'grafik'; pick = {}; R = null; more = false; sens.reset(); };
  const tabs = () => `<div class="tabs sub" role="tablist">${Object.entries(WHAT).map(([k, t]) => `<button role="tab" data-w="${k}" aria-selected="${k === what}">${tr(t)}</button>`).join('')}</div>`;
  const sens = setupSens(app, {tabs, here: () => ui.view === 'hasil' && what === 'sensitivitas'});

  // ---- Kendali di atas gambar
  const sel = (label, key, list, val) => `<label title="${esc(label)}"><span>${esc(label)}</span><select data-r="${esc(key)}" id="r-${esc(key)}" aria-label="${esc(label)}">${opts(list, val)}</select></label>`;
  const years = () => { const Y = R.options.years, y = R.choice.year; return `<label class="yr"><span>${tr('Tahun')}</span><button class="f" data-y="-1" aria-label="${tr('Tahun sebelumnya')}">‹</button><input type="range" id="r-year" data-r="year" min="${Y[0]}" max="${Y.at(-1)}" value="${y}" aria-label="${tr('Tahun')}"><button class="f" data-y="1" aria-label="${tr('Tahun berikutnya')}">›</button><output>${y}</output></label>`; };
  const rate = () => `<label title="${tr('Tingkat diskonto')}"><span>${tr('Diskonto (%)')}</span><input type="text" id="r-rate" data-r="rate" value="${esc(raw(+(100 * R.choice.rate).toPrecision(8)))}" style="width:58px" aria-label="${tr('Tingkat diskonto, persen')}"></label>`;
  const scen = () => sel(tr('Skenario'), 'scenario', R.options.scenario, R.choice.scenario);
  const group = () => sel(tr('Aliran'), 'group', R.options.group, R.choice.group) + sel(tr('Rincian'), 'detail', R.options.detail, R.choice.detail);
  function controls() {
    const o = R.options, c = R.choice, d = R.data;
    if (what === 'grafik') { const U = o.unit.length > 1 ? sel(tr('Satuan'), 'unit', o.unit, d.unit) : '';
      return sel(tr('Tampilkan'), 'measure', [...o.measure, ['+', tr('Variabel sendiri…')]], c.measure) + sel(tr('Pecah menurut'), 'by', o.by, c.by) + (c.by === 'skenario' ? '' : scen()) + U + sel(tr('Grafik'), 'kind', kindsOf(d), kindOf(d, C().kind)); }
    if (what === 'neraca' || what === 'sankey') return group() + scen() + years();
    if (what === 'manfaat') return sel(tr('Skenario acuan'), 'reference', o.scenario, c.reference) + rate();
    if (what === 'abatement') return scen() + years() + rate() + sel(tr('Cara'), 'cara', [['urut', tr('Berurutan')], ['sendiri', tr('Satu per satu')]], c.cara);
    if (what === 'penyebab') return scen() + sel(tr('Bandingkan dengan'), 'vs', [...o.scenario.filter(s => s !== c.scenario || s === c.reference && c.mode === 'acuan'), ['', tr('Antar tahun')]], c.mode === 'tahun' ? '' : c.reference) + (c.mode === 'tahun' ? sel(tr('Dari tahun'), 'first', o.years, c.first) + sel(tr('Sampai'), 'last', o.years, c.last) : sel(tr('Grafik'), 'chart', [['wedge', tr('Wedge')], ['sebab', tr('Per penyebab')]], c.chart) + years());
    if (what === 'teknologi') return (o.product ? sel(tr('Produk'), 'product', o.product, c.product) : '') + scen() + years();
    return scen();
  }
  // Pilihan yang jarang diganti, supaya baris utama tetap satu baris (U-05)
  function extra() {
    const o = R.options, c = R.choice, L = [];
    if (what === 'grafik') { const cmp = c.by === 'skenario';
      L.push(sel(tr('Nilai'), 'value', cmp ? [['mutlak', tr('Nilai asli')], ['selisih', tr('Selisih dari acuan')], ['selisih%', tr('Selisih dari acuan (%)')]] : [['mutlak', tr('Nilai asli')], ...(R.data.total ? [['persen', tr('Persen dari jumlah')]] : [])], c.value));
      if (cmp && c.value !== 'mutlak') L.push(sel(tr('Acuan'), 'reference', o.scenario, c.reference));
      for (const k of ['komponen', 'aliran', 'proses', 'teknologi', 'pemasok']) if (k !== c.by && o[k]?.length > 1 || c.filters[k]) L.push(sel(cap(tr(k)), 'f:' + k, ['emisi_rinci', 'scope2'].includes(c.measure) && k === 'komponen' ? o[k] : [['', tr('Semua')], ...o[k]], c.filters[k] || ''));
      L.push(sel(tr('Dari tahun'), 'first', o.years, c.first), sel(tr('Sampai'), 'last', o.years, c.last), sel(tr('Tiap'), 'step', [1, 5, 10].map(n => [n, n > 1 ? tr('{0} tahun', n) : tr('1 tahun')]), c.step));
      if (cmp) L.push(checks(tr('Skenario'), 'scenarios', o.scenario, c.scenarios)); }
    if (what === 'manfaat') L.push(checks(tr('Skenario'), 'scenarios', o.scenario.filter(s => s !== c.reference), R.data.baris.map(r => r.skenario)));
    if (what === 'abatement') for (const [k, list] of Object.entries(R.data.pilihan)) L.push(sel(tr('Acuan {0}', k), 'ref:' + k, list.map(t => [t, t === '(beli)' ? tr('Beli dari luar') : t]), R.data.acuan[k]));
    if (['grafik', 'sankey', 'manfaat', 'abatement', 'teknologi', 'penyebab'].includes(what)) L.push(sel(tr('Bentuk'), 'show', [['keduanya', tr('Grafik dan tabel')], ['grafik', tr('Grafik')], ['tabel', tr('Tabel')]], C().show || 'keduanya'));
    return L;
  }
  const checks = (label, key, list, on) => `<fieldset data-rm="${key}"><legend>${label}</legend>${list.map(x => `<label><input type="checkbox" value="${esc(x)}"${on.includes(x) ? ' checked' : ''}>${esc(own(x))}</label>`).join('')}</fieldset>`;
  const active = () => { const c = R.choice, Y = R.options.years || []; if (what === 'grafik') return Object.keys(c.filters).length + (c.value !== 'mutlak') + (c.first !== Y[0] || c.last !== Y.at(-1)) + (c.step > 1) + (c.by === 'skenario' && c.scenarios.length < R.options.scenario.length); return what === 'abatement' ? Object.keys(c.refs).length : 0; };

  async function load() { const t = ++ticket, c = {...C()}; if (!['manfaat'].includes(what)) c.scenario = ui.sc; if (what === 'abatement') c.cara ||= 'urut'; const {result} = await api('view', {what, choice: c}); return t === ticket && ui.view === 'hasil' ? result : null; }
  async function drawResult(fetchIt = true) {
    if (what === 'sensitivitas') { ticket++; return sens.draw(); }        // diuji di tempat, tidak butuh hasil hitung yang tersimpan
    const v = $('#view'); if (fetchIt || !R) { try { const got = await load(); if (!got) return; R = got; } catch (e) { return fail(e); } }
    if (R.empty) { v.innerHTML = tabs() + (R.pilih ? needsPlant() : app.nothing()); return; }
    const old = v.querySelector('#rb')?.scrollTop || 0, had = document.activeElement?.id, n = active(), stale = what === 'manfaat' || R.choice.by === 'skenario' ? R.stale : R.stale.filter(s => s === R.choice.scenario || R.choice.mode === 'acuan' && s === R.choice.reference), X = extra();
    v.innerHTML = `${tabs()}${stale.length || R.missing.length ? `<div class="note">${stale.length ? tr('Hasil {0} tidak sesuai lagi dengan data terakhir.', esc(stale.join(', '))) : ''} ${R.missing.length ? tr('Belum ada hasil untuk {0}.', esc(R.missing.join(', '))) : ''}<button data-c="run">${tr('Hitung (F9)')}</button></div>` : ''}
    <div class="ctl one" id="rc">${controls()}<span class="r">${X.length ? `<button data-more aria-expanded="${more}">${tr('Pilihan lain{0}', n ? ` (${n})` : '')}</button>` : ''}${what === 'kalibrasi' ? '' : `${what === 'sankey' && R.data.letak ? `<button data-rapi title="${tr('Kembalikan susunan bawaan')}">${ic('rapi')}${tr('Rapikan otomatis')}</button>` : ''}<button data-pin title="${tr('Simpan tampilan ini ke dasbor')}">${tr('Ke dasbor')}</button>`}${what === 'grafik' || what === 'penyebab' && R.data.chart === 'wedge' ? `<button data-notes title="${tr('Tandai tahun penting pada grafik')}">${tr('Catatan tahun…')}</button>` : ''}<button data-out>${tr('Ekspor…')}</button></span></div>${more && X.length ? `<div class="ctl more">${X.join('')}</div>` : ''}<div class="scroll pad" id="rb"></div>`;
    body(); $('#rb').scrollTop = old; if (had?.startsWith('r-')) document.getElementById(had)?.focus();
  }
  const heading = v => `<b>${esc(v.title)}${v.sub && v.what !== 'manfaat' ? `, ${esc(v.sub)}` : ''}</b>${v.notes.map(n => `<p class="mute nt">${esc(n)}</p>`).join('')}`;
  function body() {
    const el = $('#rb'), show = C().show || 'keduanya', pic = drawn(R) && show !== 'tabel', tab = !drawn(R) || show !== 'grafik', T = R.tables;
    let cell = null;
    if (what === 'abatement') { const L = R.data.langkah; cell = (j, i, x) => i !== 1 ? null : `<td class="l"><label class="ck"><input type="checkbox" data-off="${esc(L[j].langkah)}"${R.choice.off.includes(L[j].langkah) ? '' : ' checked'}${L[j].alasan && !R.choice.off.includes(L[j].langkah) ? ' disabled' : ''}>${esc(x)}</label></td>`; }
    if (what === 'kalibrasi') { const L = R.data.baris; cell = (j, i, x) => i === 2 ? `<td><input type="text" class="stat" data-st="${esc(L[j].nama)}" id="r-st${j}" value="${x === null ? '' : esc(raw(x))}" placeholder="${tr('isi statistik')}" aria-label="${tr('Statistik {0}', esc(L[j].nama))}"></td>` : i === 7 && x !== null ? `<td>${num(x)} <button data-cal="${esc(L[j].nama)}"${Math.abs(L[j].usulan - L[j].faktor) < 1e-9 ? ' disabled' : ''}>${tr('Terapkan')}</button></td>` : i === 5 && x !== null ? `<td class="${Math.abs(x) > 5 ? 'salah' : 'ok'}">${num(x, 3)}</td>` : null; }
    el.innerHTML = heading(R) + (what === 'kalibrasi' ? `<div class="acts"><button data-cal="">${tr('Terapkan semua faktor')}</button><button data-uncal>${tr('Lepas semua faktor')}</button></div>` : '') + (pic ? '<div class="plot" id="rp"></div>' : '') + (tab ? T.filter(t => t.rows.length).map(t => `${T.length > 1 ? `<h3>${esc(t.title)}</h3>` : ''}<div class="tw">${tableHtml(t, {split: what === 'neraca' ? R.data.split : -1, cell: t === T[0] ? cell : null})}</div>`).join('') : '');
    if (pic) draw($('#rp'), R, {kind: C().kind, height: show === 'grafik' ? Math.max(280, el.clientHeight - 100) : what === 'sankey' ? Math.max(300, Math.min(460, el.clientHeight * .62)) : 300, ...(what === 'sankey' ? {move: (id, at) => go('letak', {tampilan: R.data.tampilan, isi: {...R.data.letak, [id]: at}}), open: detail} : {})});
  }
  // Rincian kotak atau pita Sankey yang diklik
  function detail({node, link, links, N}) {
    const u = R.data.unit, name = i => N.get(i).name, share = (v, all) => all ? `${num(100 * v / all, 3)}%` : '–', row = (a, f, v, all) => `<tr><td class="l">${esc(a)}</td><td class="l">${esc(f || tr('Hilang atau terpakai'))}</td><td>${num(v)}</td><td>${share(v, all)}</td></tr>`;
    const part = (t, who, L, s) => { const all = L.reduce((a, l) => a + l.v, 0); return L.length ? `<h3>${t}</h3><table class="tb"><thead><tr><th class="l">${who}</th><th class="l">${tr('Aliran')}</th><th>${tr('Jumlah ({0})', esc(u))}</th><th>${tr('Bagian')}</th></tr></thead><tbody>${[...L].sort((a, b) => b.v - a.v).map(l => row(name(l[s]), l.flow, l.v, all)).join('')}${L.length > 1 ? `<tr class="sum"><td class="l">${tr('Jumlah')}</td><td></td><td>${num(all)}</td><td></td></tr>` : ''}</tbody></table>` : ''; };
    const key = i => { const [k, ...r] = i.split(':'), n = r.join(':'); return k === 'proses' ? (R.choice.detail === 'teknologi' ? 'objek:Teknologi/' : 'proses:') + n : ['aliran', 'beli', 'minta'].includes(k) ? 'objek:Aliran/' + n : k === 'pemasok' ? 'objek:Pemasok/' + n : ''; };
    const see = (i, t) => key(i) && app.known(key(i)) ? [[t, () => app.pick(key(i))]] : [];
    if (link) { const from = R.data.links.filter(l => l.a === link.a).reduce((a, l) => a + l.v, 0), to = R.data.links.filter(l => l.b === link.b).reduce((a, l) => a + l.v, 0);
      return dlg({title: tr('{0} ke {1}', name(link.a), name(link.b)), body: `<p class="mute">${esc(R.sub)}, ${R.choice.year}</p><table class="tb"><tbody><tr><td class="l">${tr('Aliran')}</td><td>${esc(link.flow || tr('Hilang atau terpakai'))}</td></tr><tr><td class="l">${tr('Jumlah')}</td><td>${num(link.v)} ${esc(u)}</td></tr><tr><td class="l">${tr('Bagian dari yang keluar dari {0}', esc(name(link.a)))}</td><td>${share(link.v, from)}</td></tr><tr><td class="l">${tr('Bagian dari yang masuk ke {0}', esc(name(link.b)))}</td><td>${share(link.v, to)}</td></tr></tbody></table>`, buttons: [...see(link.a, tr('Buka {0}', name(link.a))), ...see(link.b, tr('Buka {0}', name(link.b)))]}); }
    dlg({title: node.name, wide: true, body: `<p class="mute">${esc(R.sub)}, ${R.choice.year}. ${num(node.v)} ${esc(u)}</p>${part(tr('Masuk'), tr('Dari'), links.filter(l => l.b === node.id), 'a')}${part(tr('Keluar'), tr('Ke'), links.filter(l => l.a === node.id), 'b')}`, buttons: see(node.id, tr('Buka datanya'))});
  }
  let slow; const slide = y => { C().year = y; const o = $('#rc output'); if (o) o.textContent = y; clearTimeout(slow); slow = setTimeout(async () => { try { const got = await load(); if (got) { R = got; body(); } } catch (e) { fail(e); } }, 40); };

  function change(key, v) {
    const c = C();
    if (key === 'measure' && v === '+') { drawResult(false); return variables(); }
    if (key === 'scenario') { ui.sc = v; return app.refresh(); }
    if (key === 'vs') { Object.assign(c, v ? {mode: 'acuan', reference: v} : {mode: 'tahun'}); return drawResult(); }
    if (key === 'kind' || key === 'show') { c[key] = v; return drawResult(false); }
    if (key === 'rate') { const x = +String(v).replace(locale.desimal === ',' ? ',' : /,/g, locale.desimal === ',' ? '.' : ''); if (!(x >= 0 && x <= 100)) { say(tr('Tingkat diskonto diisi 0 sampai 100 persen.'), true); return drawResult(false); } c.rate = x / 100; return drawResult(); }
    if (key.startsWith('ref:')) c.refs = {...R.choice.refs, [key.slice(4)]: v};
    else if (key.startsWith('f:')) c.filters = {...R.choice.filters, [key.slice(2)]: v};
    else { if (what === 'grafik') c.filters = key === 'measure' ? {} : {...R.choice.filters}; c[key] = ['first', 'last', 'step', 'year'].includes(key) ? +v : v; }
    if (key === 'measure') { delete c.by; delete c.unit; c.value = 'mutlak'; }
    if (key === 'by') { c.value = 'mutlak'; if (c.filters) delete c.filters[v]; }
    drawResult();
  }
  const view = $('#view');
  view.addEventListener('change', e => { if (ui.view !== 'hasil' || what === 'sensitivitas') return; const t = e.target, k = t.dataset.r, off = t.dataset.off, st = t.dataset.st, m = t.closest('[data-rm]');
    if (k && k !== 'year') change(k, t.value);
    if (off) { C().off = t.checked ? R.choice.off.filter(x => x !== off) : [...R.choice.off, off]; drawResult(); }
    if (st) go('calibrate', {do: 'statistik', name: st, value: t.value, scenario: ui.sc}).then(ok => ok || drawResult());
    if (m) { const on = [...m.querySelectorAll('input:checked')].map(i => i.value); if (!on.length) { say(tr('Pilih minimal satu skenario.'), true); return drawResult(false); } C()[m.dataset.rm] = on; drawResult(); } });
  view.addEventListener('input', e => { if (ui.view === 'hasil' && e.target.dataset.r === 'year') slide(+e.target.value); });
  view.addEventListener('click', e => {
    if (ui.view !== 'hasil') return; const at = a => e.target.closest(`[data-${a}]`), w = at('w')?.dataset.w, y = at('y')?.dataset.y, cal = at('cal');
    if (w) { what = w; R = null; drawResult(); app.follow(); }
    if (what === 'sensitivitas') return;
    if (at('more')) { more = !more; drawResult(false); }
    if (y) { const Y = R.options.years, n = Math.max(Y[0], Math.min(Y.at(-1), +$('#r-year').value + +y)); $('#r-year').value = n; slide(n); }
    if (at('rapi')) go('letak', {tampilan: R.data.tampilan}); if (at('notes')) yearNotes(); if (at('pin')) pin(); if (at('out')) { const r = at('out').getBoundingClientRect(); outMenu(R, $('#rp'), {kind: C().kind}, r.left, r.bottom); }
    if (cal) go('calibrate', {do: 'terapkan', name: cal.dataset.cal, scenario: R.choice.scenario}).then(ok => ok && say(tr('Faktor kalibrasi tersimpan di Data dasar.'), false, [tr('Hitung ulang'), () => app.run()]));
    if (at('uncal')) go('calibrate', {do: 'lepas', scenario: R.choice.scenario});
  });

  // ---- Ekspor satu tampilan (R-07)
  const nameOf = v => clean([S().name, v.title, v.sub && !v.title.toLowerCase().includes(v.sub.toLowerCase()) && v.sub].filter(Boolean).join(' - '));
  const copy = (t, unit) => { const x = [t.cols.map(c => c[0]), ...t.rows.map(r => r.map(raw))].map(r => r.join('\t')).join('\r\n'); navigator.clipboard.writeText(x).then(() => say(tr('Tabel disalin. Tempel di Excel dengan Ctrl+V.')), () => say(tr('Tabel tidak bisa disalin. Klik dulu di jendela Divo, lalu coba lagi.'), true)); };
  function outMenu(v, el, opt, x, y) {
    const tableTo = ext => () => app.saveAs({title: tr('Ekspor tabel'), kinds: 'excel', name: `${nameOf(v)}.${ext}`, put: (path, overwrite) => api('save_view', {path, overwrite, what: v.what, choice: {...v.choice, ...(v.what === 'grafik' ? {kind: kindOf(v.data, opt.kind)} : {})}, title: v.title})});
    const image = ext => () => app.saveAs({title: tr('Simpan gambar'), kinds: ext, name: `${nameOf(v)}.${ext}`, put: async (path, overwrite) => { const s = picture(el, {title: v.title, sub: v.sub, foot: [S().name, S().label.toLowerCase(), tr('dibuat dengan Divo')].filter(Boolean).join(', ')}); return api('save_image', {path, overwrite, data: ext === 'png' ? await png(s, 3) : s}); }});
    const has = !!el?.querySelector('svg');
    const deck = () => app.saveAs({title: tr('Ekspor ke PowerPoint'), kinds: 'pptx', name: `${nameOf(v)}.pptx`, put: (path, overwrite) => api('pptx_view', {path, overwrite, what: v.what, choice: {...v.choice, ...(v.what === 'grafik' ? {kind: kindOf(v.data, opt.kind)} : {})}, title: v.title})});
    menu([[tr('Tabel ke Excel…'), tableTo('xlsx')], [tr('Tabel ke CSV…'), tableTo('csv')], [tr('PowerPoint…'), deck], [tr('Salin tabel'), () => copy(v.tables[0])], null, [tr('Gambar PNG…'), image('png'), '', {off: !has}], [tr('Gambar SVG…'), image('svg'), '', {off: !has}]], x, y);
  }

  // ---- Catatan tahun pada grafik (D5-2): satu baris satu catatan
  async function yearNotes() {
    const d = await api('year_notes').catch(fail); if (!d) return;
    dlg({title: tr('Catatan tahun'), label: tr('Simpan'), body: `<div class="fm"><label for="f-notes">${tr('Tahun dan teks')}</label><textarea id="f-notes" name="notes" rows="7" spellcheck="false" placeholder="${tr('2030 Harga karbon mulai')}">${esc(d.catatan.map(x => `${x.tahun} ${x.teks}`).join('\n'))}</textarea><small>${tr('Satu baris satu catatan: tahun, spasi, lalu teksnya. Garis bertanda muncul pada grafik per tahun, di layar, laporan, dan PowerPoint.')}</small></div>`,
      ok: async v => { const notes = v.notes.split('\n').map(x => x.trim()).filter(Boolean).map(line => { const m = line.match(/^(\d{4})[\s:.\-–]+(.+)$/); if (!m) throw new Error(tr('Baris "{0}" harus diawali tahun, misalnya: 2030 Harga karbon mulai.', line)); return [+m[1], m[2]]; }); await ask('year_notes', {notes}); }});
  }

  // ---- Dasbor (U-06)
  function pin() {
    const v = R, c = {...v.choice, ...(v.what === 'grafik' ? {kind: kindOf(v.data, C().kind)} : {}), show: C().show || 'grafik'};
    dlg({title: tr('Simpan ke dasbor'), label: tr('Simpan'), body: `<div class="fm">${field(tr('Judul'), 'title', `${v.title}${v.sub ? `, ${v.sub}` : ''}`)}${choose(tr('Lebar'), 'width', [[1, tr('Sepertiga')], [2, tr('Dua pertiga')], [3, tr('Penuh')]], v.what === 'sankey' || v.what === 'neraca' ? 3 : 1)}</div>`,
      ok: async f => { await ask('board', {do: 'tambah', what: v.what, choice: c, title: f.title, width: +f.width, height: v.what === 'sankey' ? 420 : 330}); say(tr('Tersimpan di dasbor.'), false, [tr('Buka dasbor'), () => app.show('dasbor')]); }});
  }
  let tiles = [], bt = 0;
  async function drawBoard() {
    const v = $('#view'), B = S().board, mine = ++bt;
    if (!B.length) { v.innerHTML = `<div class="empty"><b>${tr('Dasbor masih kosong')}</b><p>${tr('Buka Hasil, atur grafiknya, lalu tekan Ke dasbor. Susunan dasbor ikut tersimpan di berkas proyek.')}</p><p><button data-b0>${tr('Buka Hasil')}</button></p></div>`; return; }
    let got; try { got = await Promise.all(B.map(t => api('view', {what: t.what, choice: t.choice}).then(x => x.result))); } catch (e) { return fail(e); }
    if (mine !== bt || ui.view !== 'dasbor') return;
    const y = v.querySelector('.board')?.parentElement.scrollTop || 0; tiles = got;
    v.innerHTML = `<div class="ctl one"><span class="mute">${tr('Seret judul untuk menyusun, seret sudut kanan bawah untuk mengubah ukuran.')}</span><span class="r"><button data-b0>${ic('tambah')}${tr('Tambah dari Hasil')}</button><button data-rep>${tr('Buat laporan…')}</button></span></div><div class="scroll"><div class="board">${B.map((t, i) => `<section class="tile" data-i="${i}" style="grid-column:span ${t.width};height:${t.height}px" aria-label="${esc(t.title || got[i].title || '')}"><div class="cap"><span title="${esc(t.title || got[i].title || '')}">${esc(t.title || got[i].title || tr('Tanpa judul'))}</span><button data-bm="${i}" aria-label="${tr('Pilihan gambar')}" title="${tr('Pilihan gambar')}">⋯</button></div><div class="in"></div><i class="sz" title="${tr('Ubah ukuran')}"></i></section>`).join('')}</div></div>`;
    v.querySelectorAll('.tile').forEach(fillTile); v.querySelector('.board').parentElement.scrollTop = y;
  }
  function fillTile(el) {
    const i = +el.dataset.i, t = S().board[i], r = tiles[i], box = el.querySelector('.in'), show = t.choice.show || 'grafik';
    if (r.empty) { box.innerHTML = r.pilih ? needsPlant() : `<p class="empty">${tr('Belum ada hasil. Tekan Hitung.')}</p>`; return; }
    const stale = r.stale.length && (r.what === 'manfaat' || r.choice.by === 'skenario' || r.stale.includes(r.choice.scenario) || r.choice.mode === 'acuan' && r.stale.includes(r.choice.reference)), lost = r.notes.slice(0, r.lost), pic = drawn(r) && show !== 'tabel';
    box.innerHTML = `${stale ? `<p class="salah nt">${tr('Hasilnya tidak sesuai lagi dengan data terakhir.')}</p>` : ''}${lost.map(n => `<p class="salah nt">${esc(n)}</p>`).join('')}${pic ? '<div class="plot"></div>' : ''}${!pic || show === 'keduanya' ? r.tables.slice(0, 1).map(x => `<div class="tw">${tableHtml(x, {split: r.what === 'neraca' ? r.data.split : -1})}</div>`).join('') : ''}`;
    box.classList.toggle('pas', pic && show !== 'keduanya' && ['grafik', 'abatement'].includes(r.what));
    if (pic) { const p = box.querySelector('.plot'), free = box.clientHeight - (stale || lost.length ? 24 : 0) - 14; draw(p, r, {kind: t.choice.kind, height: Math.max(130, (show === 'keduanya' ? free * .6 : free) - 28)}); const over = p.scrollHeight - free; if (show !== 'keduanya' && over > 2 && !['manfaat', 'teknologi'].includes(r.what)) draw(p, r, {kind: t.choice.kind, height: Math.max(120, free - 28 - over)}); }
  }
  view.addEventListener('click', e => { if (ui.view !== 'dasbor') return; const m = e.target.closest('[data-bm]'); if (e.target.closest('[data-b0]')) return app.show('hasil'); if (e.target.closest('[data-rep]')) return report(); if (!m) return;
    const i = +m.dataset.bm, t = S().board[i], r = m.getBoundingClientRect(), el = m.closest('.tile'), setTo = o => go('board', {do: 'ubah', i, ...o});
    menu([[tr('Ganti judul…'), () => dlg({title: tr('Judul gambar'), label: tr('Simpan'), body: `<div class="fm">${field(tr('Judul'), 'title', t.title)}</div>`, ok: f => ask('board', {do: 'ubah', i, title: f.title})})], [tr('Buka di Hasil'), () => { what = t.what; pick[what] = {...t.choice, show: t.choice.show === 'tabel' ? 'tabel' : 'keduanya'}; R = null; if (t.choice.scenario) ui.sc = t.choice.scenario; app.show('hasil'); }], null,
      tr('Lebar'), ...[[1, tr('Sepertiga')], [2, tr('Dua pertiga')], [3, tr('Penuh')]].map(([w, n]) => [n, () => setTo({width: w}), '', {tick: t.width === w}]), null,
      tr('Isi'), ...(drawn(tiles[i]) ? [['grafik', tr('Grafik')], ['tabel', tr('Tabel')], ['keduanya', tr('Grafik dan tabel')]].map(([k, n]) => [n, () => setTo({choice: {...t.choice, show: k}}), '', {tick: (t.choice.show || 'grafik') === k}]) : [[tr('Tabel'), () => {}, '', {tick: true}]]), null,
      [tr('Pindahkan ke depan'), () => go('board', {do: 'pindah', i, to: i - 1}), '', {off: !i}], [tr('Pindahkan ke belakang'), () => go('board', {do: 'pindah', i, to: i + 1}), '', {off: i === S().board.length - 1}], [tr('Salin'), () => go('board', {do: 'salin', i})], [tr('Ekspor…'), () => setTimeout(() => outMenu({...tiles[i], title: t.title || tiles[i].title}, el.querySelector('.plot'), t.choice, r.left, r.bottom)), '', {off: tiles[i].empty}], null, [tr('Hapus dari dasbor'), () => go('board', {do: 'hapus', i}).then(() => say(tr('Dihapus dari dasbor.'), false, [tr('Urungkan'), app.undo]))]], r.left, r.bottom); });
  view.addEventListener('pointerdown', e => {
    if (ui.view !== 'dasbor' || e.button) return; const tile = e.target.closest('.tile'); if (!tile || e.target.closest('button')) return; const i = +tile.dataset.i, x0 = e.clientX, y0 = e.clientY, B = tile.parentElement;
    if (e.target.closest('.sz')) { e.preventDefault(); const r = tile.getBoundingClientRect(), col = B.clientWidth / 3; let w = S().board[i].width, h = r.height;
      return drag(m => { w = Math.max(1, Math.min(3, Math.round((r.width + m.clientX - x0) / col))); h = Math.round(Math.max(160, Math.min(900, r.height + m.clientY - y0)) / 10) * 10; tile.style.gridColumn = `span ${w}`; tile.style.height = h + 'px'; }, ok => ok ? go('board', {do: 'ubah', i, width: w, height: h}) : drawBoard()); }
    if (!e.target.closest('.cap')) return; e.preventDefault(); let to = null, on = false;
    drag(m => { if (!on && Math.hypot(m.clientX - x0, m.clientY - y0) < 6) return; on = true; tile.classList.add('lift'); B.querySelectorAll('.tile').forEach(t => t.classList.remove('kiri', 'kanan')); const t = document.elementFromPoint(m.clientX, m.clientY)?.closest('.tile'); to = null; if (!t || t === tile) return; const r = t.getBoundingClientRect(), after = m.clientX > r.left + r.width / 2, j = +t.dataset.i; t.classList.add(after ? 'kanan' : 'kiri'); to = j + (after ? 1 : 0); if (to > i) to--; }, ok => { tile.classList.remove('lift'); B.querySelectorAll('.tile').forEach(t => t.classList.remove('kiri', 'kanan')); if (ok && to !== null && to !== i) go('board', {do: 'pindah', i, to}); });
  });
  function drag(move, end) { const done = ok => { removeEventListener('pointermove', move); removeEventListener('pointerup', up); removeEventListener('keydown', key, true); end(ok); }, up = () => done(true), key = q => { if (q.key === 'Escape') { q.stopPropagation(); done(false); } }; addEventListener('pointermove', move); addEventListener('pointerup', up); addEventListener('keydown', key, true); }

  // ---- Variabel sendiri (U-07)
  async function variables(edit = null) {
    const L = S().variables;
    if (edit === null && L.length) return dlg({title: tr('Variabel sendiri'), wide: true, body: `<p>${tr('Dihitung dari hasil dan tampil di Grafik, dasbor, serta ekspor. Tidak pernah memengaruhi perhitungan.')}</p><table class="list"><thead><tr><th>${tr('Nama')}</th><th>${tr('Rumus')}</th><th>${tr('Satuan')}</th><th></th></tr></thead><tbody>${L.map((v, i) => `<tr><td><b>${esc(v.name)}</b></td><td>${esc(v.formula)}</td><td>${esc(v.unit)}</td><td style="white-space:nowrap;text-align:right"><button type="button" data-ve="${i}">${tr('Ubah')}</button> <button type="button" data-vs="${i}">${tr('Tampilkan')}</button> <button type="button" data-vd="${i}">${tr('Hapus')}</button></td></tr>`).join('')}</tbody></table>`, buttons: [[tr('Tambah variabel'), () => { setTimeout(() => variables({})); }]],
      ready: f => f.querySelector('.bd').onclick = async e => { const g = k => e.target.closest(`[data-${k}]`)?.dataset[k], er = $('#dlg .er'); if (g('ve')) variables(L[g('ve')]); if (g('vs')) { $('#dlg').close(); showVar(L[g('vs')].name); } if (g('vd')) try { await ask('variable', {do: 'hapus', name: L[g('vd')].name}); S().variables.length ? variables() : $('#dlg').close(); } catch (x) { er.textContent = x.message; } }});
    const old = edit?.name || '', {names} = await api('names'), N = [...names, ...L.filter(v => v.name !== old).map(v => [v.name, v.unit])];
    dlg({title: old ? tr('Ubah {0}', old) : tr('Variabel baru'), wide: true, label: tr('Simpan'), body: `<div class="fm">${field(tr('Nama'), 'new', old, 'placeholder="' + tr('misalnya Intensitas emisi') + '"')}<label for="f-formula">${tr('Rumus')}</label><textarea id="f-formula" name="formula" rows="2" spellcheck="false" placeholder="${tr('misalnya [Emisi Scope 1] / [Produksi Semen]')}">${esc(edit?.formula || '')}</textarea>${field(tr('Satuan'), 'unit', edit?.unit || '', 'placeholder="' + tr('misalnya t CO2/t') + '"')}<small>${tr('Ditulis apa adanya. Bila satuan hasilnya berbeda, kalikan sendiri di rumus.')}</small>${field(tr('Keterangan'), 'note', edit?.note || '')}<span>${tr('Sisipkan angka')}</span><div><input type="search" id="vq" placeholder="${tr('Cari, misalnya listrik')}" aria-label="${tr('Cari angka')}" style="width:100%"><div id="vn" class="pickbox"></div></div></div>`,
      ready: f => { const list = () => { const q = f.querySelector('#vq').value.toLowerCase(); f.querySelector('#vn').innerHTML = N.filter(([n]) => n.toLowerCase().includes(q)).map(([n, u]) => `<button type="button" data-in="${esc(n)}"><span>${esc(n)}</span><i>${esc(u)}</i></button>`).join('') || `<p class="mute">${tr('Tidak ada yang cocok.')}</p>`; }; list(); f.querySelector('#vq').oninput = list; f.querySelector('#vq').onkeydown = e => { if (e.key === 'Enter') { e.preventDefault(); f.querySelector('[data-in]')?.click(); } };
        f.querySelector('#vn').onclick = e => { const n = e.target.closest('[data-in]')?.dataset.in, t = f.elements.formula; if (!n) return; t.setRangeText(`[${n}]`, t.selectionStart, t.selectionEnd, 'end'); t.focus(); }; },
      ok: async v => { await ask('variable', {do: old ? 'ubah' : 'tambah', name: old || v.new, new: v.new, formula: v.formula, unit: v.unit, note: v.note}); showVar(v.new.replace(/\s+/g, ' ').trim()); }});
  }
  const showVar = n => { what = 'grafik'; pick.grafik = {measure: 'var:' + n}; R = null; app.show('hasil'); };

  // ---- Ekstrak data (F-04)
  async function extract() {
    const d = await api('catalog').catch(fail); if (!d) return; let t, busy = 0; const on = ui.ex ||= {keys: d.groups.some(g => g.group === 'Hasil') ? ['hasil/emisi_total', 'hasil/energi'] : ['masukan/Aliran/harga'], scenarios: d.scenarios.filter(s => s !== BASE).slice(0, 2)}, Y = Array.from({length: d.last - d.first + 1}, (_, i) => d.first + i);
    const read = f => ({keys: [...f.querySelectorAll('[data-key]:checked')].map(x => x.value), scenarios: [...f.querySelectorAll('[data-exs]:checked')].map(x => x.value), first: +f.elements.first.value, last: +f.elements.last.value, step: +f.elements.step.value, layout: f.elements.layout.value});
    dlg({title: tr('Ekstrak data'), wide: true, body: `<div class="ex"><div><input type="search" id="eq" placeholder="${tr('Cari variabel')}" aria-label="${tr('Cari variabel')}"><div class="pickbox tall" id="ek">${d.groups.map(g => `<fieldset class="flat"><legend><label><input type="checkbox" data-all>${esc(g.group)}</label></legend>${g.items.map(([k, n]) => `<label><input type="checkbox" data-key value="${esc(k)}"${on.keys.includes(k) ? ' checked' : ''}>${esc(n)}</label>`).join('')}</fieldset>`).join('')}</div></div>
      <div class="exr"><fieldset><legend>${tr('Skenario')}</legend>${d.scenarios.map(s => `<label><input type="checkbox" data-exs value="${esc(s)}"${on.scenarios.includes(s) ? ' checked' : ''}>${esc(own(s))}</label>`).join('')}</fieldset><div class="fm"><label for="f-first">${tr('Tahun')}</label><div class="two"><select id="f-first" name="first">${opts(Y, on.first || d.base)}</select><span>${tr('sampai')}</span><select name="last" aria-label="${tr('Tahun terakhir')}">${opts(Y, on.last || d.last)}</select></div>${choose(tr('Tiap'), 'step', [1, 5, 10].map(n => [n, n > 1 ? tr('{0} tahun', n) : tr('1 tahun')]), on.step || 5)}${choose(tr('Bentuk'), 'layout', [['mendatar', tr('Tahun ke samping')], ['menurun', tr('Satu baris per angka')]], on.layout)}</div></div></div><p id="en" class="mute" style="margin:8px 0 4px"></p><div id="ep" class="tw" style="max-height:26vh;overflow:auto"></div>`,
      ready: f => {
        const look = () => { ui.ex = read(f); clearTimeout(t); t = setTimeout(async () => { const n = ++busy, a = read(f); if (!a.keys.length || !a.scenarios.length) { f.querySelector('#en').textContent = tr('Pilih minimal satu variabel dan satu skenario.'); f.querySelector('#ep').innerHTML = ''; return; } try { const x = await api('extract', a); if (n !== busy) return; const T0 = x.tables[0]; f.querySelector('#en').textContent = `${tr('{0} baris.', num(x.rows, 9))}${x.rows > 30 ? tr(' Contoh 30 baris pertama:') : ''} ${x.notes.join(' ')}`; f.querySelector('#ep').innerHTML = x.rows ? tableHtml({...T0, cols: T0.cols.map(c => [c[0], c[1] === 'year' ? 'text' : c[1]]), rows: T0.rows.slice(0, 30)}) : ''; } catch (e) { f.querySelector('#en').textContent = e.message; } }, 120); };
        const sync = () => f.querySelectorAll('#ek fieldset').forEach(s => { const K = [...s.querySelectorAll('[data-key]')], n = K.filter(x => x.checked).length, a = s.querySelector('[data-all]'); a.checked = n === K.length; a.indeterminate = n > 0 && n < K.length; });
        f.onchange = e => { if (e.target.matches('[data-all]')) e.target.closest('fieldset').querySelectorAll('[data-key]').forEach(x => { if (!x.closest('label').hidden) x.checked = e.target.checked; }); sync(); look(); };
        f.querySelector('#eq').oninput = e => { const q = e.target.value.toLowerCase(); f.querySelectorAll('#ek fieldset').forEach(s => { let any = false; s.querySelectorAll(':scope>label').forEach(l => { l.hidden = !l.textContent.toLowerCase().includes(q); any ||= !l.hidden; }); s.hidden = !any; }); };
        f.querySelector('#eq').onkeydown = e => { if (e.key === 'Enter') e.preventDefault(); }; sync(); look(); },
      buttons: [[tr('Salin'), async (_, f) => { const x = await api('copy_extract', read(f)); copy(x.tables[0]); return false; }]], label: tr('Simpan ke Excel atau CSV…'),
      ok: async (_, f) => { const a = read(f); if (!a.keys.length || !a.scenarios.length) throw new Error(tr('Pilih minimal satu variabel dan satu skenario.')); setTimeout(() => app.saveAs({title: tr('Simpan data'), kinds: 'excel', name: clean(`${S().name} - data`) + '.xlsx', put: (path, overwrite) => api('save_extract', {path, overwrite, ...a})})); }});
  }

  // ---- Laporan (F-05)
  async function report() {
    const d = await api('sections').catch(fail), done = S().scenarios.filter(s => s.status === 'terkini' || s.status === 'usang').map(s => s.name); if (!d) return;
    if (!done.length) return say(tr('Hitung dulu modelnya. Laporan dibuat dari hasil.'), true);
    const on = ui.rep || {scenarios: done.slice(0, 3), sections: d.sections.map(x => x[0]).filter(k => k !== 'dasbor' || S().board.length)}, old = done.filter(s => S().stale.includes(s));
    const chosen = v => { if (!v.scenarios.length || !v.sections.length) throw new Error(tr('Pilih minimal satu skenario dan satu bagian.')); ui.rep = v; return v; };
    const deck = v => { chosen(v); setTimeout(() => app.saveAs({title: tr('Simpan presentasi'), kinds: 'pptx', name: clean(v.title || S().name) + '.pptx', note: tr('Grafiknya bisa diedit di PowerPoint.'), wait: tr('Membuat presentasi…'), put: (path, overwrite) => api('pptx', {path, overwrite, ...v})})); };
    dlg({title: tr('Buat laporan'), label: tr('Buat PDF dan Word…'), buttons: [[tr('Buat PowerPoint…'), deck]], body: `${old.length ? `<p class="salah">${tr('Hasil {0} tidak sesuai lagi dengan data terakhir. Hitung dulu bila perlu.', esc(old.join(', ')))}</p>` : ''}<div class="fm">${field(tr('Judul'), 'title', on.title || tr('Laporan {0}', S().name))}${field(tr('Penyusun'), 'author', on.author || '')}${many(tr('Skenario'), 'scenarios', done, on.scenarios)}${choose(tr('Bahasa laporan'), 'lang', [['id', 'Bahasa Indonesia'], ['en', 'English']], on.lang || S().settings.bahasa_berkas || S().settings.bahasa)}<span>${tr('Isi')}</span><fieldset data-many="sections" style="max-height:260px">${d.sections.map(([k, n]) => `<label><input type="checkbox" value="${k}"${on.sections.includes(k) ? ' checked' : ''}${k === 'dasbor' && !S().board.length ? ' disabled' : ''}>${esc(n)}</label>`).join('')}</fieldset></div>`,
      ok: async v => { chosen(v); if (!d.printer) throw new Error(tr('Laporan membutuhkan Microsoft Edge atau Google Chrome di komputer ini.'));
        setTimeout(() => app.saveAs({title: tr('Simpan laporan'), kinds: 'laporan', name: clean(v.title || S().name) + '.pdf', note: tr('Berkas Word dengan nama yang sama ikut dibuat.'), wait: tr('Membuat laporan. Biasanya kurang dari satu menit…'), done: x => [tr('Laporan selesai: {0} dan versi Word-nya.', x.pdf.split(/[\\/]/).pop()), x.pdf], put: (path, overwrite) => api('report', {path, overwrite, ...v})})); }});
  }
  return {drawResult, drawBoard, reset, topic: () => tr(WHAT[what]), variables, extract, report, pin: () => R && !R.empty && what !== 'kalibrasi' && what !== 'sensitivitas' ? pin() : say(tr('Buka dulu grafiknya di Hasil.')), resize: () => { if (ui.view === 'hasil' && what === 'sensitivitas') sens.draw(); else if (ui.view === 'hasil' && R && !R.empty) body(); if (ui.view === 'dasbor') $('#view').querySelectorAll('.tile').forEach(fillTile); }};
}
