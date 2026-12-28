// Layar LCT (T3): mencari teknologi rendah karbon, membandingkan, menerapkan ke model, dan mengelola paket datanya.
import {tr} from './bahasa.js';
import {$, esc, cap, num, raw, ic, api, uploadLct, DEMO} from './dasar.js';

const has = v => v !== null && v !== undefined && v !== '';
const link = (url, text) => url ? `<a href="${esc(url)}" target="_blank" rel="noopener noreferrer">${text}</a>` : text;

export function setupLct({S, ui, opts, dlg, menu, say, fail, ask, open, saveAs, confirm}) {
  let D = null, R = null, tab = 'daftar', pick = '', project = '', F = null, ticket = 0;
  const ticks = new Set(), view = $('#view'); let jump = false;
  const name = (list, k) => (list.find(x => x[0] === k) || [k, k])[1];
  const row = k => D.rows.find(r => r.kunci === k);
  const after = fn => { setTimeout(fn); };                                   // sesudah dialognya tertutup, supaya F9 dan tombol pemberitahuannya langsung bisa dipakai
  const val = (n, u) => `${num(n, 4)}${u ? ' ' + esc(u) : ''}`;
  const range = x => has(x.rendah) && has(x.tinggi) ? `<small>${tr('{0} sampai {1}', num(x.rendah, 4), num(x.tinggi, 4))}</small>` : '';

  async function draw(fetchIt = true) {
    if (project !== S().id) { project = S().id; F = null; pick = ''; ticks.clear(); tab = 'daftar'; D = null; }
    if (fetchIt || !D) {
      const t = ++ticket;
      try { const got = await api('lct'); if (t !== ticket || ui.view !== 'lct') return; D = got; } catch (e) { return fail(e); }
      F ||= {industri: D.awal, proses: '', kategori: '', q: '', lengkap: false};
      for (const k of [...ticks]) if (!row(k)) ticks.delete(k);
      if (pick && !row(pick)) pick = '';
    }
    const T = [['daftar', tr('Daftar')], ['banding', ticks.size ? tr('Bandingkan ({0})', ticks.size) : tr('Bandingkan')], ['proyek', D.proyek.length ? tr('Dipakai di proyek ({0})', D.proyek.length) : tr('Dipakai di proyek')], ['paket', tr('Paket data')]];
    const baru = D.proyek.some(p => p.beda.length);
    view.innerHTML = `<div class="tabs sub" role="tablist">${T.map(([k, n]) => `<button role="tab" data-lt="${k}" aria-selected="${tab === k}"${k === 'proyek' && baru ? ' class="isi"' : ''}>${n}</button>`).join('')}</div><div id="lct"></div>`;
    ({daftar: list, banding: compare, proyek: used, paket: pack})[tab]();
  }

  // ---- Daftar dan rincian
  const shown = () => { const q = F.q.trim().toLowerCase(); return D.rows.filter(r => (!F.industri || r.industri.includes(F.industri) || r.industri.includes('utilitas umum')) && (!F.proses || r.proses === F.proses) && (!F.kategori || r.kategori === F.kategori) && (!F.lengkap || r.lengkap) && (!q || r.lain.toLowerCase().includes(q))); };
  function list() {
    const el = $('#lct'), all = [['', tr('Semua')]]; el.className = 'lct';
    const inside = F.industri ? D.rows.filter(r => r.industri.includes(F.industri) || r.industri.includes('utilitas umum')) : D.rows, P = D.proses.filter(([k]) => inside.some(r => r.proses === k));
    if (F.proses && !P.some(p => p[0] === F.proses)) F.proses = '';
    el.innerHTML = `<div class="ctl"><label><span>${tr('Industri')}</span><select data-lf="industri">${opts([...all, ...D.industri], F.industri)}</select></label><label><span>${tr('Proses')}</span><select data-lf="proses">${opts([...all, ...P], F.proses)}</select></label><label><span>${tr('Kategori')}</span><select data-lf="kategori">${opts([...all, ...D.kategori], F.kategori)}</select></label><input type="search" id="lct-q" placeholder="${tr('Cari teknologi')}" aria-label="${tr('Cari teknologi')}" value="${esc(F.q)}"><label><input type="checkbox" id="lct-l"${F.lengkap ? ' checked' : ''}>${tr('Hanya yang lengkap')}</label><button class="r" data-la="baru">${ic('tambah')}${tr('Tambah LCT sendiri…')}</button></div><div class="belah"><div class="scroll" id="lct-t"></div><aside id="lct-r" class="scroll" aria-live="polite"></aside></div>`;
    rows(); detail(); if (jump) { jump = false; view.querySelector('.lc tr.on')?.scrollIntoView({block: 'center'}); }
  }
  function rows() {
    const L = shown(), el = $('#lct-t'); if (!el) return; const y = el.scrollTop;
    const kin = r => r.kinerja.map(([n, u, p]) => `${num(n, 3)} ${esc(u)}${p ? ` <small>${esc(p)}</small>` : ''}`).join('<br>') || `<span class="mute">–</span>`;
    el.innerHTML = L.length ? `<table class="list lc" role="grid" aria-label="${tr('Teknologi rendah karbon')}"><thead><tr><th></th><th>${tr('Teknologi')}</th><th>${tr('Proses')}</th><th>${tr('Investasi')}</th><th>${tr('Penghematan atau kinerja')}</th></tr></thead>` + D.kategori.map(([k, n]) => { const G = L.filter(r => r.kategori === k); return G.length ? `<tbody><tr class="g"><td colspan="5">${esc(n)} <small>${G.length}</small></td></tr>${G.map(r => `<tr data-lk="${esc(r.kunci)}"${r.kunci === pick ? ' class="on"' : ''}><td><input type="checkbox" data-lx="${esc(r.kunci)}"${ticks.has(r.kunci) ? ' checked' : ''} aria-label="${tr('Bandingkan {0}', esc(r.nama))}"></td><td><button class="link" data-lp="${esc(r.kunci)}">${esc(r.nama)}</button>${r.dipakai ? ` <small class="ok">${tr('dipakai')}</small>` : ''}${r.milik === 'tambahan' ? ` <small class="tb-l">${tr('tambahan Anda')}</small>` : ''}${r.tanda ? ` <small class="salah">${tr('periksa')}</small>` : ''}</td><td>${esc(name(D.proses, r.proses))}</td><td class="num">${r.investasi ? val(...r.investasi) : `<span class="mute">${tr('tanpa harga')}</span>`}</td><td class="num">${kin(r)}</td></tr>`).join('')}</tbody>` : ''; }).join('') + '</table>' : `<p class="empty">${tr('Tidak ada teknologi yang cocok dengan saringan ini.')} <button data-la="bersih">${tr('Hapus saringan')}</button></p>`;
    el.scrollTop = y;
  }
  async function detail() {
    const el = $('#lct-r'); if (!el) return;
    if (!pick) { R = null; el.innerHTML = `<div class="pad mute"><p>${tr('Pilih satu teknologi untuk melihat angka dan sumbernya. Centang beberapa untuk membandingkannya.')}</p><p>${tr('Angka di daftar ini masih dalam satuan dan mata uang aslinya. Divo mengubahnya saat diterapkan ke model.')}</p></div>`; return; }
    const k = pick; try { const got = await api('lct_rinci', {kunci: k}); if (k !== pick || !$('#lct-r')) return; R = got; } catch (e) { return fail(e); }
    const src = [], ref = x => { const s = JSON.stringify([x.sumber, x.tautan, x.tautan2, x.lisensi, x.buka]); if (!src.includes(s)) src.push(s); return src.indexOf(s) + 1; };
    const A = R.angka.map(x => `<tr><td>${esc(x.jenis)}${x.peran ? ` ${esc(x.peran)}` : ''}</td><td class="num">${val(x.nilai, x.satuan)}${x.per ? `<small>${tr('per daya masukan')}</small>` : ''}${range(x)}</td><td>[${ref(x)}] ${esc(x.hal)}${x.turunan ? `<small>${esc(cap(x.turunan))}</small>` : ''}</td></tr>`).join('');
    const cek = [...new Set(R.angka.map(x => x.cek).filter(Boolean))];
    el.innerHTML = `<div class="pad"><h2>${esc(R.nama)}</h2><div class="acts"><button class="pokok" data-la="terap">${tr('Terapkan ke model…')}</button><button data-la="centang">${ticks.has(k) ? tr('Batal bandingkan') : tr('Bandingkan')}</button><button data-la="lain" aria-label="${tr('Tindakan lain')}" title="${tr('Tindakan lain')}">⋯</button></div>
      ${R.masalah.length ? `<ul class="salah lebar">${R.masalah.map(m => `<li>${esc(m)}</li>`).join('')}</ul>` : ''}${R.catatan ? `<p>${esc(R.catatan)}</p>` : ''}
      <table class="fakta"><tbody>${R.fakta.map(([a, b]) => `<tr><th scope="row">${esc(a)}</th><td>${esc(b)}</td></tr>`).join('')}</tbody></table>
      <h3>${tr('Angka')}</h3><table class="list angka"><tbody>${A}</tbody></table>
      <h3>${tr('Sumber')}</h3><ol class="sumber">${src.map(s => { const [a, u, u2, l, b] = JSON.parse(s); return `<li>${link(u, esc(a))}${u2 ? `. ${link(u2, tr('Buka tabel angkanya'))}` : ''}<small>${[l && tr('Lisensi: {0}', esc(l)), b && tr('Tautan terakhir dibuka {0}', esc(b))].filter(Boolean).join('. ')}</small></li>`; }).join('')}</ol>
      ${cek.length ? `<p class="mute">${tr('Setiap angka dicocokkan dengan halaman sumbernya pada {0}.', esc(cek.join(', ')))}</p>` : ''}</div>`;
    el.scrollTop = 0;
  }
  const choose_ = k => { pick = k; view.querySelectorAll('.lc tr[data-lk]').forEach(r => r.classList.toggle('on', r.dataset.lk === k)); return detail(); };     // tanpa menggambar ulang, supaya klik ganda dan fokus tetap jalan

  // ---- Bandingkan
  async function compare() {
    const el = $('#lct'); el.className = 'scroll pad'; const K = [...ticks];
    if (K.length < 2) { el.innerHTML = `<p class="empty">${tr('Centang dua sampai enam teknologi di tab Daftar untuk membandingkannya di sini.')}</p>`; return; }
    let B; try { B = await api('lct_banding', {kunci: K}); } catch (e) { return fail(e); } if (tab !== 'banding' || ui.view !== 'lct') return;
    const cell = v => !has(v) ? '<td class="mute">–</td>' : typeof v === 'object' ? `<td class="num">${num(v.nilai, 4)}${range(v)}</td>` : `<td class="l">${esc(v)}</td>`;
    el.innerHTML = `<p class="nt mute">${tr('Harga sudah diubah ke {0} tahun {1}, tanpa faktor lokasi. Angka aslinya ada di rincian setiap teknologi.', esc(B.uang), B.tahun)}</p><div class="tw"><table class="tb banding"><thead><tr><th class="l">${tr('Data')}</th>${B.kolom.map(k => `<th class="l"><span>${esc(k.nama)}</span><button class="link" data-lo="${esc(k.kunci)}">${tr('Keluarkan')}</button></th>`).join('')}</tr></thead><tbody>${B.baris.map(r => `<tr><td class="l">${esc(r.nama)}${r.satuan ? ` <small class="mute">${esc(r.satuan)}</small>` : ''}</td>${r.v.map(cell).join('')}</tr>`).join('')}<tr><td></td>${B.kolom.map(k => `<td class="l"><button data-lt2="${esc(k.kunci)}">${tr('Terapkan ke model…')}</button></td>`).join('')}</tr></tbody></table></div>`;
  }

  // ---- Dipakai di proyek
  function used() {
    const el = $('#lct'); el.className = 'scroll pad';
    if (!D.proyek.length) { el.innerHTML = `<p class="empty">${tr('Belum ada LCT di proyek ini. Pilih teknologi di tab Daftar, lalu tekan Terapkan ke model.')}</p>`; return; }
    const v = x => x ? val(...x) : tr('tidak ada');
    el.innerHTML = `<table class="list"><thead><tr><th>${tr('Teknologi di proyek')}</th><th>${tr('Berasal dari')}</th><th>${tr('Versi data')}</th><th>${tr('Diterapkan')}</th><th>${tr('Dibanding paket sekarang')}</th></tr></thead><tbody>${D.proyek.map(p => `<tr><td><button class="link" data-ln="${esc(p.kunci)}">${esc(p.teknologi)}</button></td><td>${esc(p.lct)}</td><td>${p.milik === 'tambahan' ? tr('tambahan Anda') : esc(p.versi)}</td><td>${esc(p.waktu.slice(0, 16).replace('T', ' '))}</td><td>${!p.ada ? tr('Tidak ada lagi di paket') : !p.beda.length ? tr('Sama') : `<b>${tr('{0} angka berbeda', p.beda.length)}</b><ul class="beda">${p.beda.map(b => `<li>${esc(b.apa)}: ${v(b.lama)} → ${v(b.baru)}</li>`).join('')}</ul>`}</td></tr>`).join('')}</tbody></table><p class="mute lebar">${tr('Angka di proyek tidak pernah berubah sendiri saat paket data diperbarui. Untuk memakai angka yang baru, terapkan LCT itu sekali lagi, lalu hapus teknologi yang lama.')}</p>`;
  }

  // ---- Paket data dan tambahan
  function pack() {
    const el = $('#lct'), p = D.paket; el.className = 'scroll pad';
    el.innerHTML = `${p.pesan.map(m => `<p class="salah">${esc(m)}</p>`).join('')}<h3>${tr('Paket data LCT versi {0}', esc(p.versi))}</h3><p>${tr('{0} teknologi, {1} di antaranya lengkap. {2} angka, semuanya bersumber. Tanggal {3}.', p.jumlah, p.lengkap, p.angka, esc(p.tanggal))} ${p.bawaan ? tr('Ini paket bawaan aplikasi.') : tr('Paket ini dipasang dari berkas. Bawaan aplikasi versi {0}.', esc(p.versi_bawaan))}</p>
      ${DEMO ? '' : `<div class="acts"><button data-la="pasang">${ic('impor')}${tr('Pasang paket dari berkas…')}</button>${p.bawaan ? '' : `<button data-la="lepas">${tr('Kembali ke paket bawaan')}</button>`}</div>`}
      <h3>${tr('Tambahan Anda')}</h3><p>${p.tambahan ? tr('{0} teknologi. Memasang paket baru tidak mengubah tambahan Anda.', p.tambahan) : tr('Belum ada. Tambahkan lewat formulir, atau banyak sekaligus lewat Excel.')}${p.folder ? ` <span class="mute">${tr('Disimpan di {0}.', esc(p.folder))}</span>` : ''}</p>
      <div class="acts"><button data-la="baru">${ic('tambah')}${tr('Tambah LCT sendiri…')}</button>${DEMO ? '' : `<button data-la="contoh">${tr('Buat contoh isian Excel…')}</button><button data-la="pasang">${ic('impor')}${tr('Impor dari Excel…')}</button><button data-la="ekspor"${p.tambahan ? '' : ' disabled'}>${ic('ekspor')}${tr('Ekspor untuk diusulkan…')}</button>`}</div>
      <h3>${tr('Sumber paket ini')}</h3><table class="list"><thead><tr><th>${tr('Sumber')}</th><th>${tr('Wilayah')}</th><th>${tr('Angka')}</th><th>${tr('Lisensi')}</th><th>${tr('Tautan terakhir dibuka')}</th></tr></thead><tbody>${p.sumber.map(s => `<tr><td>${link(s.tautan, esc(s.judul))}</td><td>${esc(s.wilayah)}</td><td class="num">${s.jumlah || ''}</td><td>${esc(s.lisensi)}</td><td>${esc(s.dibuka) || `<span class="mute">${tr('situsnya menolak pemeriksaan otomatis')}</span>`}</td></tr>`).join('')}</tbody></table>`;
  }
  function file() {
    const i = document.createElement('input'); i.type = 'file'; i.accept = '.json,.xlsx';
    i.onchange = async () => { const f = i.files[0]; if (!f) return; try {
      const g = await uploadLct(f), L = (n, xs) => xs.length ? `<p><b>${n}</b> ${esc(xs.slice(0, 12).join('; '))}${xs.length > 12 ? tr(', dan {0} lainnya', xs.length - 12) : ''}</p>` : '';
      const n = g.tambah.length + g.ubah.length;
      dlg({title: g.jenis === 'paket' ? tr('Pasang paket versi {0}?', g.versi) : tr('Impor tambahan'), label: g.jenis === 'paket' ? tr('Pasang') : tr('Impor'), body: `${g.jenis === 'paket' ? `<p>${tr('Berisi {0} teknologi, tanggal {1}. Menggantikan versi {2}. Proyek dan tambahan Anda tidak berubah.', g.jumlah, esc(g.tanggal), esc(g.lama))}</p>` : `<p>${tr('{0} teknologi siap diimpor.', n)}</p>`}${L(tr('Baru:'), g.tambah)}${L(tr('Angkanya berubah:'), g.ubah)}${L(tr('Tidak ada lagi:'), g.hilang || [])}${g.salah.length ? `<p class="salah">${g.jenis === 'paket' ? tr('Ada angka yang tidak bisa dihitung:') : tr('Ditolak dan tidak ikut diimpor:')}</p><ul>${g.salah.slice(0, 20).map(x => `<li>${esc(x)}</li>`).join('')}</ul>` : ''}`,
        ok: g.jenis === 'paket' || n ? async () => { await ask('lct_pasang'); after(() => say(g.jenis === 'paket' ? tr('Paket versi {0} terpasang.', g.versi) : tr('{0} teknologi diimpor.', n))); } : null});
    } catch (e) { fail(e); } };
    i.click();
  }

  // ---- Terapkan ke model: isian di kiri, pratinjau di kanan
  async function apply(k) {
    let G; try { G = await api('lct_formulir', {kunci: k}); } catch (e) { return fail(e); }
    if (G.kosong) return dlg({title: G.nama, body: `<p>${esc(G.kosong)}</p>`});
    let t = 0, slow, shape = '';
    const fields = () => G.isian.map((f, i) => `<label for="lf-${i}">${esc(f.label)}</label>${f.jenis === 'pilih' ? `<select id="lf-${i}" name="${esc(f.id)}">${f.opsi.map(([a, b]) => `<option value="${esc(a)}"${a === f.nilai ? ' selected' : ''}>${esc(b)}</option>`).join('')}</select>` : `<span class="two"><input type="text" id="lf-${i}" name="${esc(f.id)}" value="${esc(f.nilai)}" placeholder="${esc(f.contoh)}" autocomplete="off">${f.satuan ? `<span class="mute">${esc(f.satuan)}</span>` : ''}</span>`}${f.ket ? `<small>${esc(f.ket)}</small>` : ''}`).join('');
    const sig = () => JSON.stringify(G.isian.map(f => [f.id, f.label, f.opsi, f.ket]));
    dlg({title: tr('Terapkan ke model: {0}', G.nama), wide: true, label: tr('Terapkan'), body: '<div class="terap"><div class="fm"></div><div class="prat" aria-live="polite"></div></div>',
      ok: async v => { const d = await ask('lct_terapkan', {kunci: k, isi: v}); after(() => say(tr("'{0}' ditambahkan ke model.", d.teknologi), false, [tr('Buka datanya'), () => open(d.kunci)])); },
      ready: (f, val) => {
        $('#dlg').classList.add('xw'); const L = f.querySelector('.fm'), P = f.querySelector('.prat');
        const put = () => { if (sig() !== shape) { const id = document.activeElement?.name; shape = sig(); L.innerHTML = fields(); if (id) [...L.querySelectorAll('[name]')].find(x => x.name === id)?.focus(); } P.innerHTML = G.galat ? `<p class="salah">${esc(G.galat)}</p>` : preview(G.pratinjau); };
        const again = async () => { const n = ++t; try { const g = await api('lct_formulir', {kunci: k, isi: val()}); if (n !== t || !f.isConnected) return; G = g; put(); } catch (e) { if (n === t) P.innerHTML = `<p class="salah">${esc(e.message)}</p>`; } };
        L.addEventListener('change', e => { if (e.target.tagName === 'SELECT') { clearTimeout(slow); again(); } });
        L.addEventListener('input', e => { if (e.target.tagName === 'INPUT') { clearTimeout(slow); slow = setTimeout(again, 350); } });
        put();
      }});
  }
  function preview(p) {
    const now = r => !has(r.nilai) ? '–' : `${has(r.sebelum) ? `${num(r.sebelum, 4)} → ` : ''}<b>${num(r.nilai, 4)}</b> ${esc(r.satuan)}`;
    return `${p.masalah.length ? `<ul class="salah">${p.masalah.map(m => `<li>${esc(m.text)}</li>`).join('')}</ul>` : ''}${p.pesan.length ? `<h3>${tr('Catatan')}</h3><ul>${p.pesan.map(m => `<li>${esc(m)}</li>`).join('')}</ul>` : ''}<h3>${tr('Angka yang disalin')}</h3><table class="list"><thead><tr><th>${tr('Data')}</th><th>${tr('Di sumber')}</th><th>${tr('Di proyek, {0}', p.tahun)}</th></tr></thead><tbody>${p.baris.map(r => `<tr><td>${esc(cap(r.apa))}${String(r.letak).toLowerCase() === String(r.apa).toLowerCase() ? '' : `<small>${esc(r.letak)}</small>`}</td><td>${val(r.asli, r.satuan_asli)}${range(r)}<small title="${esc(r.sumber)}">${esc(r.sumber)}${r.hal ? ', ' + esc(r.hal) : ''}</small></td><td>${now(r)}${r.rumus ? `<small class="rm">${esc(r.rumus)}</small>` : ''}</td></tr>`).join('')}</tbody></table>
      ${p.asumsi.length ? `<h3>${tr('Asumsi yang dipakai')}</h3><table class="list"><tbody>${p.asumsi.map(a => `<tr><td>${esc(a.nama)}<small>${esc(a.sumber)}</small></td><td class="num">${val(a.nilai, a.satuan)}</td><td>${a.baru ? tr('baru') : tr('sudah ada')}</td></tr>`).join('')}</tbody></table>` : ''}
      <h3>${tr('Yang dibuat di proyek')}</h3><ul>${p.dibuat.map(([k, n]) => `<li>${esc(cap(k))}: ${esc(n)}${p.uang.filter(u => u.kode === n).map(u => ` (${tr('1 {0} = {1} {2}', esc(u.kode), num(u.kurs, 5), esc(u.utama))})`).join('')}</li>`).join('')}</ul>`;
  }

  // ---- Tambahan sendiri lewat formulir (T3-7)
  function form(v, k = '') {
    const O = D.pilihan, X = v || {kategori: 'efisiensi energi', industri: F.industri ? [F.industri] : ['utilitas umum'], proses: F.proses || 'boiler dan uap', pasang: 'retrofit', dasar: F.industri === 'baja' ? 'baja' : 'semen', hasil: 'panas', uang: 'USD', tahun_harga: S().years.base, kepercayaan: 'rendah', angka: [{jenis: 'investasi', satuan: 'USD/(t/tahun)'}, {jenis: 'hemat', peran: 'bahan bakar', satuan: 'GJ/t'}, {jenis: 'umur', satuan: 'tahun'}]};
    const tx = (l, n, val = '', a = '') => `<label for="la-${n}">${l}</label><input type="text" id="la-${n}" name="${n}" value="${esc(val ?? '')}" autocomplete="off" ${a}>`, sl = (l, n, L, val) => `<label for="la-${n}" data-w="${n}">${l}</label><select id="la-${n}" name="${n}" data-w="${n}">${opts(L.some(x => x[0] === val) || !val ? L : [...L, [val, val]], val)}</select>`;
    const dec = raw;
    const line = x => `<tr><td><select data-n="jenis" aria-label="${tr('Data')}">${opts(O.jenis, x.jenis || 'investasi')}</select></td><td><select data-n="peran" aria-label="${tr('Energi atau bahan')}">${opts([['', '–'], ...O.peran], x.peran || '')}</select></td>${['nilai', 'rendah', 'tinggi'].map(n => `<td><input type="text" data-n="${n}" value="${esc(dec(x[n]))}" size="7" aria-label="${{nilai: tr('Nilai'), rendah: tr('Rendah'), tinggi: tr('Tinggi')}[n]}"></td>`).join('')}<td><input type="text" data-n="satuan" list="la-sat" value="${esc(x.satuan || '')}" size="13" aria-label="${tr('Satuan')}"></td><td><input type="text" data-n="sumber" value="${esc(x.sumber || '')}" size="22" aria-label="${tr('Sumber')}"></td><td><input type="text" data-n="hal" value="${esc(x.hal || '')}" size="9" aria-label="${tr('Halaman')}"></td><td><input type="text" data-n="tautan" value="${esc(x.tautan || '')}" size="16" aria-label="${tr('Tautan')}"></td><td><button type="button" class="f" data-hapus aria-label="${tr('Hapus baris')}" title="${tr('Hapus baris')}">${ic('hapus')}</button></td></tr>`;
    dlg({title: k ? tr('Ubah LCT sendiri') : tr('Tambah LCT sendiri'), wide: true, label: tr('Simpan'), body: `<div class="ex"><div class="fm">${tx(tr('Nama'), 'nama', X.nama)}${tx(tr('Nama Inggris'), 'nama_en', X.nama_en, `placeholder="${tr('boleh kosong')}"`)}${sl(tr('Kategori'), 'kategori', D.kategori, X.kategori)}${sl(tr('Industri'), 'industri', D.industri, X.industri[0])}${sl(tr('Proses'), 'proses', D.proses, X.proses)}${tx(tr('Wilayah harga'), 'wilayah', X.wilayah)}</div><div class="fm">${sl(tr('Cara pasang'), 'pasang', D.pasang, X.pasang)}${sl(tr('Angka per ton'), 'dasar', O.dasar.filter(x => x[0] !== 'CO2'), X.dasar)}${sl(tr('Menghasilkan'), 'hasil', O.hasil, X.hasil)}${tx(tr('Mata uang'), 'uang', X.uang, 'maxlength="3"')}${tx(tr('Tahun harga'), 'tahun_harga', X.tahun_harga)}${sl(tr('Kepercayaan'), 'kepercayaan', O.yakin, X.kepercayaan)}${tx(tr('Catatan'), 'catatan', X.catatan)}</div></div>
      <h3>${tr('Angka')}</h3><datalist id="la-sat"></datalist><div class="tw"><table class="isian"><thead><tr>${[tr('Data'), tr('Energi atau bahan'), tr('Nilai'), tr('Rendah'), tr('Tinggi'), tr('Satuan'), tr('Sumber'), tr('Halaman'), tr('Tautan'), ''].map(x => `<th class="l">${x}</th>`).join('')}</tr></thead><tbody>${X.angka.map(line).join('')}</tbody></table></div><div class="acts"><button type="button" data-tambah>${ic('tambah')}${tr('Tambah baris')}</button></div><p class="mute">${tr('Setiap angka harus punya sumber. Rendah dan tinggi boleh kosong.')}</p>`,
      ready: f => {
        $('#dlg').classList.add('xw'); const B = f.querySelector('.isian tbody'), sync = () => { const p = f.elements.pasang.value, on = {dasar: p === 'retrofit', hasil: p === 'pengganti' || p === 'tambahan'}; f.querySelectorAll('[data-w]').forEach(x => { if (x.dataset.w in on) x.hidden = !on[x.dataset.w]; }); };
        const role = r => { const j = r.querySelector('[data-n=jenis]').value, p = r.querySelector('[data-n=peran]'); p.disabled = !['hemat', 'pakai', 'efisiensi'].includes(j); if (p.disabled) p.value = ''; };
        B.querySelectorAll('tr').forEach(role); sync();
        f.addEventListener('change', e => { if (e.target.name === 'pasang') sync(); if (e.target.dataset.n === 'jenis') { const r = e.target.closest('tr'), u = r.querySelector('[data-n=satuan]'); role(r); u.value = O.satuan[e.target.value]?.[0] ?? ''; } });
        f.addEventListener('focusin', e => { if (e.target.dataset.n === 'satuan') f.querySelector('#la-sat').innerHTML = (O.satuan[e.target.closest('tr').querySelector('[data-n=jenis]').value] || []).map(x => `<option value="${esc(x)}">`).join(''); });
        f.addEventListener('click', e => { if (e.target.closest('[data-hapus]')) e.target.closest('tr').remove(); if (e.target.closest('[data-tambah]')) { B.insertAdjacentHTML('beforeend', line({jenis: 'hemat', peran: 'listrik', satuan: 'kWh/t', sumber: [...B.querySelectorAll('[data-n=sumber]')].at(-1)?.value})); B.lastElementChild.querySelector('select').focus(); } });
      },
      ok: async (v, f) => { const isi = {...v, tempat: v.dasar === X.dasar ? X.tempat || '' : '', industri: [v.industri], angka: [...f.querySelectorAll('.isian tbody tr')].map(r => Object.fromEntries([...r.querySelectorAll('[data-n]')].map(x => [x.dataset.n, x.value])))}; await ask('lct_simpan', {isi, kunci: k}, d => { pick = d.kunci; tab = 'daftar'; F = {industri: '', proses: '', kategori: '', q: '', lengkap: false}; }); }});
  }

  // ---- Tindakan
  const again = () => draw(false);
  const act = {
    terap: () => apply(pick), baru: () => form(), pasang: file, bersih: () => { Object.assign(F, {industri: '', proses: '', kategori: '', q: '', lengkap: false}); list(); },
    centang: () => { ticks.has(pick) ? ticks.delete(pick) : ticks.size < 6 ? ticks.add(pick) : say(tr('Paling banyak enam teknologi sekaligus.'), true); again(); },
    lain: b => { const r = b.getBoundingClientRect(), k = pick, own = R?.milik === 'tambahan'; menu([[tr('Salin sebagai LCT sendiri…'), () => form(R.salinan)], ...(own ? [[tr('Ubah…'), () => form(R.isian, k)], [tr('Hapus'), () => confirm(tr('Hapus LCT ini?'), tr("'{0}' dihapus dari tambahan Anda. Proyek yang sudah memakainya tidak berubah.", R.nama), tr('Hapus'), () => ask('lct_hapus', {kunci: k}))]] : [])], r.left, r.bottom); },
    lepas: () => confirm(tr('Kembali ke paket bawaan?'), tr('Paket dari berkas dilepas. Proyek dan tambahan Anda tidak berubah.'), tr('Lepas'), () => ask('lct_lepas')),
    contoh: () => saveAs({title: tr('Contoh isian Excel'), name: tr('Isian LCT') + '.xlsx', kinds: 'excel', put: (path, overwrite) => api('lct_excel', {path, overwrite, contoh: true})}),
    ekspor: () => saveAs({title: tr('Ekspor untuk diusulkan'), name: tr('Usulan LCT') + '.xlsx', kinds: 'excel', put: (path, overwrite) => api('lct_excel', {path, overwrite})}),
  };
  const on = (t, fn) => view.addEventListener(t, e => { if (ui.view === 'lct' && D) fn(e); });
  on('click', e => { const g = a => e.target.closest(`[data-${a}]`)?.dataset[a];
    if (g('lt')) { tab = g('lt'); return again(); } const b = e.target.closest('[data-la]'); if (b) return act[b.dataset.la]?.(b);
    if (g('lt2')) return apply(g('lt2')); if (g('ln')) return open(g('ln')); if (g('lo')) { ticks.delete(g('lo')); return again(); }
    if (e.target.dataset.lx) { const k = e.target.dataset.lx; if (e.target.checked && ticks.size >= 6) { e.target.checked = false; return say(tr('Paling banyak enam teknologi sekaligus.'), true); } e.target.checked ? ticks.add(k) : ticks.delete(k); const T = view.querySelector('[data-lt=banding]'); T.textContent = ticks.size ? tr('Bandingkan ({0})', ticks.size) : tr('Bandingkan'); if (k === pick) detail(); return; }
    if (g('lk')) choose_(g('lk')); });
  on('dblclick', e => { const k = e.target.closest('[data-lk]')?.dataset.lk; if (k && !e.target.closest('input')) apply(k); });
  on('change', e => { const k = e.target.dataset.lf; if (k) { F[k] = e.target.value; list(); view.querySelector(`[data-lf=${k}]`)?.focus(); } if (e.target.id === 'lct-l') { F.lengkap = e.target.checked; rows(); } });
  on('input', e => { if (e.target.id === 'lct-q') { F.q = e.target.value; rows(); } });
  // Dibuka dari alat di gambar pabrik: langsung ke rinciannya, tanpa saringan yang bisa menyembunyikannya
  const showOne = k => { project = S().id; tab = 'daftar'; pick = k; F = {industri: '', proses: '', kategori: '', q: '', lengkap: false}; jump = true; };
  return {draw, open: showOne, reset: () => { project = ''; }};
}
