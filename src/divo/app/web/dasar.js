// Pembantu bersama: elemen, angka, ikon, dan panggilan ke server lokal.
import {tr} from './bahasa.js';
export const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
export const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
export const cap = s => s ? s[0].toUpperCase() + s.slice(1) : s;

// ---- Angka: tampilan mengikuti tanda desimal yang dipilih pengguna
export const locale = {desimal: ','};
const fmt = {};
export function num(v, sig = 5, min = 0) {
  if (typeof v !== 'number' || !Number.isFinite(v)) return v === null || v === undefined ? '' : String(v);
  const a = Math.abs(v), dec = a === 0 ? 0 : Math.min(8, Math.max(0, sig - 1 - Math.floor(Math.log10(a)))), key = locale.desimal + Math.max(dec, min) + '|' + min;
  fmt[key] ||= new Intl.NumberFormat(locale.desimal === ',' ? 'id-ID' : 'en-US', {maximumFractionDigits: Math.max(dec, min), minimumFractionDigits: min});
  return fmt[key].format(v === 0 ? 0 : v);
}
// Bentuk yang diketik ulang atau disalin: tanpa pemisah ribuan, angka penuh
export const raw = v => typeof v === 'number' ? String(v).replace('.', locale.desimal) : String(v ?? '');

// ---- Server lokal
const kunci = document.body.dataset.kunci;
export const DEMO = !!document.body.dataset.demo;
const demo = DEMO ? (await import('./demo.js')).connect(document.body.dataset.versi) : null;
let chain = Promise.resolve();
export class ApiError extends Error { constructor(data, status) { super(data.error || tr('Gagal.')); this.data = data; this.status = status; } }
async function send(name, body, headers) {
  if (demo) { const a = await demo(name, body); if (a.status !== 200) throw new ApiError(a.data, a.status); return a.data; }
  let r;
  try { r = await fetch('/api/' + name, {method: 'POST', body, headers: {'X-Divo': kunci, ...headers}}); }
  catch { throw new ApiError({error: tr('Divo tidak menjawab. Aplikasinya mungkin sudah tertutup.'), putus: true}, 0); }
  const d = await r.json();
  if (!r.ok) throw new ApiError(d, r.status);
  return d;
}
// Perintah dijalankan berurutan, supaya ketikan cepat tidak saling mendahului
export const api = (name, args = {}) => {
  const go = () => send(name, JSON.stringify(args), {'Content-Type': 'application/json'});
  if (['ping', 'cancel', 'dialog', 'report'].includes(name)) return go();
  const p = chain.then(go);
  chain = p.catch(() => {});
  return p;
};
export const upload = file => send('import', file, {'X-Nama': encodeURIComponent(file.name)});
export const uploadLct = file => send('lct_upload', file, {'X-Nama': encodeURIComponent(file.name)});
export const uploadAlat = file => send('alat_upload', file, {'X-Nama': encodeURIComponent(file.name)});
export const bye = () => demo || navigator.sendBeacon('/tutup', kunci);

// ---- Ikon buatan sendiri
const K = 'stroke="var(--il)"';
const I = {
  baru: `<path d="M3.5 1.5h6l3 3v10h-9z" fill="var(--if)" ${K}/><path d="M9.5 1.5v3h3" fill="none" ${K}/>`,
  buka: `<path d="M1.5 13.5v-10h4l1.5 1.5h6v2" fill="var(--ik-emas)" stroke="var(--ik-emas-t)"/><path d="M1.5 13.5l2-6.5h11.5l-2 6.5z" fill="var(--ik-kuning)" stroke="var(--ik-emas-t)"/>`,
  simpan: `<path d="M1.5 1.5h11l2 2v11h-13z" fill="var(--ik-biru)" stroke="var(--ik-biru-t)"/><path d="M4 2h7v4.500h-7zM4 9h8v5h-8z" fill="var(--ik-putih)"/><path d="M8.5 2.5h1.500v3h-1.500z" fill="var(--ik-biru-t)"/>`,
  urung: `<path d="M5.5 3L2 6.500 5.500 10M2.500 6.500h7a3.500 3.500 0 0 1 0 7H6" fill="none" stroke="var(--sel)" stroke-width="1.800"/>`,
  ulang: `<path d="M10.5 3L14 6.500 10.500 10M13.500 6.500h-7a3.500 3.500 0 0 0 0 7H10" fill="none" stroke="var(--sel)" stroke-width="1.800"/>`,
  impor: `<path d="M6.5 2.500h8v11h-8zM6.500 6h8M6.500 9.500h8M10.500 2.500v11" fill="var(--if)" stroke="var(--ik-hijau)"/><path d="M.5 8h5M3.500 5.500L6 8 3.500 10.500" fill="none" stroke="var(--ik-panah)" stroke-width="1.800"/>`,
  ekspor: `<path d="M1.5 2.500h8v11h-8zM1.500 6h8M1.500 9.500h8M5.500 2.500v11" fill="var(--if)" stroke="var(--ik-hijau)"/><path d="M9 8h5.500M12.500 5.500L15 8l-2.500 2.500" fill="none" stroke="var(--ik-panah)" stroke-width="1.800"/>`,
  rapi: `<path d="M1.5 1.500h5v4h-5zM9.500 1.500h5v4h-5zM1.500 10.500h5v4h-5zM9.500 10.500h5v4h-5z" fill="var(--if)" ${K}/><path d="M6.500 3.500h3M6.500 12.500h3M4 5.500v5M12 5.500v5" stroke="var(--ik-panah)" stroke-width="1.500"/>`,
  gambar: `<path d="M1.500 2.500h13v11h-13z" fill="var(--if)" ${K}/><path d="M2 12.500l4-5 3 3.500 2-2 3 3.500z" fill="var(--ik-hijau-m)"/><path d="M10 4.500h2.500v2.500h-2.500z" fill="var(--ik-kuning-k)"/>`,
  hitung: `<path d="M3.5 1.500l10 6.500-10 6.500z" fill="var(--ik-hijau-m)" stroke="var(--ik-hijau-t)"/>`,
  henti: `<path d="M3 3h10v10H3z" fill="var(--ik-merah)" stroke="var(--ik-merah-t)"/>`,
  tambah: `<path d="M8 2.500v11M2.500 8h11" stroke="var(--ik-hijau)" stroke-width="2.200" fill="none"/>`,
  hapus: `<path d="M3.5 3.500l9 9M12.500 3.500l-9 9" stroke="var(--ik-merah-s)" stroke-width="2.200" fill="none"/>`,
  nama: `<path d="M2 14l1-4 8-8 3 3-8 8z" fill="var(--ik-kuning)" stroke="var(--ik-emas-t)"/>`,
  salin: `<path d="M2.5 2.500h7v9h-7z" fill="var(--if)" ${K}/><path d="M6.500 5.500h7v9h-7z" fill="var(--if)" ${K}/>`,
  naik: `<path d="M8 3v11M3.500 7.500L8 3l4.500 4.500" fill="none" ${K} stroke-width="1.700"/>`,
  turun: `<path d="M8 13V2M3.500 8.500L8 13l4.500-4.500" fill="none" ${K} stroke-width="1.700"/>`,
  cari: `<circle cx="6.500" cy="6.500" r="4.500" fill="var(--if)" ${K} stroke-width="1.600"/><path d="M10 10l4.500 4.500" ${K} stroke-width="2.200"/>`,
  bagian: `<path d="M1.5 13.500v-10h4.500l1.500 2h7v8z" fill="var(--ik-kuning)" stroke="var(--ik-emas-t)"/>`,
  kelompok: `<path d="M1.5 13.500v-10h4.500l1.500 2h7v8z" fill="var(--ik-abu-m)" ${K}/>`,
  proyek: `<path d="M1.5 14.500v-7l4 2.500V7.500l4 2.500V2.500h3v12z" fill="var(--ik-abu)" ${K}/>`,
  Asumsi: `<path d="M2 4.500h12M2 11.500h12" ${K} stroke-width="1.400"/><path d="M4 2.500h3v4H4zM9 9.500h3v4H9z" fill="var(--ik-biru)" stroke="var(--ik-biru-t)"/>`,
  produk: `<path d="M2 5l6-3 6 3v7l-6 3-6-3z" fill="var(--ik-kayu)" stroke="var(--ik-kayu-t)"/><path d="M2 5l6 3 6-3M8 8v7" fill="none" stroke="var(--ik-kayu-t)"/>`,
  antara: `<path d="M1.5 5.500h7v7h-7z" fill="var(--ik-kayu-m)" stroke="var(--ik-kayu-t)"/><path d="M10 9h4.500M12.500 6.500L15 9l-2.500 2.500" fill="none" ${K} stroke-width="1.600"/>`,
  bahan: `<path d="M1.5 13.500L5 6l3 3 2-4 4.500 8.500z" fill="var(--ik-batu)" stroke="var(--ik-batu-t)"/>`,
  energi: `<path d="M9.5 1L3.500 9h4L6 15l6.500-8.500h-4z" fill="var(--ik-kuning-k)" stroke="var(--ik-emas-t)"/>`,
  proses: `<path d="M1.5 13.500v-6l4 2.500V7.500l4 2.500V7.500l5 3v3z" fill="var(--ik-langit)" stroke="var(--ik-langit-t)"/><path d="M11 7V2h2v6" fill="var(--ik-langit)" stroke="var(--ik-langit-t)"/>`,
  teknologi: `<circle cx="8" cy="8" r="4.300" fill="var(--ik-abu)" ${K}/><path d="M8 .8v3M8 12.200v3M.8 8h3M12.200 8h3M2.900 2.900L5 5M11 11l2.100 2.100M13.100 2.900L11 5M5 11l-2.100 2.100" ${K} stroke-width="1.700"/><circle cx="8" cy="8" r="1.500" fill="var(--panel)" ${K}/>`,
  Batas: `<path d="M2 13.500h12" ${K} stroke-width="1.600"/><path d="M2.500 3h11" stroke="var(--ik-merah-s)" stroke-width="1.800" stroke-dasharray="3 1.500"/><path d="M4 13V8h2.500v5M9 13V5.500h2.500V13" fill="var(--ik-biru-m)" stroke="var(--ik-biru-t)"/>`,
  tanya: `<circle cx="8" cy="8" r="6.500" fill="var(--if)" ${K}/><path d="M6 6.300a2 2 0 1 1 2.800 1.900c-.6.3-.8.6-.8 1.300" fill="none" ${K} stroke-width="1.500"/><circle cx="8" cy="11.600" r=".900" fill="var(--il)"/>`,
  permintaan: `<path d="M1.500 14v-6l3.500 2V8l3.500 2V8l3.500 2V8h2.500v6z" fill="var(--ik-kayu)" stroke="var(--ik-kayu-t)"/><path d="M8 .8v4M5.800 3L8 5.200 10.200 3" fill="none" ${K} stroke-width="1.500"/>`,
  pasokan: `<path d="M5 14.500L7.300 1.500h1.400L11 14.500M3 5h10M4.500 8.500h7M6.500 5l4 3.500M9.500 5l-4 3.500M5.800 10l5 4.500M10.200 10l-5 4.500" fill="none" stroke="var(--ik-langit-t)" stroke-width="1.200"/><path d="M2.300 5h1.400v2H2.300zM12.300 5h1.400v2h-1.400z" fill="var(--ik-kuning-k)" stroke="var(--ik-emas-t)" stroke-width=".700"/>`,
  beli: `<path d="M1.500 8.500L8 2h6v6l-6.500 6.500z" fill="var(--ik-hijau-m)" stroke="var(--ik-hijau-t)"/><circle cx="11.300" cy="4.700" r="1.200" fill="var(--ik-putih)" stroke="var(--ik-hijau-t)"/>`,
  kontrak: `<path d="M2.500 1.500h8l3 3v10h-11z" fill="var(--if)" ${K}/><path d="M8.800 4L5.500 8.500h2.200L7 12l3.600-4.800H8.300z" fill="var(--ik-kuning-k)" stroke="var(--ik-emas-t)" stroke-width=".800"/>`,
  rec: `<path d="M5 9l-1.500 6L8 12.800 12.500 15 11 9z" fill="var(--ik-hijau-m)" stroke="var(--ik-hijau-t)"/><circle cx="8" cy="6" r="4.700" fill="var(--ik-koin)" stroke="var(--ik-emas-t)"/><path d="M5.800 6l1.600 1.600L10.300 4.600" fill="none" stroke="var(--ik-koin-t)" stroke-width="1.400"/>`,
  sumber: `<circle cx="8" cy="8" r="5.500" fill="var(--ik-langit)" stroke="var(--ik-langit-t)"/><path d="M2.500 8h11M8 2.500c-3 3.500-3 7.500 0 11M8 2.500c3 3.500 3 7.500 0 11" fill="none" stroke="var(--ik-langit-t)" stroke-width=".900"/>`,
  acuan: `<path d="M3 1.500h9.500v13H3z" fill="var(--if)" ${K}/><path d="M5 1.500v13M7 5h4M7 8h4M7 11h4" fill="none" ${K}/>`,
  ekstrak: `<path d="M1.5 1.500h9v9h-9zM1.500 4.500h9M1.500 7.500h9M4.500 1.500v9" fill="var(--if)" ${K}/><path d="M11 8v6M8.500 11.500L11 14l2.500-2.500" fill="none" stroke="var(--ik-panah)" stroke-width="1.800"/>`,
  laporan: `<path d="M2.5 1.500h7.500l3.500 3.500v9.500h-11z" fill="var(--if)" ${K}/><path d="M5 12V9M7.500 12V6.500M10 12V8" fill="none" stroke="var(--ik-biru-s)" stroke-width="1.800"/>`,
  uang: `<circle cx="8" cy="8" r="6" fill="var(--ik-koin)" stroke="var(--ik-emas-t)"/><path d="M8 4.500v7M10 6q-4-1.500-4 .7T10 9.300 6 10" fill="none" stroke="var(--ik-koin-t)" stroke-width="1.300"/>`};
// ---- Ikon layar utama: 32 piksel, berwarna, segaya dengan ikon pohon
const R = 'stroke-linejoin="round" stroke-linecap="round"';
const N = {
  data: `<path d="M3.500 4.500h25v22h-25z" fill="var(--if)" ${K} stroke-width="1.500"/><path d="M3.500 4.500h25v6h-25z" fill="var(--ik-biru)" stroke="var(--ik-biru-t)" stroke-width="1.500"/><path d="M3.500 16h25M3.500 21.300h25M11 10.500v16M20 10.500v16" stroke="var(--ik-biru-m)" stroke-width="1.300"/><path d="M11.700 11.200h7.600v4.100h-7.600z" fill="var(--ik-kuning)"/><path d="M17 29.500l1.300-5L26.600 16l3.700 3.700-8.500 8.400z" fill="var(--ik-kuning-k)" stroke="var(--ik-emas-t)" stroke-width="1.400" ${R}/>`,
  diagram: `<path d="M12 16h4.500M16.500 7.500v17M16.500 7.500H20M16.500 24.500H20" fill="none" stroke="var(--ik-panah)" stroke-width="2.200"/><path d="M2 11h10.500v10H2z" fill="var(--ik-kayu)" stroke="var(--ik-kayu-t)" stroke-width="1.500"/><path d="M4.500 14.300h5.500M4.500 17.700h3.500" stroke="var(--ik-kayu-t)" stroke-width="1.300"/><path d="M20 3h10v9H20z" fill="var(--ik-langit)" stroke="var(--ik-langit-t)" stroke-width="1.500"/><path d="M20 20h10v9H20z" fill="var(--ik-kuning)" stroke="var(--ik-emas-t)" stroke-width="1.500"/>`,
  skenario: `<path d="M4 17C13 17 15 6 26 5" fill="none" stroke="var(--ik-merah)" stroke-width="2.600" ${R}/><path d="M4 17c9 0 12 .5 22-.5" fill="none" stroke="var(--ik-emas)" stroke-width="2.600" ${R}/><path d="M4 17c9 0 11 10 22 11" fill="none" stroke="var(--ik-hijau-m)" stroke-width="2.600" ${R}/><circle cx="26.500" cy="5" r="3.200" fill="var(--ik-merah)" stroke="var(--ik-merah-t)" stroke-width="1.300"/><circle cx="26.500" cy="16.500" r="3.200" fill="var(--ik-kuning)" stroke="var(--ik-emas-t)" stroke-width="1.300"/><circle cx="26.500" cy="27.500" r="3.200" fill="var(--ik-hijau-m)" stroke="var(--ik-hijau-t)" stroke-width="1.300"/><circle cx="5" cy="17" r="3.200" fill="var(--if)" ${K} stroke-width="1.500"/>`,
  stok: `<path d="M3.500 28.500h25" fill="none" ${K} stroke-width="1.800" ${R}/><path d="M4.500 14.500h6v14h-6z" fill="var(--ik-abu)" ${K} stroke-width="1.300"/><path d="M13 19.500h6v9h-6z" fill="var(--ik-abu)" ${K} stroke-width="1.300"/><path d="M13 12.500h6v7h-6z" fill="var(--ik-biru-m)" stroke="var(--ik-biru-t)" stroke-width="1.300"/><path d="M21.500 24.500h6v4h-6z" fill="var(--ik-abu)" ${K} stroke-width="1.300"/><path d="M21.500 16.500h6v8h-6z" fill="var(--ik-biru-m)" stroke="var(--ik-biru-t)" stroke-width="1.300"/><path d="M21.500 8.500h6v8h-6z" fill="var(--ik-biru)" stroke="var(--ik-biru-t)" stroke-width="1.300"/><path d="M4 11l10.500-3.500L28 4.500" fill="none" stroke="var(--ik-merah)" stroke-width="2" ${R}/>`,
  hitung: `<path d="M4 2.500h19v26H4z" fill="var(--ik-abu-m)" ${K} stroke-width="1.500" ${R}/><path d="M7 5.500h13v6H7z" fill="var(--merek)"/><path d="M14.500 8.500h3.500" stroke="var(--merek-aksen)" stroke-width="1.800"/><path d="M7 14.500h3.200v2.800H7zM11.900 14.500h3.200v2.800h-3.200zM16.800 14.500H20v2.800h-3.200zM7 19.200h3.200V22H7zM11.900 19.200h3.200V22h-3.200zM7 23.900h3.200v2.800H7z" fill="var(--if)" ${K}/><circle cx="22.500" cy="23" r="7" fill="var(--ik-hijau-m)" stroke="var(--ik-hijau-t)" stroke-width="1.500"/><path d="M20.500 19.300l6 3.700-6 3.700z" fill="var(--ik-putih)"/>`,
  hasil: `<path d="M3.500 3v25.500H30" fill="none" ${K} stroke-width="1.800" ${R}/><path d="M7 14h4.500v14.500H7z" fill="var(--ik-biru)" stroke="var(--ik-biru-t)" stroke-width="1.200"/><path d="M14.500 17.500H19v11h-4.500z" fill="var(--ik-emas)" stroke="var(--ik-emas-t)" stroke-width="1.200"/><path d="M22 21h4.500v7.500H22z" fill="var(--ik-hijau-m)" stroke="var(--ik-hijau-t)" stroke-width="1.200"/><path d="M7.500 6.500L17 10l9.500 5" fill="none" stroke="var(--ik-merah)" stroke-width="2" ${R}/><path d="M23 15.800l4.300-.300-2-3.900" fill="none" stroke="var(--ik-merah)" stroke-width="2" ${R}/>`,
  dasbor: `<path d="M2.500 4.500h27v23h-27z" fill="var(--if)" ${K} stroke-width="1.500" ${R}/><path d="M5.500 16a6 6 0 0 1 3-5.200l1.500 2.600a3 3 0 0 0-1.500 2.600z" fill="var(--ik-hijau-m)"/><path d="M8.500 10.800a6 6 0 0 1 6 0L13 13.400a3 3 0 0 0-3 0z" fill="var(--ik-kuning-k)"/><path d="M14.500 10.800a6 6 0 0 1 3 5.200h-3a3 3 0 0 0-1.500-2.600z" fill="var(--ik-merah)"/><path d="M11.500 16l2.500-3.500" ${K} stroke-width="1.800"/><path d="M21 8.500h5.500v7H21z" fill="var(--ik-biru-m)" stroke="var(--ik-biru-t)"/><path d="M5.500 24l5-3.500 4 2 5.500-3.500 6.500 2.500" fill="none" stroke="var(--ik-biru)" stroke-width="1.900" ${R}/>`};
N.lct = `<path d="M3 7.500v17c0 2.200 4.300 4 9.500 4s9.500-1.800 9.500-4v-17" fill="var(--ik-biru-m)" stroke="var(--ik-biru-t)" stroke-width="1.500"/><path d="M3 13.200c0 2.200 4.300 4 9.500 4s9.500-1.800 9.500-4M3 18.900c0 2.200 4.300 4 9.500 4s9.500-1.800 9.500-4" fill="none" stroke="var(--ik-biru-t)" stroke-width="1.300"/><ellipse cx="12.500" cy="7.500" rx="9.500" ry="4" fill="var(--ik-biru)" stroke="var(--ik-biru-t)" stroke-width="1.500"/><path d="M15.500 28.500C14 19 20 13.500 30 13c.5 10-4.500 16.500-14.500 15.500z" fill="var(--ik-hijau-m)" stroke="var(--ik-hijau-t)" stroke-width="1.500" ${R}/><path d="M13.500 30.500L25 18.500" fill="none" stroke="var(--ik-putih)" stroke-width="1.500" ${R}/>`;
N.keuangan = `<path d="M2.500 6.500h23v14h-23z" fill="var(--ik-hijau-m)" stroke="var(--ik-hijau-t)" stroke-width="1.500"/><circle cx="14" cy="13.500" r="3.800" fill="var(--ik-hijau)" stroke="var(--ik-hijau-t)" stroke-width="1.300"/><path d="M14.500 22.500v4c0 1.400 3.100 2.500 7 2.500s7-1.100 7-2.500v-4" fill="var(--ik-koin)" stroke="var(--ik-koin-t)" stroke-width="1.400"/><ellipse cx="21.500" cy="22.500" rx="7" ry="2.700" fill="var(--ik-koin)" stroke="var(--ik-koin-t)" stroke-width="1.400"/>`;
export const nav = n => `<svg viewBox="0 0 32 32" aria-hidden="true">${N[n]}</svg>`;

export const ic = n => `<svg class="i" viewBox="0 0 16 16" aria-hidden="true">${I[n] || I.bagian}</svg>`;
export const twist = '<svg viewBox="0 0 9 9"><path d="M2 0l5 4.500L2 9z" fill="var(--il)"/></svg>';
