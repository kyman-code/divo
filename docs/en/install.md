# Installation

## Choose how to open Divo

| Option | For whom | What you need |
|---|---|---|
| [Installer](https://github.com/kyman-code/divo/releases/download/v1.2.0/Divo-1.2.0-pasang.exe) | Everyday use | Windows 10 or 11, 64-bit |
| [Portable version](https://github.com/kyman-code/divo/releases/download/v1.2.0/Divo-1.2.0-tanpa-pasang.zip) | Office computers where programs cannot be installed | Windows 10 or 11, 64-bit |
| Browser demo | Trying it with example data | A browser and internet, about 15 MB the first time |
| [Source code](#from-source) | Developers | Python 3.11 or later |

The screens and the calculation engine are the same in every option. The installer and the portable version need no Python, administrator rights, or internet.

## Using the installer

1. Download `Divo-1.2.0-pasang.exe` (about 31 MB). *Pasang* is Indonesian for *install*.
2. Double-click the file.
3. If Windows shows "Windows protected your PC", read the next section.
4. Follow the steps. Divo is installed in `%LOCALAPPDATA%\Programs\Divo` and appears in the Start menu.

### The "unknown publisher" warning

The Divo installer has no digital signature yet, because the certificate is a paid one. That is why Windows shows a warning. First make sure the file is genuine by checking its fingerprint:

```powershell
Get-FileHash Divo-1.2.0-pasang.exe
```

Compare the result with the matching line in [SHA256SUMS.txt](https://github.com/kyman-code/divo/releases/download/v1.2.0/SHA256SUMS.txt). If they match, choose **More info**, then **Run anyway**. If they differ, delete the file and download it again from the release page.

### Installing without a window

For installation on many computers:

```powershell
.\Divo-1.2.0-pasang.exe /diam /tanpa-desktop
```

| Option | Purpose |
|---|---|
| `/diam` | No window |
| `/folder=C:\Tools\Divo` | Target folder |
| `/tanpa-desktop` | No desktop shortcut |
| `/tanpa-berkas` | Do not associate `.divo` files with Divo |

## Without installing

Extract `Divo-1.2.0-tanpa-pasang.zip` to any folder, then double-click `Divo.exe`. To remove it, delete the folder.

## Browser demo

The demo contains all the examples and every screen. Python and the solver run in your browser, so no server receives what you type. Opening, uploading, and saving files is turned off, and your entries disappear when the tab is closed. Do not enter company data there.

## From source

The calculation engine and the terminal commands are plain Python. Version 1.2.0 has been tested on Windows only; macOS and Linux are untested.

```powershell
git clone https://github.com/kyman-code/divo.git
```

```powershell
python -m pip install -e "./divo[test,excel]"
```

```powershell
divo
```

On Windows, `Buka Divo.cmd` in the project folder does the same with a double-click.

## PDF and Word reports

Reports are created through Microsoft Edge or Google Chrome, whichever is installed. Everything else works without them.

## Updating and removing

- **Update**: run the installer of the new version. Your projects and settings stay.
- **Remove**: Windows Settings, Apps, Divo, Uninstall. Projects in `Documents\Divo` and settings in `%USERPROFILE%\.divo` are not deleted.
- **From v1.1**: old projects open normally and give the same results. The original file is copied before the first save. A project saved in v1.2 cannot be opened in v1.1.
- **From v1.0**: old projects open normally. The original file is copied before the first save. A project saved in v1.1 cannot be opened in v1.0.

## If it does not open

1. Close all Divo windows, wait ten seconds, then open it again.
2. Read the error log at `%USERPROFILE%\.divo\kesalahan.txt`.
3. Report it on [GitHub Issues](https://github.com/kyman-code/divo/issues) with the contents of that log. First remove project names or data that others should not see.
