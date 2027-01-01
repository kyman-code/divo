// Hasil simulasi Monte Carlo di tab Sensitivitas (D4-3, D4-4): sebaran satu ukuran, emisi per tahun, dan
// seberapa sering tiap teknologi dipasang.
import {tr} from './bahasa.js';
import {esc, num} from './dasar.js';
import {histogram, band} from './gambar.js';

export function mcHtml(h, m, unit, noPerTon) {
  const p = h.persentil[m], n = h.tarikan.length, some = h.nilai[m].filter(v => v !== null).length;
  const tile = (label, v) => `<div class="angka"><span>${label}</span><b>${v === null ? '–' : num(v)}</b><p class="mute">${esc(unit)}</p></div>`;
  const warn = [h.gagal ? tr('{0} hitungan tidak berhasil dan tidak ikut dihitung.', h.gagal) : '', h.melanggar ? tr('{0} hitungan melanggar batas, jadi biayanya belum lengkap.', h.melanggar) : ''].filter(Boolean);
  const spread = !p ? `<p class="note">${esc(noPerTon)}</p>` : `<div class="angka-baris" id="u-angka">${tile('P10', p[0])}${tile('P50', p[1])}${tile('P90', p[2])}${tile(tr('Tanpa perubahan'), h.dasar[m])}</div>
    <p class="mute nt">${tr('P10: 1 dari 10 hitungan berada di bawah angka ini. P50 adalah nilai tengah. P90: 9 dari 10 di bawahnya.')}</p>
    <div class="plot" id="u-plot"></div>${some < n ? `<p class="mute nt">${tr('Ukuran ini hanya ada di {0} dari {1} hitungan, yaitu yang menghindari emisi dibanding acuan.', some, n)}</p>` : ''}`;
  const often = !h.teknologi ? '' : `<h3>${tr('Seberapa sering teknologi dipasang')}</h3><div class="tw"><table class="tb" id="u-teknologi"><thead><tr><th class="l">${tr('Teknologi')}</th><th>${tr('Hitungan')}</th><th>${tr('Persen')}</th><th>${tr('Tahun pertama (P50)')}</th><th>${tr('P10 sampai P90')}</th><th class="l">${tr('Tanpa perubahan')}</th></tr></thead><tbody>${h.teknologi.map(t =>
    `<tr><td class="l">${esc(t.nama)}</td><td>${num(t.kali)}</td><td>${num(100 * t.kali / n, 3)}</td><td>${t.tahun ? t.tahun[1] : '–'}</td><td>${t.tahun ? `${t.tahun[0]} – ${t.tahun[2]}` : '–'}</td><td class="l">${t.dasar ? tr('dipasang {0}', t.dasar) : tr('tidak')}</td></tr>`).join('')}</tbody></table></div>
    <p class="mute nt">${tr('Dipasang berarti dibangun baru atau dipasang sebagai retrofit di salah satu tahun. Tahun pertama dihitung dari hitungan yang memasangnya saja.')}</p>`;
  return `${warn.map(t => `<p class="note">${esc(t)}</p>`).join('')}${spread}<h3>${tr('Emisi per tahun')} (${esc(h.satuan.emisi)})</h3><div class="plot" id="u-band"></div>${often}
    <p class="mute nt">${tr('{0} hitungan, benih acak {1}. Angka ditarik saling bebas; hubungan antarangka, misalnya harga gas dan batu bara, belum dimodelkan.', h.n, h.benih)}</p>`;
}

export function mcCharts(el, h, m, name, unit) {
  const p = h.persentil[m], plot = el.querySelector('#u-plot'), years = el.querySelector('#u-band');
  if (plot && p) histogram(plot, {values: h.nilai[m], unit, title: name, base: h.dasar[m], marks: [['P10', p[0]], ['P50', p[1]], ['P90', p[2]]]});
  if (years) band(years, {years: h.tahun, lo: h.emisi_tahun.p10, mid: h.emisi_tahun.p50, hi: h.emisi_tahun.p90, base: h.emisi_tahun.dasar, unit: h.satuan.emisi});
}
