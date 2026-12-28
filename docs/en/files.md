# Files and privacy

## Where files are kept

| Location | Contents |
|---|---|
| `Documents\Divo` | The `.divo` projects you save |
| `%USERPROFILE%\.divo` | Settings, recovery copies, and the error log |
| `%LOCALAPPDATA%\Programs\Divo` | The application |

## Your data does not leave the computer

Divo has no accounts, sends no usage statistics, and does not check for updates over the internet. Its screens are served by a small server on your own computer. That server:

- listens only on your computer's local address;
- refuses requests without a random key, which is created anew each time Divo opens;
- stops after the Divo window is closed.

## The `.divo` file

A `.divo` file is an ordinary SQLite database. You can open it with other tools should Divo ever be unavailable. Table and column names are Indonesian.

| Table | Contents |
|---|---|
| `info` | Project name, years, units, and settings |
| `objek` | Flows, technologies, limits, suppliers, scenarios, currencies, and fuels |
| `data` | Every entry: scenario, place, way of filling in, value, unit, source, and note |
| `perhitungan` | Every result, with a copy of its data and the versions used |
| `riwayat` | Calculation log |
| `versi` | Version history of the project |

The `application_id` in the file header is `0x4449564F` ("DIVO"), and `user_version` is the format number (6 for v1.2; 5 for v1.1). The settings of Finance mode are saved inside it too.

Reading the data with Python, without Divo:

```python
import sqlite3

db = sqlite3.connect("plant.divo")
for row in db.execute("SELECT skenario, nama, variabel, nilai, satuan, sumber FROM data"):
    print(row)
```

## Results can be checked again

Every result stores a copy of its data, the Divo version, the solver version, and a fingerprint of the data. This command recalculates all stored results and compares every number:

```powershell
divo ulang project.divo
```

Results count as equal when the largest difference is no more than $10^{-9}$ in relative terms.

## Safe saving

- The old file is replaced only after the new one has been written completely.
- Unsaved work is copied automatically. If Divo is closed by force, the copy is offered on the start page.
- The last thirty automatic versions are kept inside the project. Versions you name are not deleted automatically.
- If the same file was changed in another window, Divo asks before overwriting it.

**A project file contains its history.** If you send a `.divo` file to someone else, older versions and notes go with it. If you do not want that, export to Excel and send the Excel file.

## Excel and CSV

Excel and CSV templates can be imported in both languages. Before applying them, Divo shows the old and the new values. Rows that cannot be read are rejected with a reason; nothing is guessed.
