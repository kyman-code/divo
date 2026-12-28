// Garis PFD: jalur siku yang menghindari alat, tidak menumpuk satu sama lain, dan tempat tulisannya.
export const IK = 60;                                   // ukuran ikon alat; garis menempel di tepinya
const STUB = 14, DIR = {L: [-1, 0], R: [1, 0], T: [0, -1], B: [0, 1]}, SIDES = ['R', 'L', 'T', 'B'];
const spot = (n, s, by = 0) => s === 'L' || s === 'R' ? [n.x + n.w / 2 + (s === 'R' ? 1 : -1) * (IK / 2 + 3), n.y + IK / 2 + by] : [n.x + n.w / 2 + by, s === 'T' ? n.y - 3 : n.y + n.h + 3];

// Kemungkinan jalur dari titik p (arah s) ke q (arah t)
function ways([px, py], s, [qx, qy], t, A, B, fine) {
  const [dx, dy] = DIR[s], [ex, ey] = DIR[t], ax = px + dx * STUB, ay = py + dy * STUB, bx = qx + ex * STUB, by = qy + ey * STUB, out = [], hs = dx !== 0, ht = ex !== 0, shift = fine ? [0, 10, -10, 20, -20, 30, -30, 42, -42] : [0];
  if (hs && ht && py === qy && (qx - px) * dx > 0 && (px - qx) * ex > 0) out.push([[px, py], [qx, qy]]);
  if (!hs && !ht && px === qx && (qy - py) * dy > 0 && (py - qy) * ey > 0) out.push([[px, py], [qx, qy]]);
  for (const o of shift) {
    if (hs && ht) { for (const m of [(ax + bx) / 2 + o, ax + dx * Math.abs(o), bx + ex * Math.abs(o)]) out.push([[px, py], [m, py], [m, qy], [qx, qy]]); for (const m of [Math.min(A.y, B.y) - 20 - Math.abs(o), Math.max(A.y + A.h, B.y + B.h) + 20 + Math.abs(o), (py + qy) / 2 + o]) out.push([[px, py], [ax, py], [ax, m], [bx, m], [bx, qy], [qx, qy]]); }
    else if (!hs && !ht) { for (const m of [(ay + by) / 2 + o, ay + dy * Math.abs(o), by + ey * Math.abs(o)]) out.push([[px, py], [px, m], [qx, m], [qx, qy]]); for (const m of [Math.min(A.x, B.x) - 20 - Math.abs(o), Math.max(A.x + A.w, B.x + B.w) + 20 + Math.abs(o)]) out.push([[px, py], [px, ay], [m, ay], [m, by], [qx, by], [qx, qy]]); }
    else if (hs) { if (!o) out.push([[px, py], [qx, py], [qx, qy]]); out.push([[px, py], [ax + dx * Math.abs(o), py], [ax + dx * Math.abs(o), by + ey * Math.abs(o)], [qx, by + ey * Math.abs(o)], [qx, qy]]); }
    else { if (!o) out.push([[px, py], [px, qy], [qx, qy]]); out.push([[px, py], [px, ay + dy * Math.abs(o)], [bx + ex * Math.abs(o), ay + dy * Math.abs(o)], [bx + ex * Math.abs(o), qy], [qx, qy]]); }
  }
  return out;
}
const tidy = P => P.filter((p, i) => !i || p[0] !== P[i - 1][0] || p[1] !== P[i - 1][1]).filter((p, i, L) => !i || i === L.length - 1 || !(L[i - 1][0] === p[0] && L[i + 1][0] === p[0] && (p[1] - L[i - 1][1]) * (L[i + 1][1] - p[1]) >= 0 || L[i - 1][1] === p[1] && L[i + 1][1] === p[1] && (p[0] - L[i - 1][0]) * (L[i + 1][0] - p[0]) >= 0));
const segs = P => P.slice(1).map((q, i) => { const p = P[i]; return p[0] === q[0] ? {v: true, c: p[0], a: Math.min(p[1], q[1]), b: Math.max(p[1], q[1])} : {v: false, c: p[1], a: Math.min(p[0], q[0]), b: Math.max(p[0], q[0])}; });
const meets = (s, x, y, w, h) => s.v ? s.c > x && s.c < x + w && s.b > y && s.a < y + h : s.c > y && s.c < y + h && s.b > x && s.a < x + w;

function cost(P, s, t, A, B, others, used) {
  let c = (P.length - 2) * 26; const S = segs(P), d0 = DIR[s], d1 = DIR[t], n = P.length;
  if ((P[1][0] - P[0][0]) * d0[0] + (P[1][1] - P[0][1]) * d0[1] <= 0) c += 900; if ((P[n - 2][0] - P[n - 1][0]) * d1[0] + (P[n - 2][1] - P[n - 1][1]) * d1[1] <= 0) c += 900;
  for (const q of S) { c += q.b - q.a; if (q.a < 4 || q.c < 4) c += 300;
    for (const o of [A, B]) if (meets(q, o.x + o.w / 2 - IK / 2 + 1, o.y + 1, IK - 2, o.h - 2)) c += 1500;
    for (const o of others) if (meets(q, o.x - 5, o.y - 5, o.w + 10, o.h + 10)) c += 1500;
    for (const u of used) if (u.v === q.v) { const over = Math.min(u.b, q.b) - Math.max(u.a, q.a); if (Math.abs(u.c - q.c) < 8 && over > 0) c += 60 + over * 4; } else if (u.c > q.a && u.c < q.b && q.c > u.a && q.c < u.b) c += 14; }
  return c + (s === 'T' || s === 'B' ? 8 : 0) + (t === 'T' || t === 'B' ? 8 : 0);
}

/* nodes: [{id,x,y,w,h}], links: [{id,a,b}]. Mengembalikan Map id garis -> titik-titiknya.
   `old` dan `moved`: jalur yang tidak menyentuh alat yang digeser dipakai lagi, untuk gambar besar. */
export function routes(nodes, links, old = null, moved = null) {
  const N = new Map(nodes.map(n => [n.id, n])), out = new Map(), used = [], plan = [];
  for (const l of links) { const A = N.get(l.a), B = N.get(l.b); if (old && moved && !moved.has(l.a) && !moved.has(l.b) && old.has(l.id)) { out.set(l.id, old.get(l.id)); used.push(...segs(old.get(l.id))); continue; }
    const others = nodes.filter(n => n !== A && n !== B); let best = null;
    for (const s of SIDES) for (const t of SIDES) for (const w of ways(spot(A, s), s, spot(B, t), t, A, B, false)) { const c = cost(tidy(w), s, t, A, B, others, []); if (!best || c < best.c - 1e-6) best = {c, s, t}; }
    plan.push({l, A, B, others, ...best}); }
  // Beberapa garis di sisi yang sama dibagi rata, berurutan menurut letak ujung satunya
  const port = new Map(), ends = new Map();
  plan.forEach((p, i) => { for (const [k, n, s, o] of [['a', p.A, p.s, p.B], ['b', p.B, p.t, p.A]]) { const key = n.id + '|' + s; if (!ends.has(key)) ends.set(key, []); ends.get(key).push({i, k, s, o, n}); } });
  for (const L of ends.values()) { const flat = L[0].s === 'L' || L[0].s === 'R', far = e => flat ? e.o.y + e.o.h / 2 : e.o.x + e.o.w / 2; L.sort((p, q) => far(p) - far(q) || p.i - q.i); const gap = Math.min(17, (IK - 12) / Math.max(1, L.length - 1)); L.forEach((e, j) => port.set(e.i + e.k, Math.round((j - (L.length - 1) / 2) * gap))); }
  // Ujung yang sendirian di sisinya mengikuti ujung satunya, supaya garisnya lurus
  plan.forEach((p, i) => { const flat = 'LR'.includes(p.s) && 'LR'.includes(p.t), up = 'TB'.includes(p.s) && 'TB'.includes(p.t); if (!flat && !up) return; const n = k => ends.get((k === 'a' ? p.A.id + '|' + p.s : p.B.id + '|' + p.t)).length, by = flat ? p.B.y - p.A.y : p.B.x + p.B.w / 2 - p.A.x - p.A.w / 2; for (const [one, two, s] of [['b', 'a', -1], ['a', 'b', 1]]) { const want = port.get(i + two) + s * by; if (n(one) === 1 && Math.abs(want) <= 22) { port.set(i + one, want); break; } } });
  plan.map((p, i) => [p, i]).sort((x, y) => dist(x[0]) - dist(y[0])).forEach(([p, i]) => { const a = spot(p.A, p.s, port.get(i + 'a')), b = spot(p.B, p.t, port.get(i + 'b')); if (Math.abs(a[1] - b[1]) < 3 && 'LR'.includes(p.s) && 'LR'.includes(p.t)) b[1] = a[1]; if (Math.abs(a[0] - b[0]) < 3 && 'TB'.includes(p.s) && 'TB'.includes(p.t)) b[0] = a[0]; let best = null;
    for (const w of ways(a, p.s, b, p.t, p.A, p.B, true)) { const q = tidy(w), c = cost(q, p.s, p.t, p.A, p.B, p.others, used); if (!best || c < best.c - 1e-6) best = {c, q}; }
    out.set(p.l.id, best.q); used.push(...segs(best.q)); });
  return out;
}
const dist = p => Math.abs(p.A.x - p.B.x) + Math.abs(p.A.y - p.B.y);
export const line = P => 'M' + P.map(p => p.map(v => +v.toFixed(1)).join(' ')).join('L');

/* Tempat tulisan setiap garis: di atas ruas yang paling lapang, tidak menindih alat atau tulisan lain.
   sizes: Map id -> [lebar, tinggi]. Mengembalikan Map id -> [x tengah, y tengah]. */
export function labels(nodes, R, sizes) {
  const out = new Map(), done = [], S = [...R].map(([id, P]) => [id, segs(P)]);
  for (const [id, L] of [...S].sort((p, q) => len(p[1]) - len(q[1]))) { const z = sizes.get(id); if (!z) continue; const [w, h] = z; let best = null;
    for (const s of L) for (const f of [.5, .35, .65, .2, .8]) for (const side of [0, -1, 1]) { const m = s.a + (s.b - s.a) * f, x = s.v ? s.c + side * (w / 2 + 5) : m, y = s.v ? m : s.c + side * (h / 2 + 4), r = [x - w / 2, y - h / 2, w, h]; let c = Math.abs(f - .5) * 20 + (side ? 6 : 0) + Math.max(0, (s.v ? h : w) - (s.b - s.a)) * .6;
      if (r[0] < 0 || r[1] < 0) c += 400; for (const n of nodes) c += area(r, [n.x, n.y, n.w, n.h]) * .6; for (const d of done) c += area(r, d) * 1.2; for (const [o, Q] of S) if (o !== id) for (const q of Q) if (meets(q, r[0], r[1], w, h)) c += 22; if (!best || c < best.c) best = {c, x, y, r}; }
    done.push(best.r); out.set(id, [best.x, best.y]); }
  return out;
}
const len = L => L.reduce((a, s) => a + s.b - s.a, 0), area = (p, q) => Math.max(0, Math.min(p[0] + p[2], q[0] + q[2]) - Math.max(p[0], q[0])) * Math.max(0, Math.min(p[1] + p[3], q[1] + q[3]) - Math.max(p[1], q[1]));
