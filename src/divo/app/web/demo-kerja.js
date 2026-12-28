// Web Worker demo: memuat Python (Pyodide), solver HiGHS, dan kode Divo yang sama dengan aplikasi unduhan.
let panggil;
const kabar = (langkah, teks) => postMessage({langkah, teks});
async function mulai({pyodide, bahasa}) {
  kabar(1, 'Memuat Python…');
  const {loadPyodide} = await import(pyodide + 'pyodide.mjs');
  const py = await loadPyodide({indexURL: pyodide});
  kabar(2, 'Memuat solver HiGHS…');
  await py.loadPackage(['numpy', 'highspy'], {messageCallback: () => {}});
  kabar(3, 'Memuat Divo…');
  const r = await fetch('kode.json'); if (!r.ok) throw new Error('Kode Divo tidak ditemukan');
  for (const [nama, isi] of Object.entries(await r.json())) { const p = '/app/' + nama; py.FS.mkdirTree(p.slice(0, p.lastIndexOf('/'))); py.FS.writeFile(p, isi); }
  // Pustaka berkas (Excel, SQLite) tidak dibutuhkan: demo tidak membuka atau menyimpan berkas
  py.globals.set('bahasa', bahasa === 'en' ? 'en' : 'id');
  await py.runPythonAsync(`
import os, sys
os.environ['DIVO_BAHASA'] = bahasa
from unittest.mock import MagicMock
for n in ("sqlite3", "openpyxl", "openpyxl.cell", "openpyxl.cell._writer", "openpyxl.styles", "openpyxl.utils", "openpyxl.workbook", "openpyxl.workbook.defined_name", "openpyxl.worksheet",
          "openpyxl.worksheet.datavalidation", "openpyxl.chart", "openpyxl.chart.shapes", "openpyxl.drawing", "openpyxl.drawing.line"):
    sys.modules[n] = MagicMock()
sys.path.insert(0, "/app")
from divo.app.demo import Demo
demo = Demo()
`);
  const demo = py.globals.get('demo'); panggil = (n, b) => demo.call(n, b);
  kabar(4, 'Siap');
  postMessage({siap: true});
}
onmessage = async e => {
  const d = e.data;
  if (d.mulai) return mulai(d).catch(x => postMessage({gagal: String(x.message || x).split('\n').filter(Boolean).pop()}));
  postMessage({id: d.id, jawab: panggil(d.name, d.body)});
};