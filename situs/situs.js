// Tujuh contoh berdampingan: setiap kartu memutar emisinya sendiri, dan bisa membuka pabriknya di penjelajah.
import {D, T, say, num, calm, own, lowest, buka} from './penjelajah.js';

const W = 300, H = 110;
const cards = [...document.querySelectorAll('.kartu')].map(el => {
  const k = el.dataset.k, d = D[k], sk = d.skenario, pick = lowest(k), e = sk[pick].emisi, n = e.length - 1;
  const top = Math.max(...Object.values(sk).flatMap(s => s.emisi)) * 1.08, x = i => i / n * W, y = v => H - Math.max(0, v) / top * (H - 8);
  const line = (s, m) => s.slice(0, m + 1).map((v, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)} ${y(v).toFixed(1)}`).join('');
  const others = Object.entries(sk).filter(([s]) => s !== pick).map(([, s]) => `<path d="${line(s.emisi, n)}" fill="none" stroke="#8b95a5" stroke-width="1.2" vector-effect="non-scaling-stroke"/>`).join('');
  let timer = 0;
  const draw = m => {
    el.querySelector('svg').innerHTML = `${others}<path d="${line(e, m)}L${x(m)} ${H}L0 ${H}Z" fill="rgba(163,230,53,.28)"/><path d="${line(e, m)}" fill="none" stroke="#a3e635" stroke-width="3" vector-effect="non-scaling-stroke"/>
      <path d="M${x(m)} ${y(e[m])}h0" stroke="#fff" stroke-width="10" stroke-linecap="round" vector-effect="non-scaling-stroke"/>`;
    const p = Math.round((e[m] / e[0] - 1) * 100);
    el.querySelector('.nilai b').textContent = `${num(Math.max(0, e[m]))} ${d.satuan}`;
    el.querySelector('.nilai span').textContent = `${d.tahun[0] + m}, ${m === 0 ? say('kawal') : p < 0 ? say('kturun', -p) : p > 0 ? say('knaik', p) : say('ktetap')}`;
  };
  const play = () => {
    clearInterval(timer);
    if (calm) return draw(n);
    let m = 0; draw(0);
    timer = setInterval(() => { draw(++m); if (m >= n) clearInterval(timer); }, 170);
  };
  // Contoh pasokan menghitung Scope 2 berbasis pasar (dengan PPA dan REC), jadi angka 0-nya perlu diberi keterangan
  el.querySelector('.sk').textContent = d.pasar ? `${own(pick)}, ${say('pasar')}` : own(pick);
  draw(n);
  el.querySelector('.main-kartu').addEventListener('click', play);
  el.querySelector('.lihat').addEventListener('click', () => {
    mark(k);
    document.getElementById('nama-pabrik').textContent = el.querySelector('h3').textContent;
    buka(k);
    document.getElementById('pabrik').scrollIntoView();
  });
  return {k, el, play};
});
const mark = k => cards.forEach(c => c.el.classList.toggle('dipilih', c.k === k));
mark('semen');
document.querySelector('.semua').addEventListener('click', () => cards.forEach(c => c.play()));
// Sekali, saat kartunya pertama terlihat
new IntersectionObserver((seen, watch) => {
  if (seen.some(s => s.isIntersecting)) { watch.disconnect(); cards.forEach(c => c.play()); }
}, {threshold: .6}).observe(document.querySelector('.tujuh .kartu'));
