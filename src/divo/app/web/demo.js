// Demo web: perintah layar dijawab Python di dalam browser (Web Worker), bukan oleh server.
import {tr, language} from './bahasa.js';
export function connect(versi) {
  const w = new Worker('demo-kerja.js', {type: 'module'}), wait = new Map(); let n = 0, ready, broken;
  const boot = new Promise((ok, no) => { ready = ok; broken = no; });
  // Bahasa pertama mengikuti browser pengunjung; ?bahasa=en atau ?bahasa=id memilihnya sendiri
  const bahasa = (new URLSearchParams(location.search).get('bahasa') || navigator.language || 'id').startsWith('id') ? 'id' : 'en';
  const box = document.createElement('div'); box.id = 'muat'; box.setAttribute('role', 'status');
  const strip = document.createElement('div'); strip.id = 'demo';
  const words = language(bahasa).catch(() => {}).then(() => {
  box.innerHTML = `<div><h1><img src="logo.svg" alt="Divo"></h1><p>Industrial Decarbonization Modeling Platform</p><progress max="4" value="0"></progress><p id="muat-t">${tr('Menyiapkan demo di browser Anda…')}</p><p class="mute">${tr('Unduhan pertama sekitar 15 MB. Sesudahnya semua dihitung di komputer Anda, tanpa server.')}</p></div>`;
  document.body.append(box);
  strip.innerHTML = `<b>${tr('Demo.')}</b> ${tr('Angkanya ilustrasi. Jangan masukkan data perusahaan. Semua isian hilang saat tab ini ditutup.')}`;
  document.body.prepend(strip);
  });
  const stop = text => { box.querySelector('progress').hidden = true; box.querySelector('#muat-t').textContent = text; };
  w.onmessage = async e => {
    const d = e.data; await words;
    if (d.langkah) { box.querySelector('progress').value = d.langkah; box.querySelector('#muat-t').textContent = tr(d.teks); }
    if (d.siap) { box.remove(); ready(); }
    if (d.gagal) { stop(tr('Demo tidak bisa dimulai: {0}. Periksa sambungan internet, lalu muat ulang halaman.', tr(d.gagal))); broken(new Error(d.gagal)); }
    if (d.id) { wait.get(d.id)?.(JSON.parse(d.jawab)); wait.delete(d.id); }
  };
  w.onerror = async e => { await words; stop(tr('Browser ini tidak bisa menjalankan demo. Coba Edge, Chrome, atau Firefox versi terbaru.')); broken(new Error(e.message)); };
  w.postMessage({mulai: true, pyodide: document.body.dataset.pyodide, versi, bahasa});
  return async (name, body) => { await boot; return new Promise(ok => { wait.set(++n, ok); w.postMessage({id: n, name, body}); }); };
}