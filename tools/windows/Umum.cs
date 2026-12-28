// Dipakai pemasang, pelepas, dan pembuka: bahasa, daftar berkas, pintasan, dan catatan di Windows. Semuanya untuk pengguna ini saja.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Runtime.InteropServices;
using Microsoft.Win32;

static class Umum
{
    public const string Daftar = "daftar-berkas.txt";
    // Identitas.Nama dibuat saat dikompilasi: "Divo" untuk rilis, "Divo Uji" untuk versi uji yang dipasang berdampingan
    static readonly string Lepas = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\" + Identitas.Nama, Jenis = Identitas.Nama.Replace(" ", "") + ".Proyek";
    const string Kelas = @"Software\Classes\";

    // Windows berbahasa Indonesia memakai bahasa Indonesia, selain itu Inggris
    public static readonly bool Indonesia = CultureInfo.CurrentUICulture.TwoLetterISOLanguageName == "id";
    public static string T(string id, string en) { return (Indonesia ? id : en).Replace("{app}", Identitas.Nama); }

    [DllImport("shell32.dll")] static extern void SHChangeNotify(int id, uint flags, IntPtr a, IntPtr b);

    public static string MenuMulai { get { return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs), Identitas.Nama + ".lnk"); } }
    public static string Desktop { get { return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), Identitas.Nama + ".lnk"); } }

    // Divo yang sedang berjalan dari folder ini, supaya berkasnya tidak diganti saat dipakai
    public static bool SedangDipakai(string folder)
    {
        string root = Path.GetFullPath(folder).TrimEnd('\\') + "\\";
        foreach (string name in new[] { "pythonw", "python", Identitas.Nama })
            foreach (Process p in Process.GetProcessesByName(name))
                try { if (p.MainModule.FileName.StartsWith(root, StringComparison.OrdinalIgnoreCase)) return true; } catch (Exception) { }
        return false;
    }

    // Hanya menghapus berkas yang dulu dipasang. Berkas lain di folder itu dibiarkan.
    public static void Bersihkan(string folder)
    {
        string root = Path.GetFullPath(folder).TrimEnd('\\'), list = Path.Combine(root, Daftar);
        if (!File.Exists(list)) return;
        var dirs = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        foreach (string line in File.ReadAllLines(list))
        {
            if (line.Length == 0) continue;
            string f = Path.GetFullPath(Path.Combine(root, line));
            if (!f.StartsWith(root + "\\", StringComparison.OrdinalIgnoreCase)) continue;
            if (File.Exists(f)) { File.SetAttributes(f, FileAttributes.Normal); File.Delete(f); }
            for (string d = Path.GetDirectoryName(f); d.Length > root.Length; d = Path.GetDirectoryName(d)) dirs.Add(d);
        }
        // Hasil kompilasi Python yang muncul saat dijalankan
        foreach (string d in new List<string>(dirs))
        {
            string cache = Path.GetFileName(d) == "__pycache__" ? d : Path.Combine(d, "__pycache__");
            if (Directory.Exists(cache)) { foreach (string f in Directory.GetFiles(cache, "*.pyc")) File.Delete(f); dirs.Add(cache); }
        }
        var order = new List<string>(dirs);
        order.Sort((a, b) => b.Length.CompareTo(a.Length));
        foreach (string d in order) if (Directory.Exists(d) && Directory.GetFileSystemEntries(d).Length == 0) Directory.Delete(d);
        File.Delete(list);
    }

    public static void Pintasan(string lnk, string folder)
    {
        Directory.CreateDirectory(Path.GetDirectoryName(lnk));
        dynamic shell = Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
        dynamic s = shell.CreateShortcut(lnk);
        s.TargetPath = Path.Combine(folder, Identitas.Nama + ".exe");
        s.WorkingDirectory = folder;
        s.Description = "Industrial Decarbonization Modeling Platform";
        s.Save();
    }

    public static void Catat(string folder, string versi, long bytes, bool berkasDivo)
    {
        string exe = Path.Combine(folder, Identitas.Nama + ".exe"), lepas = Path.Combine(folder, Identitas.Lepas);
        using (RegistryKey k = Registry.CurrentUser.CreateSubKey(Lepas))
        {
            k.SetValue("DisplayName", Identitas.Nama);
            k.SetValue("DisplayVersion", versi);
            k.SetValue("DisplayIcon", exe);
            k.SetValue("InstallLocation", folder);
            k.SetValue("UninstallString", "\"" + lepas + "\"");
            k.SetValue("QuietUninstallString", "\"" + lepas + "\" /diam");
            k.SetValue("EstimatedSize", (int)(bytes / 1024), RegistryValueKind.DWord);
            k.SetValue("NoModify", 1, RegistryValueKind.DWord);
            k.SetValue("NoRepair", 1, RegistryValueKind.DWord);
        }
        if (!berkasDivo) return;
        using (RegistryKey k = Registry.CurrentUser.CreateSubKey(Kelas + ".divo")) k.SetValue("", Jenis);
        using (RegistryKey k = Registry.CurrentUser.CreateSubKey(Kelas + Jenis)) k.SetValue("", T("Proyek Divo", "Divo project"));
        using (RegistryKey k = Registry.CurrentUser.CreateSubKey(Kelas + Jenis + @"\DefaultIcon")) k.SetValue("", "\"" + exe + "\",0");
        using (RegistryKey k = Registry.CurrentUser.CreateSubKey(Kelas + Jenis + @"\shell\open\command")) k.SetValue("", "\"" + exe + "\" \"%1\"");
        SHChangeNotify(0x08000000, 0, IntPtr.Zero, IntPtr.Zero);
    }

    // Hanya dihapus bila memang menunjuk ke pemasangan ini
    public static void HapusCatatan(string folder)
    {
        string root = Path.GetFullPath(folder).TrimEnd('\\');
        using (RegistryKey k = Registry.CurrentUser.OpenSubKey(Lepas))
            if (k == null || !string.Equals(Convert.ToString(k.GetValue("InstallLocation")).TrimEnd('\\'), root, StringComparison.OrdinalIgnoreCase)) return;
        Registry.CurrentUser.DeleteSubKeyTree(Lepas, false);
        foreach (string lnk in new[] { MenuMulai, Desktop })
            if (File.Exists(lnk))
            {
                dynamic shell = Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
                string to = shell.CreateShortcut(lnk).TargetPath;
                if (to.StartsWith(root + "\\", StringComparison.OrdinalIgnoreCase)) File.Delete(lnk);
            }
        using (RegistryKey k = Registry.CurrentUser.OpenSubKey(Kelas + Jenis + @"\shell\open\command"))
            if (k == null || !Convert.ToString(k.GetValue("")).StartsWith("\"" + root + "\\", StringComparison.OrdinalIgnoreCase)) return;
        Registry.CurrentUser.DeleteSubKeyTree(Kelas + Jenis, false);
        using (RegistryKey k = Registry.CurrentUser.OpenSubKey(Kelas + ".divo"))
            if (k == null || Convert.ToString(k.GetValue("")) != Jenis) return;
        Registry.CurrentUser.DeleteSubKeyTree(Kelas + ".divo", false);
        SHChangeNotify(0x08000000, 0, IntPtr.Zero, IntPtr.Zero);
    }
}
