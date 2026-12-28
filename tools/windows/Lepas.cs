// Pelepas Divo. Proyek di folder Documents dan pengaturan di folder pengguna tidak pernah dihapus.
using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Threading;
using System.Windows.Forms;

static class Lepas
{
    static readonly string Judul = Umum.T("Lepas {app}", "Remove {app}");

    [STAThread]
    static int Main(string[] args)
    {
        bool diam = Array.IndexOf(args, "/diam") >= 0;
        string dari = null;
        foreach (string a in args) if (a.StartsWith("/dari=")) dari = a.Substring(6).Trim('"');
        Application.EnableVisualStyles();
        if (dari == null)
        {
            string here = AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\');
            if (!File.Exists(Path.Combine(here, Umum.Daftar))) return Gagal(diam, Umum.T("Folder ini bukan hasil pemasangan {app}. Hapus saja foldernya.", "This folder was not created by the {app} installer. Just delete the folder."));
            if (!diam && MessageBox.Show(Umum.T("Lepas {app} dari komputer ini?\n\nProyek dan pengaturan Anda tidak dihapus.", "Remove {app} from this computer?\n\nYour projects and settings are kept."), Judul, MessageBoxButtons.YesNo, MessageBoxIcon.Question) != DialogResult.Yes) return 2;
            if (Umum.SedangDipakai(here)) return Gagal(diam, Umum.T("{app} sedang terbuka. Simpan pekerjaan Anda, tutup aplikasinya, lalu coba lagi.", "{app} is open. Save your work, close the app, then try again."));
            // Program tidak bisa menghapus dirinya sendiri, jadi pekerjaannya diteruskan salinan di folder sementara
            string copy = Path.Combine(Path.GetTempPath(), "lepas-divo-" + Guid.NewGuid().ToString("N").Substring(0, 8) + ".exe");
            File.Copy(Assembly.GetExecutingAssembly().Location, copy);
            Process p = Process.Start(new ProcessStartInfo(copy, "/dari=\"" + here + "\"" + (diam ? " /diam" : "")) { UseShellExecute = false, WorkingDirectory = Path.GetTempPath() });
            return p == null ? 1 : 0;
        }
        try
        {
            // Catatan dulu: ia memeriksa letak pemasangan ini
            Umum.HapusCatatan(dari);
            for (int i = 0; ; i++)
                try { Umum.Bersihkan(dari); break; }
                catch (Exception) { if (i > 20) throw; Thread.Sleep(250); }          // menunggu pemanggilnya selesai
            if (Directory.Exists(dari) && Directory.GetFileSystemEntries(dari).Length == 0) Directory.Delete(dari);
        }
        catch (Exception e) { return Gagal(diam, Umum.T("Sebagian berkas belum terhapus: ", "Some files could not be deleted: ") + e.Message); }
        if (!diam) MessageBox.Show(Umum.T("{app} sudah dilepas. Proyek Anda tetap ada di Documents\\{app}.", "{app} was removed. Your projects are still in Documents\\{app}."), Judul, MessageBoxButtons.OK, MessageBoxIcon.Information);
        return 0;
    }

    static int Gagal(bool diam, string text)
    {
        if (!diam) MessageBox.Show(text, Judul, MessageBoxButtons.OK, MessageBoxIcon.Warning);
        return 1;
    }
}
