// Dua bahasa di layar. Teks Indonesia adalah kuncinya; padanan Inggrisnya di bahasa-en.json, berkas yang juga dipakai server.
let C = null;
export const bhs = {kode: 'id'};
const HOLE = /\{(\d+)\}/g, plain = k => k.split('##')[0];
export async function language(k) {
  if (k === 'en' && !C) C = await (await fetch('bahasa-en.json')).json();
  bhs.kode = k === 'en' ? 'en' : 'id'; document.documentElement.lang = bhs.kode;
}
function english(k) {
  if (k in C) return C[k];
  const o = C[k[0] === k[0].toUpperCase() ? k[0].toLowerCase() + k.slice(1) : k[0].toUpperCase() + k.slice(1)];
  if (o === undefined) return k.includes('##') ? english(plain(k)) : undefined;
  return (k[0] === k[0].toUpperCase() ? o[0].toUpperCase() : /^[A-Z]{2}/.test(o) ? o[0] : o[0].toLowerCase()) + o.slice(1);
}
// tr('… {0} …', isian): kalimat milik Divo dalam bahasa aktif. Nama buatan pengguna tidak pernah lewat sini, kecuali sebagai isian.
export function tr(k, ...a) {
  const s = (bhs.kode === 'en' && k ? english(k) : undefined) ?? plain(k ?? '');
  return a.length ? s.replace(HOLE, (_, i) => a[i] ?? '') : s;
}
