// Penjelajah di halaman utama. Angkanya hasil hitung Divo untuk proyek contoh (contoh.json, berkas yang sama dengan di aplikasi).
import {ART, PUFF} from './alat.js';

const root = document.getElementById('jelajah'), q = s => root.querySelector(s);
export const T = JSON.parse(root.dataset.t);
const en = document.documentElement.lang === 'en';
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'})[c]);
export const say = (k, ...a) => T[k].replace(/\{(\d)\}/g, (_, i) => a[i]);
export const num = (v, d = 3) => new Intl.NumberFormat(en ? 'en' : 'id', Math.abs(v) >= 100 ? {maximumFractionDigits: 0} : {maximumSignificantDigits: d}).format(v);
export const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
export const D = await (await fetch(document.body.dataset.akar + 'contoh.json')).json();
export const own = n => en ? D.inggris[n] ?? n : n;
const at = {ex: 'semen', sc: '', y: 15};
let timer = 0;

const cur = () => D[at.ex], run = () => cur().skenario[at.sc], first = () => cur().tahun[0], last = () => cur().tahun[1] - first();
// Skenario dengan emisi akhir terendah; skenario yang sengaja dibuat mustahil tidak dihitung
export const lowest = ex => { const s = D[ex].skenario; return Object.keys(s).filter(n => n !== 'Target terlalu ketat').reduce((a, b) => s[b].emisi.at(-1) < s[a].emisi.at(-1) ? b : a); };
const pick = ex => { at.ex = ex; at.sc = lowest(ex); };

// Kerangka pabrik dibuat sekali per contoh; tahun dan skenario hanya mengubah angkanya, supaya asapnya tidak mulai dari awal
function frame() {
  q('.pabrik').innerHTML = Object.entries(cur().proses).map(([p, list]) => `<div class="pr" style="flex:${list.length} 1 0"><h3>${esc(own(p))}</h3><div class="als">${list.map(n =>
    `<div class="al" data-n="${esc(n)}"><svg viewBox="2 -28 86 88.800" preserveAspectRatio="xMinYMax meet" aria-hidden="true"><g class="kepul">${PUFF}</g><g>${ART[n]}</g></svg><div class="ket"><div class="lv"><i></i></div><b></b>${esc(own(n))}</div></div>`).join('')}</div></div>`).join('');
  q('.skenario').innerHTML = Object.keys(cur().skenario).map(n => `<button data-skenario="${esc(n)}">${esc(own(n))}</button>`).join('');
  q('.pabrik').classList.toggle('ramai', Object.values(cur().proses).flat().length > 7);
  q('#tahun').max = last();
  const Y = Array.from({length: last() + 1}, (_, i) => first() + i).filter(y => y % 5 === 0);
  q('.angka').innerHTML = Y.map(y => `<span style="left:${(y - first()) / last() * 100}%">${y}</span>`).join('');
}
function plant() {
  const r = run(), top = Math.max(...Object.values(cur().skenario).flatMap(s => Object.values(s.co2).flat()));
  for (const list of Object.values(cur().proses)) {
    const all = list.reduce((a, n) => a + r.teknologi[n][at.y], 0);
    for (const n of list) {
      const el = q(`.al[data-n="${CSS.escape(n)}"]`), part = all ? r.teknologi[n][at.y] / all : 0, co = Math.max(0, r.co2[n]?.[at.y] || 0), g = el.querySelector('.kepul');
      el.classList.toggle('mati', part < .005);
      el.querySelector('.lv i').style.width = `${part * 100}%`;
      el.querySelector('b').textContent = `${num(part * 100, 2)}%`;
      g.setAttribute('transform', `translate(17 8) scale(${(.25 + Math.sqrt(co / top)).toFixed(2)})`);
      g.style.opacity = co ? 1 : 0;
    }
  }
}
function chart() {
  const box = q('.kurva'), W = box.clientWidth, H = box.clientHeight, all = Object.values(cur().skenario).flatMap(s => s.emisi), max = Math.max(...all) * 1.08, n = last();
  const x = i => i / n * W, y = v => H - Math.max(0, v) / max * (H - 8), line = s => s.emisi.map((v, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)} ${y(v).toFixed(1)}`).join('');
  const area = `${line(run())}L${W} ${H}L0 ${H}Z`, others = Object.entries(cur().skenario).filter(([k]) => k !== at.sc).map(([, s]) => line(s)).join(''), e = run().emisi[at.y];
  box.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(say('grafik', ...cur().tahun))}"><defs><clipPath id="potong"><path d="${area}"/></clipPath></defs>
  <path class="lain" d="${others}"/><path class="bidang" d="${area}"/><path class="dalam" clip-path="url(#potong)" d="${others}"/>
  <path class="garis" d="M${x(at.y)} 0V${y(e)}"/><path class="bawah" d="M${x(at.y)} ${y(e)}V${H}"/><circle class="titik" cx="${Math.min(W - 9, Math.max(9, x(at.y)))}" cy="${Math.min(H - 9, y(e))}" r="7"/></svg>`;
}
function draw() {
  const e = run().emisi, d = e[at.y] / e[0] - 1;
  plant(); chart();
  q('.tahun').textContent = first() + at.y;
  q('.emisi').innerHTML = `<b>${num(e[at.y])} ${esc(cur().satuan)}</b>${at.y === 0 ? say('awal') : Math.abs(d) < .005 ? say('sama', first()) : say(d < 0 ? 'turun' : 'naik', num(Math.abs(d) * 100, 2), first())}`;
  const s = q('#tahun'); s.value = at.y; s.setAttribute('aria-valuetext', first() + at.y);
  root.querySelectorAll('[data-skenario]').forEach(b => b.setAttribute('aria-pressed', b.dataset.skenario === at.sc));
  const p = q('.putar'), word = say(timer ? 'henti' : 'putar');
  p.innerHTML = `<svg viewBox="0 0 14 14" aria-hidden="true"><path d="${timer ? 'M2 2h10v10H2z' : 'M2 1l11 6-11 6z'}"/></svg>${word}`; p.setAttribute('aria-label', word);
}
const stop = () => { clearInterval(timer); timer = 0; };
function play(to = last()) {
  if (at.y >= to) at.y = 0;
  timer = setInterval(() => { at.y++; if (at.y >= to) stop(); draw(); }, 190);
  draw();
}

pick('semen'); frame();
root.addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return;
  if (b.dataset.skenario) { at.sc = b.dataset.skenario; draw(); }
  else if (b.classList.contains('putar')) { if (timer) { stop(); draw(); } else play(); }
});
q('#tahun').addEventListener('input', e => { stop(); at.y = +e.target.value; draw(); });
const box = q('.kurva'), drag = e => { const r = box.getBoundingClientRect(); stop(); at.y = Math.max(0, Math.min(last(), Math.round((e.clientX - r.left) / r.width * last()))); draw(); };
box.addEventListener('pointerdown', e => { box.setPointerCapture(e.pointerId); drag(e); });
box.addEventListener('pointermove', e => { if (e.buttons) drag(e); });
new ResizeObserver(() => chart()).observe(box);
draw();
// Membuka satu contoh dari kartunya, lalu memutarnya dari tahun pertama
export function buka(ex) { stop(); pick(ex); frame(); at.y = calm ? last() : 0; if (calm) draw(); else play(); }
