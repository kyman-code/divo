// Penampil layar: tab yang juga bisa dijalankan dengan tombol panah
const tabs = [...document.querySelectorAll('[role=tab]')], panel = document.getElementById('panel'), img = panel.querySelector('img'), link = panel.querySelector('a');
function show(t, focus) {
  tabs.forEach(x => { x.setAttribute('aria-selected', x === t); x.tabIndex = x === t ? 0 : -1; });
  panel.setAttribute('aria-labelledby', t.id);
  img.src = link.href = t.dataset.gambar; img.alt = `${t.querySelector('b').textContent}: ${t.querySelector('span').textContent}`;
  if (focus) t.focus();
}
tabs.forEach((t, i) => {
  t.addEventListener('click', () => show(t));
  t.addEventListener('pointerenter', () => { new Image().src = t.dataset.gambar; });
  t.addEventListener('keydown', e => {
    const to = {ArrowDown: i + 1, ArrowRight: i + 1, ArrowUp: i - 1, ArrowLeft: i - 1, Home: 0, End: tabs.length - 1}[e.key];
    if (to !== undefined) { e.preventDefault(); show(tabs[(to + tabs.length) % tabs.length], true); }
  });
});
