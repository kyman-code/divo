// Divo.exe: membuka aplikasi dengan Python yang ikut di folder ini. Tidak ada logika lain.
using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;

static class Buka
{
    [STAThread]
    static int Main(string[] args)
    {
        string here = AppDomain.CurrentDomain.BaseDirectory, py = Path.Combine(here, "python", "pythonw.exe");
        if (!File.Exists(py))
        {
            MessageBox.Show(Umum.T("Berkas {app} tidak lengkap. Pasang ulang aplikasinya.", "Some {app} files are missing. Please install it again."), Identitas.Nama, MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
        var p = new ProcessStartInfo(py, "-X utf8 -m divo buka" + (args.Length > 0 ? " \"" + Path.GetFullPath(args[0]) + "\"" : ""));
        p.UseShellExecute = false;
        p.WorkingDirectory = here;
        try { Process.Start(p); return 0; }
        catch (Exception e) { MessageBox.Show(Umum.T("{app} tidak bisa dibuka: ", "{app} could not be opened: ") + e.Message, Identitas.Nama, MessageBoxButtons.OK, MessageBoxIcon.Error); return 1; }
    }
}
