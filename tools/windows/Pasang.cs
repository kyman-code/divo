// Pemasang Divo untuk satu pengguna. Tidak butuh hak administrator dan tidak butuh internet.
// Tanpa jendela: /diam [/folder=C:\...] [/tanpa-desktop] [/tanpa-berkas]
using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Text;
using System.Windows.Forms;

static class Pasang
{
    public static readonly string Versi = ((AssemblyInformationalVersionAttribute)Attribute.GetCustomAttribute(Assembly.GetExecutingAssembly(), typeof(AssemblyInformationalVersionAttribute))).InformationalVersion;

    [STAThread]
    static int Main(string[] args)
    {
        string folder = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Programs", Identitas.Nama);
        bool diam = false, desktop = true, berkas = !Identitas.Uji;       // versi uji tidak mengambil alih berkas .divo milik rilis
        foreach (string a in args)
        {
            if (a == "/diam") diam = true;
            else if (a == "/tanpa-desktop") desktop = false;
            else if (a == "/tanpa-berkas") berkas = false;
            else if (a.StartsWith("/folder=")) folder = a.Substring(8).Trim('"');
        }
        if (diam)
        {
            try { Kerjakan(folder, desktop, berkas, null); return 0; }
            catch (Exception e) { File.WriteAllText(Path.Combine(Path.GetTempPath(), "pasang-divo.txt"), e.ToString()); return 1; }
        }
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        Application.Run(new Jendela(folder, desktop, berkas));
        return 0;
    }

    public static void Kerjakan(string folder, bool desktop, bool berkas, Action<int> maju)
    {
        folder = Path.GetFullPath(folder).TrimEnd('\\');
        bool ada = Directory.Exists(folder) && Directory.GetFileSystemEntries(folder).Length > 0;
        if (ada && !File.Exists(Path.Combine(folder, Umum.Daftar)))
            throw new InvalidOperationException(Umum.T("Folder itu sudah berisi berkas lain. Pilih folder kosong atau folder baru.", "That folder already contains other files. Choose an empty folder or a new one."));
        if (ada && Umum.SedangDipakai(folder))
            throw new InvalidOperationException(Umum.T("{app} sedang terbuka. Simpan pekerjaan Anda, tutup aplikasinya, lalu coba lagi.", "{app} is open. Save your work, close the app, then try again."));
        Umum.Bersihkan(folder);
        Directory.CreateDirectory(folder);
        var daftar = new List<string>();
        long bytes = 0;
        using (Stream s = Assembly.GetExecutingAssembly().GetManifestResourceStream("isi.zip"))
        using (var zip = new ZipArchive(s, ZipArchiveMode.Read))
        {
            // Daftar ditulis lebih dulu, supaya pemasangan yang terputus tetap bisa dibersihkan
            foreach (ZipArchiveEntry e in zip.Entries) daftar.Add(e.FullName.Replace('/', '\\'));
            File.WriteAllLines(Path.Combine(folder, Umum.Daftar), daftar, new UTF8Encoding(false));
            int n = 0;
            foreach (ZipArchiveEntry e in zip.Entries)
            {
                string to = Path.GetFullPath(Path.Combine(folder, e.FullName));
                if (!to.StartsWith(folder + "\\", StringComparison.OrdinalIgnoreCase)) throw new InvalidDataException(Umum.T("Isi pemasang rusak.", "The installer is damaged."));
                Directory.CreateDirectory(Path.GetDirectoryName(to));
                e.ExtractToFile(to, true);
                bytes += e.Length;
                if (maju != null) maju(100 * ++n / zip.Entries.Count);
            }
        }
        Umum.Pintasan(Umum.MenuMulai, folder);
        if (desktop) Umum.Pintasan(Umum.Desktop, folder);
        Umum.Catat(folder, Versi, bytes, berkas);
    }
}

class Jendela : Form
{
    readonly TextBox alamat = new TextBox();
    readonly CheckBox desktop = new CheckBox(), berkas = new CheckBox();
    readonly Button pilih = new Button(), pasang = new Button(), tutup = new Button();
    readonly ProgressBar bar = new ProgressBar();
    readonly Label teks = new Label();
    bool selesai;

    public Jendela(string folder, bool d, bool b)
    {
        SuspendLayout();
        Text = Umum.T("Pasang {app} ", "Install {app} ") + Pasang.Versi;
        Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        Font = new Font("Segoe UI", 9F);
        AutoScaleDimensions = new SizeF(96F, 96F);
        AutoScaleMode = AutoScaleMode.Dpi;
        FormBorderStyle = FormBorderStyle.FixedDialog;
        MaximizeBox = MinimizeBox = false;
        StartPosition = FormStartPosition.CenterScreen;
        ClientSize = new Size(500, 252);
        var judul = new Label { Text = Identitas.Nama + " " + Pasang.Versi, Font = new Font("Segoe UI", 14F), AutoSize = true, Location = new Point(62, 11) };
        var merek = new PictureBox { Image = new Icon(Icon, 256, 256).ToBitmap(), SizeMode = PictureBoxSizeMode.Zoom, Location = new Point(18, 12), Size = new Size(38, 38) };
        var slogan = new Label { Text = "Industrial Decarbonization Modeling Platform", AutoSize = true, ForeColor = Color.FromArgb(0x37, 0x41, 0x51), Location = new Point(64, 36) };
        teks.SetBounds(18, 64, 462, 36);
        teks.Text = Umum.T("Dipasang untuk akun Anda saja, tanpa hak administrator dan tanpa internet.", "Installed for your account only. No administrator rights or internet needed.");
        var l = new Label { Text = "Folder", AutoSize = true, Location = new Point(18, 104) };
        alamat.SetBounds(20, 124, 366, 24); alamat.Text = folder; alamat.AccessibleName = Umum.T("Folder pemasangan", "Installation folder");
        pilih.SetBounds(394, 122, 86, 27); pilih.Text = Umum.T("Pilih…", "Browse…");
        desktop.SetBounds(20, 156, 220, 22); desktop.Text = Umum.T("Pintasan di Desktop", "Desktop shortcut"); desktop.Checked = d;
        berkas.SetBounds(244, 156, 240, 22); berkas.Text = Umum.T("Buka berkas .divo dengan {app}", "Open .divo files with {app}"); berkas.Checked = b;
        bar.SetBounds(20, 188, 460, 10); bar.Visible = false;
        pasang.SetBounds(298, 210, 88, 28); pasang.Text = Umum.T("Pasang", "Install");
        tutup.SetBounds(394, 210, 86, 28); tutup.Text = Umum.T("Batal", "Cancel");
        Controls.AddRange(new Control[] { merek, judul, slogan, teks, l, alamat, pilih, desktop, berkas, bar, pasang, tutup });
        AcceptButton = pasang; CancelButton = tutup;
        ResumeLayout(false);
        PerformAutoScale();
        teks.Size = new Size(tutup.Right - teks.Left, l.Top - teks.Top);
        pilih.Click += delegate
        {
            using (var f = new FolderBrowserDialog { Description = Umum.T("{app} dipasang di folder {app} di dalam folder yang dipilih.", "{app} is installed in a folder named {app} inside the folder you choose.") })
                if (f.ShowDialog(this) == DialogResult.OK) alamat.Text = Path.Combine(f.SelectedPath, Identitas.Nama);
        };
        tutup.Click += delegate { Close(); };
        pasang.Click += delegate { Mulai(); };
        FormClosing += delegate(object o, FormClosingEventArgs e) { if (bar.Visible && !selesai) e.Cancel = true; };
        Shown += delegate { pasang.Focus(); };
    }

    void Mulai()
    {
        if (selesai) { Process.Start(Path.Combine(alamat.Text, Identitas.Nama + ".exe")); Close(); return; }
        string folder = alamat.Text.Trim();
        bool d = desktop.Checked, b = berkas.Checked;
        foreach (Control c in new Control[] { alamat, pilih, desktop, berkas, pasang, tutup }) c.Enabled = false;
        bar.Visible = true; teks.Text = Umum.T("Memasang…", "Installing…");
        var w = new BackgroundWorker { WorkerReportsProgress = true };
        w.DoWork += delegate { Pasang.Kerjakan(folder, d, b, w.ReportProgress); };
        w.ProgressChanged += delegate(object o, ProgressChangedEventArgs e) { bar.Value = Math.Min(100, e.ProgressPercentage); };
        w.RunWorkerCompleted += delegate(object o, RunWorkerCompletedEventArgs e)
        {
            tutup.Enabled = pasang.Enabled = true;
            if (e.Error != null)
            {
                bar.Visible = false; bar.Value = 0; teks.Text = e.Error.Message;
                foreach (Control c in new Control[] { alamat, pilih, desktop, berkas }) c.Enabled = true;
                return;
            }
            selesai = true; bar.Visible = false; alamat.Text = Path.GetFullPath(folder);
            teks.Text = Umum.T("{app} sudah terpasang. Buka lewat menu Mulai. Untuk melepasnya, buka Setelan Windows, Aplikasi.", "{app} is installed. Open it from the Start menu. To remove it, open Windows Settings, Apps.");
            pasang.Text = Umum.T("Buka", "Open"); tutup.Text = Umum.T("Selesai", "Done"); pasang.Focus();
        };
        w.RunWorkerAsync();
    }
}
