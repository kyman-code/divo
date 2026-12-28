// Layar Keuangan: siapa membayar, siapa mendapat apa, dan siapa menanggung risiko.
// Semua angka dihitung server dari dua hasil hitung; layar ini hanya menulis pengaturan dan menampilkannya.
import {tr} from './bahasa.js';
import {$, esc, num, raw, locale, DEMO} from './dasar.js';
import {plot} from './grafik.js';

const TABS = [['dana', 'Pendanaan'], ['kas', 'Arus kas'], ['risiko', 'Risiko'], ['banding', 'Perbandingan']];
const PARTIES = ['pabrik', 'bank', 'leasing', 'esco', 'pengembang', 'hibah'];
const clean = s => String(s).replace(/[\\/:*?"<>|\n]/g, '-').replace(/\s+/g, ' ').trim().slice(0, 110);
const pct = v => v === null || v === undefined ? '–' : num(100 * v, 3) + '%';
const years = v => v === null || v === undefined ? '–' : num(v);
const money = v => v === null || v === undefined ? '–' : num(Math.abs(v) < 0.05 ? 0 : v, 5);
const cover = v => v === null || v === undefined ? '–' : num(v, 3);

export function setupFinance(app) {
  const {api, ui, say, fail, opts, ask, saveAs, confirm} = app, S = () => app.S(), view = $('#view');
  const st = {tab: 'dana', chart: 'tahunan', open: false};
  let D = null, ticket = 0;
  const here = () => ui.view === 'keuangan';
  const party = k => D.pihak_def.find(p => p.kunci === k).nama;
  const parse = v => { const s = String(v).trim(); return +(locale.desimal === ',' ? s.replace(/\./g, '').replace(',', '.') : s.replace(/,/g, '')); };

  // ---- Menulis pengaturan. D.isi diperbarui lebih dulu, supaya ubahan berikutnya tidak menimpa ubahan yang baru dikirim
  function save(change) {
    const isi = structuredClone(D.isi);
    change(isi);
    isi.skenario = D.skenario; isi.acuan = D.acuan;
    D.isi = isi;
    return ask('keu_simpan', {isi}).catch(fail);
  }
  function set(isi, path, value) {
    let o = isi;
    path.slice(0, -1).forEach((k, i) => o = o[k] ??= typeof path[i + 1] === 'number' ? [] : {});
    const k = path.at(-1);
    if (value === undefined) delete o[k]; else o[k] = value;
  }

  // ---- Isian
  const box = (path, value, label, hint = '', wide = false) => {
    const id = 'k-' + path.join('-');
    return `<label for="${id}">${esc(label)}</label><input type="text" id="${id}" class="stat${wide ? ' lebar' : ''}" data-p="${esc(JSON.stringify(path))}" data-num value="${esc(raw(value))}" placeholder="${esc(hint)}" autocomplete="off">`;
  };
  function general() {
    const isi = D.isi, tax = isi.pajak || {};
    return `<section class="kartu"><h3>${tr('Umum')}</h3><div class="angka-isi">${box(['inflasi'], isi.inflasi, tr('Inflasi (% per tahun)'), '0')}</div>
      <label class="ck"><input type="checkbox" id="k-pajak" data-pajak${tax.aktif ? ' checked' : ''}>${tr('Hitung pajak penghasilan dan penyusutan')}</label>
      ${tax.aktif ? `<div class="angka-isi">${box(['pajak', 'tarif'], tax.tarif, tr('Tarif pajak (%)'))}</div>` : ''}
      <details id="k-imbal"${st.open ? ' open' : ''}><summary>${tr('Imbal hasil yang diminta setiap pihak (% per tahun)')}</summary>
      <div class="angka-isi">${D.pihak_def.map(p => box(['imbal', p.kunci], isi.imbal?.[p.kunci], p.nama, D.imbal_bawaan === null ? '' : raw(+D.imbal_bawaan.toFixed(2)))).join('')}</div>
      <p class="mute nt">${tr('Dipakai untuk NPV. Kosong berarti tingkat diskonto sosial proyek.')}</p></details></section>`;
  }
  function scheme(p, i, def) {
    const terms = def.kunci === 'jaminan' ? p.jaminan : p.skema?.[def.kunci], on = !!terms, id = `k-s-${i}-${def.kunci}`;
    const head = `<label class="ck"><input type="checkbox" id="${id}" data-skema="${def.kunci}" data-i="${i}"${on ? ' checked' : ''}>${esc(def.nama)}</label>`;
    if (!on) return head;
    const base = def.kunci === 'jaminan' ? ['paket', i, 'jaminan'] : ['paket', i, 'skema', def.kunci];
    const fields = def.isian.map(f => box([...base, f.kunci], terms[f.kunci], f.label.charAt(0).toUpperCase() + f.label.slice(1), f.wajib ? tr('wajib diisi') : f.bawaan === null ? tr('biaya teknologinya') : raw(f.bawaan))).join('');
    const share = def.kunci === 'jaminan' ? '' : box([...base, 'porsi'], terms.porsi, tr('Porsi investasi (%)'), def.kunci === 'ppa' ? '100' : '0');
    return `${head}<div class="isi-skema"><div class="angka-isi">${share}${fields}</div>${def.kunci === 'ppa' ? sellers(p, i, terms) : ''}</div>`;
  }
  function sellers(p, i, terms) {
    const picked = terms.pemasok || [], mine = D.teknologi.find(t => (p.teknologi || []).includes(t.nama) && t.satuan) || D.pemasok.find(s => picked.includes(s.nama));
    const unit = `<div class="angka-isi"><label for="k-satuan-${i}">${tr('Satuan tarif')}</label><input type="text" id="k-satuan-${i}" class="stat lebar" data-p="${esc(JSON.stringify(['paket', i, 'skema', 'ppa', 'satuan']))}" value="${esc(terms.satuan || '')}" placeholder="${esc(mine?.satuan || '')}" autocomplete="off"></div>`;
    const gone = picked.filter(n => !D.pemasok.some(s => s.nama === n)).map(n => ({nama: n, hilang: true}));
    const list = [...D.pemasok, ...gone];
    return unit + (list.length ? `<p class="nt">${tr('Ganti juga pembayaran ke pemasok kontrak ini dengan tarif PPA:')}</p>${list.map(s => `<label class="ck"><input type="checkbox" id="k-pm-${i}-${esc(s.nama)}" data-pemasok="${esc(s.nama)}" data-i="${i}"${picked.includes(s.nama) ? ' checked' : ''}>${esc(s.nama)}${s.hilang ? ` <span class="mute">${tr('(tidak ada di hasil skenario ini)')}</span>` : ''}</label>`).join('')}<p class="nt">${tr('Investasi pengembang bawaan hanya biaya teknologi paket. Bila pemasok kontrak ikut dicentang, isi investasinya termasuk pembangkit untuk kontrak itu; kalau tidak, NPV pengembang terlalu tinggi.')}</p>` : '');
  }
  function pack(p, i) {
    const taken = {}; (D.isi.paket || []).forEach((q, j) => { if (j !== i) (q.teknologi || []).forEach(t => taken[t] = q.nama); });
    const share = D.teknologi.filter(t => (p.teknologi || []).includes(t.nama)).reduce((a, t) => a + t.porsi, 0);
    const used = D.skema.reduce((a, s) => { const x = p.skema?.[s.kunci]; return a + (x ? +(x.porsi ?? (s.kunci === 'ppa' ? 100 : 0)) || 0 : 0); }, 0);
    const techs = D.teknologi.length ? D.teknologi.map(t => `<label class="ck"><input type="checkbox" id="k-t-${i}-${esc(t.nama)}" data-tek="${esc(t.nama)}" data-i="${i}"${(p.teknologi || []).includes(t.nama) ? ' checked' : ''}${taken[t.nama] ? ' disabled' : ''}>${esc(t.nama)} <span class="mute">${taken[t.nama] ? tr('di paket {0}', esc(taken[t.nama])) : `${money(t.investasi)} ${esc(D.uang)}`}</span></label>`).join('')
      : `<p class="mute nt">${tr('Skenario ini tidak menambah investasi dibanding acuannya.')}</p>`;
    return `<section class="kartu paket"><div class="kp"><input type="text" id="k-nama-${i}" data-p="${esc(JSON.stringify(['paket', i, 'nama']))}" value="${esc(p.nama)}" aria-label="${tr('Nama paket')}" autocomplete="off"><button data-hapus="${i}">${tr('Hapus paket')}</button></div>
      <div class="dua-kolom"><div><h4>${tr('Teknologi dalam paket')}</h4>${techs}<div class="angka-isi">${box(['paket', i, 'porsi'], p.porsi, tr('Porsi penghematan paket (%)'), raw(+share.toFixed(1)))}</div>
      <p class="mute nt">${tr('Kosong berarti menurut porsi investasinya.')}</p></div>
      <div><h4>${tr('Skema pembiayaan')}</h4>${D.skema.map(s => scheme(p, i, s)).join('')}${scheme(p, i, {kunci: 'jaminan', ...D.jaminan})}
      <p class="nt${used > 100 ? ' salah' : ' mute'}">${used > 100 ? tr('Jumlah porsi {0}%, lebih dari 100%.', num(used)) : tr('Modal sendiri: {0}% sisanya.', num(100 - used))}</p></div></div></section>`;
  }
  function summary() {
    const h = D.hasil; if (!h) return '';
    const f = h.pihak[0];
    return `<p class="ringkas">${tr('Pabrik: NPV {0} {1}, IRR {2}, balik modal {3} tahun.', money(f.npv), esc(D.uang), pct(f.irr), years(f.balik))}</p>`;
  }
  const funding = () => `<p class="mute nt">${tr('Pilih acuan yang harga karbon dan harga energinya sama dengan skenario ini, hanya tanpa investasinya, supaya yang terlihat benar-benar dampak investasinya.')}</p>${summary()}${general()}${(D.isi.paket || []).map(pack).join('')}
    <div class="acts"><button data-k="tambah" id="k-tambah">${tr('Tambah paket')}</button></div>
    ${(D.isi.paket || []).length ? '' : `<p class="mute nt">${tr('Kelompokkan investasi menjadi paket, misalnya PLTS atap atau boiler biomassa, lalu pilih cara mendanai tiap paket. Investasi di luar paket dibayar pabrik dengan modal sendiri.')}</p>`}`;

  // ---- Hasil
  const need = () => `<p class="mute">${tr('Belum ada angka untuk ditampilkan.')}</p>`;
  function cash() {
    const h = D.hasil; if (!h) return need();
    const dscr = h.paket.filter(p => p.dscr);
    return `<div class="ctl one"><label><span>${tr('Grafik')}</span><select id="k-grafik" data-grafik>${opts([['tahunan', tr('Arus kas tahunan')], ['kumulatif', tr('Arus kas kumulatif')]], st.chart)}</select></label></div>
      <div class="plot" id="k-plot"></div>
      <h3>${tr('Indikator setiap pihak')}</h3><div class="tw"><table class="tb"><thead><tr><th class="l">${tr('Pihak')}</th><th>NPV (${esc(D.uang)})</th><th>IRR</th><th>${tr('Balik modal (tahun)')}</th></tr></thead><tbody>${h.pihak.map(p => `<tr><td class="l">${esc(p.nama)}</td><td>${money(p.npv)}</td><td>${pct(p.irr)}</td><td>${years(p.balik)}</td></tr>`).join('')}</tbody></table></div>
      ${dscr.length ? `<h3>${tr('Kemampuan bayar utang')}</h3><div class="tw"><table class="tb"><thead><tr><th class="l">${tr('Paket')}</th><th>${tr('DSCR terendah')}</th><th>${tr('DSCR rata-rata')}</th></tr></thead><tbody>${dscr.map(p => `<tr><td class="l">${esc(p.nama)}</td><td>${cover(p.dscr.terendah)}</td><td>${cover(p.dscr.rata)}</td></tr>`).join('')}</tbody></table></div>
      <p class="mute nt">${tr('DSCR = penghematan paket dibagi cicilannya di tahun itu. Di bawah 1 berarti penghematan tidak cukup untuk membayar cicilan.')}</p>` : ''}
      <h3>${tr('Arus kas per tahun')} (${esc(D.uang)})</h3><div class="tw"><table class="tb"><thead><tr><th class="l">${tr('Tahun')}</th>${h.pihak.map(p => `<th>${esc(p.nama)}</th>`).join('')}</tr></thead><tbody>${h.tahun.map((y, i) => `<tr${y === h.akhir + 1 ? ' class="sambung"' : ''}><td class="l">${y}</td>${h.pihak.map(p => `<td>${money(p.arus[i])}</td>`).join('')}</tr>`).join('')}</tbody></table></div>
      <p class="mute nt">${tr('IRR dan balik modal kosong bila arus kas pihak itu tidak pernah negatif, atau modalnya tidak pernah kembali.')}</p>
      <p class="mute nt">${tr('Angka positif berarti uang masuk ke pihak itu, angka negatif uang keluar. Semuanya selisih terhadap skenario acuan, dalam uang tahun berjalan.')} ${tr('Sesudah {0}, penghematan tahun terakhir diteruskan sampai umur investasinya habis.', h.akhir)}</p>`;
  }
  function chart() {
    const el = $('#k-plot'), h = D?.hasil; if (!el || !h) return;
    const sum = row => st.chart === 'kumulatif' ? row.reduce((a, v) => (a.push((a.at(-1) || 0) + v), a), []) : row;
    plot(el, {years: h.tahun, series: h.pihak.map(p => ({n: p.nama, y: sum(p.arus), c: PARTIES.indexOf(p.kunci)})), unit: D.uang, kind: 'garis', title: tr('Arus kas'), height: 280});
  }
  function risk() {
    const h = D.hasil, values = D.isi.guncangan || {};
    const shown = PARTIES.filter(k => k === 'pabrik' || h?.risiko.some(r => r.npv && Math.abs(r.npv[k]) > 1e-9) || h?.pihak.some(p => p.kunci === k));
    const input = r => r.bawaan === null ? '–' : `<input type="text" class="stat" id="k-g-${r.kunci}" data-p="${esc(JSON.stringify(['guncangan', r.kunci]))}" data-num value="${esc(raw(values[r.kunci] ?? ''))}" placeholder="${esc(raw(r.bawaan))}" aria-label="${esc(r.nama)}" autocomplete="off"> <span class="mute">${esc(r.satuan)}</span>`;
    const found = k => h?.risiko.find(r => r.risiko === k);
    const table = `<div class="tw"><table class="tb risiko"><thead><tr><th class="l">${tr('Risiko')}</th><th class="l">${tr('Guncangan')}</th>${h ? shown.map(k => `<th>${tr('Perubahan NPV {0}', esc(party(k)))}</th>`).join('') : ''}</tr></thead><tbody>${D.risiko_def.map(r => { const got = found(r.kunci);
      return `<tr><td class="l">${esc(r.nama)}</td><td class="l satu">${input(r)}</td>${!h ? '' : got?.npv ? shown.map(k => `<td class="${got.npv[k] < -0.05 ? 'turun' : ''}">${money(got.npv[k])}</td>`).join('') : `<td class="l mute" colspan="${shown.length}">${esc(got?.catatan || '')}</td>`}</tr>`; }).join('')}</tbody></table></div>`;
    const packs = D.isi.paket || [];
    const who = !packs.length ? '' : `<h3>${tr('Siapa menanggung')}</h3><div class="tw"><table class="tb"><thead><tr><th class="l">${tr('Risiko')}</th>${packs.map(p => `<th class="l">${esc(p.nama)}</th>`).join('')}</tr></thead><tbody>${D.risiko_def.filter(r => r.bawaan !== null).map(r => `<tr><td class="l">${esc(r.nama)}</td>${packs.map((p, i) => `<td class="l"><select id="k-w-${i}-${r.kunci}" data-tanggung="${r.kunci}" data-i="${i}" aria-label="${esc(r.nama)}, ${esc(p.nama)}">${opts([['', tr('Sesuai kontrak')], ...D.pihak_def.map(x => [x.kunci, x.nama])], p.tanggung?.[r.kunci] || '')}</select></td>`).join('')}</tr>`).join('')}</tbody></table></div>
      <p class="mute nt">${tr('Sesuai kontrak: dampaknya jatuh menurut cara kerja skema. Memilih satu pihak berarti kontrak memindahkan seluruh perubahan arus kas paket itu kepada pihak tersebut.')}</p>`;
    return `${table}<p class="mute nt">${tr('Setiap baris diuji sendiri terhadap kasus dasar. Angka bawaan hanyalah pilihan untuk menguji, bukan ramalan; isi sesuai keyakinan Anda. Pilihan teknologi tidak dihitung ulang.')} ${tr('Kurs hanya berpengaruh pada teknologi yang porsi valuta asingnya diisi di Data.')}</p>${who}`;
  }
  function compare() {
    const h = D.hasil; if (!h) return need();
    if (!h.paket.length) return `<p class="mute">${tr('Buat paket di tab Pendanaan untuk membandingkan skemanya.')}</p>`;
    return h.paket.map(p => `<h3>${esc(p.nama)}</h3><p class="mute nt">${tr('Investasi {0} {1}. Biaya modal campuran, tanpa inflasi: {2}.', money(p.investasi), esc(D.uang), num(p.biaya_modal, 3) + '%')}</p>
      <div class="tw"><table class="tb"><thead><tr><th class="l">${tr('Skema')}</th><th>${tr('NPV Pabrik')} (${esc(D.uang)})</th><th>${tr('IRR Pabrik')}</th><th>${tr('Balik modal (tahun)')}</th><th>${tr('DSCR terendah')}</th></tr></thead><tbody>${p.banding.map((w, i) => `<tr${i ? '' : ' class="utama"'}><td class="l">${esc(w.nama)}</td><td>${money(w.npv)}</td><td>${pct(w.irr)}</td><td>${years(w.balik)}</td><td>${cover(w.dscr)}</td></tr>`).join('')}</tbody></table></div>`).join('') +
      `<p class="mute nt">${tr('Baris selain campuran menganggap seluruh investasi paket didanai skema itu saja, dengan syarat yang Anda isi.')}</p>
      <div class="acts"><button data-k="modal">${tr('Salin biaya modal ke tingkat diskonto…')}</button></div>
      <p class="mute nt">${tr('Hasil teknis tidak berubah oleh pendanaan. Tombol ini menulis biaya modal tiap paket ke tingkat diskonto teknologinya di skenario {0}; sesudah dihitung ulang, pilihan teknologinya bisa berbeda.', esc(D.skenario))}</p>`;
  }

  // ---- Seluruh layar
  async function draw() {
    const t = ++ticket;
    let got; try { got = await api('keuangan'); } catch (e) { if (t === ticket && here()) view.innerHTML = `<p class="empty">${esc(e.message)}</p>`; return; }
    if (t !== ticket || !here()) return;
    D = got; paint();
  }
  function paint() {
    // Menggambar ulang tidak boleh membuang yang sedang diketik atau memindahkan gulungan
    const scroll = view.querySelector('#k-body')?.scrollTop || 0, at = document.activeElement, had = at?.id?.startsWith('k-') ? at.id : null;
    const typed = had && at.matches('input[type=text]') && at.value !== at.defaultValue ? at.value : null;
    const select = (id, label, value) => `<label><span>${label}</span><select id="${id}" data-pilih="${id}" aria-label="${label}">${opts(D.daftar.map(s => [s.nama, s.nama]), value)}</select></label>`;
    const notes = [D.galat && `<p class="note salah">${esc(D.galat)}${D.daftar.some(s => s.status !== 'terkini') ? ` <button data-k="hitung">${tr('Hitung')}</button>` : ''}</p>`,
      D.usang.length && `<p class="note">${tr('Hasil {0} sudah usang. Tekan Hitung untuk angka terbaru.', esc(D.usang.join(', ')))} <button data-k="hitung">${tr('Hitung')}</button></p>`,
      D.hasil?.pelanggaran && `<p class="note">${tr('Skenario ini melanggar batas, jadi biayanya belum lengkap.')}</p>`].filter(Boolean).join('');
    const body = {dana: funding, kas: cash, risiko: risk, banding: compare}[st.tab]();
    view.innerHTML = `<div class="tabs sub" role="tablist">${TABS.map(([k, n]) => `<button role="tab" id="k-tab-${k}" data-tab="${k}" aria-selected="${k === st.tab}">${tr(n)}</button>`).join('')}</div>
      <div class="ctl one selalu">${select('k-sc', tr('Skenario'), D.skenario)}${select('k-ref', tr('Skenario acuan'), D.acuan)}<span class="r">${D.hasil && !DEMO ? `<button data-k="ekspor">${tr('Ekspor ke Excel…')}</button>` : ''}</span></div>
      ${notes}<div class="scroll pad" id="k-body">${body}<p class="mute nt batas">${tr('Divo tidak memberi nasihat investasi. Periksa syarat pendanaan yang sebenarnya dengan lembaga keuangan atau penasihat Anda.')}</p></div>`;
    if (st.tab === 'kas') chart();
    $('#k-body').scrollTop = scroll;
    if (had) { const el = document.getElementById(had); if (el) { el.focus({preventScroll: true}); if (typed !== null) el.value = typed; } }
    const d = $('#k-imbal'); if (d) d.ontoggle = () => { st.open = d.open; };
  }

  view.addEventListener('change', e => {
    if (!here() || !D) return; const t = e.target, d = t.dataset, i = +d.i;
    if (d.pilih) { D[d.pilih === 'k-sc' ? 'skenario' : 'acuan'] = t.value; return save(() => {}); }
    if (d.grafik !== undefined) { st.chart = t.value; return chart(); }
    if (d.p) {
      const path = JSON.parse(d.p), text = t.value.trim();
      if (d.num !== undefined && text && !Number.isFinite(parse(text))) return say(tr('Isian ini harus angka.'), true);
      return save(isi => set(isi, path, !text ? undefined : d.num !== undefined ? parse(text) : text));
    }
    if (d.pajak !== undefined) return save(isi => set(isi, ['pajak', 'aktif'], t.checked));
    if (d.skema) return save(isi => {
      const p = isi.paket[i], k = d.skema;
      if (k === 'jaminan') { if (t.checked) p.jaminan = {}; else delete p.jaminan; return; }
      p.skema ??= {};
      if (t.checked) p.skema[k] = {}; else delete p.skema[k];
    });
    if (d.tek !== undefined) return save(isi => { const p = isi.paket[i]; p.teknologi = t.checked ? [...(p.teknologi || []), d.tek] : p.teknologi.filter(x => x !== d.tek); });
    if (d.pemasok !== undefined) return save(isi => { const s = isi.paket[i].skema.ppa; s.pemasok = t.checked ? [...(s.pemasok || []), d.pemasok] : s.pemasok.filter(x => x !== d.pemasok); });
    if (d.tanggung) return save(isi => { const p = isi.paket[i]; p.tanggung ??= {}; if (t.value) p.tanggung[d.tanggung] = t.value; else delete p.tanggung[d.tanggung]; });
  });
  view.addEventListener('click', e => {
    if (!here() || !D) return; const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.tab) { st.tab = b.dataset.tab; paint(); $('#k-body').scrollTop = 0; return; }
    if (b.dataset.hapus !== undefined) {
      const i = +b.dataset.hapus;
      return save(isi => { isi.paket.splice(i, 1); });
    }
    const k = b.dataset.k;
    if (k === 'tambah') return save(isi => {
      isi.paket ??= [];
      let n = isi.paket.length + 1; while (isi.paket.some(p => p.nama === tr('Paket {0}', n))) n++;
      isi.paket.push({nama: tr('Paket {0}', n), teknologi: [], skema: {}});
    });
    if (k === 'hitung') return app.run();
    if (k === 'ekspor') return saveAs({title: tr('Ekspor ke Excel'), kinds: 'excel', name: clean(`${S().name} - ${tr('Keuangan')}`) + '.xlsx', put: (path, overwrite) => api('keu_ekspor', {path, overwrite})});
    if (k === 'modal') return confirm(tr('Salin biaya modal'), tr('Tingkat diskonto teknologi dalam paket di skenario {0} akan diganti dengan biaya modal paketnya. Perubahan ini bisa diurungkan.', D.skenario), tr('Salin'),
      () => ask('keu_biaya_modal', {}, r => say(tr('Tingkat diskonto {0} teknologi diperbarui. Tekan Hitung untuk menghitung ulang.', r.jumlah))));
  });
  return {draw, resize: () => { if (here() && st.tab === 'kas') chart(); }};
}
