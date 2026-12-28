// Halaman laporan (F-05): menggambar blok yang disusun Python, lalu mengirim grafiknya untuk berkas Word.
import {$, esc, api, locale} from './dasar.js';
import {language, tr} from './bahasa.js';
import {draw, drawn, tableHtml, picture, png} from './gambar.js';

const id = new URLSearchParams(location.search).get('id'), {blocks, dec, footer, bahasa} = await api('report_page', {id});
await language(bahasa); locale.desimal = dec; document.title = tr('Laporan Divo');
const page = document.createElement('style');            // nomor halaman ada di aturan cetak, jadi kata "dari" disisipkan sesuai bahasa laporan
page.textContent = `@page{@bottom-right{content:counter(page) " ${tr('dari##halaman')} " counter(pages)}}`; document.head.append(page);
const box = $('#isi'), images = {};
const tab = t => t.rows.length ? `<h3>${esc(t.title)}</h3>${tableHtml(t).replace('class="tb"', `class="tb${t.cols.length > 8 ? ' p' : ''}"`)}` : '';
box.innerHTML = blocks.map((x, i) => {
  if (x.t === 'judul') return `<header><img src="logo.svg" alt="Divo"><span>Industrial Decarbonization Modeling Platform</span></header><h1 class="judul">${esc(x.text)}</h1><p class="kecil">${esc(x.sub.join(' | '))}</p>`;
  if (x.t === 'h1' || x.t === 'h2') return `<${x.t}>${esc(x.text)}</${x.t}>`;
  if (x.t === 'p' || x.t === 'kecil') return `<p class="${x.t}">${esc(x.text)}</p>`;
  if (x.t === 'tabel') return tab(x.table);
  return `<section class="blok"><h2>${esc(x.view.title)}${x.view.sub ? `, ${esc(x.view.sub)}` : ''}</h2>${drawn(x.view) ? `<div class="plot" data-g="${i}"></div>` : ''}${x.tables.map(tab).join('')}${x.notes.map(n => `<p class="kecil">${esc(n)}</p>`).join('')}</section>`;
}).join('') + `<p class="kecil" style="margin-top:20px">${esc(footer)}</p>`;
for (const el of box.querySelectorAll('[data-g]')) {
  const x = blocks[el.dataset.g]; draw(el, x.view, {kind: x.kind, height: x.height});
  const s = picture(el); if (s) images[el.dataset.g] = await png(s, 2.2);
}
await api('report_images', {id, images});
document.body.dataset.siap = '1';
