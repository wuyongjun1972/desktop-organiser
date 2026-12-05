# desktop-organiser

A refreshable browser-based file inventory dashboard for your Desktop and Downloads folders.
Helps you decide what to keep, reorganise, or delete — **without ever touching your files**.

---

## Prerequisites

- **macOS** (uses `mdls` for last-opened metadata)
- **Python 3** — check with `python3 --version`
- A modern browser (Chrome, Safari, Firefox)

No third-party packages required. Uses Python stdlib only.

---

## How to Run

```bash
cd ~/Desktop/desktop-organiser
./start.sh
```

This will:
1. Check that port 8765 is free
2. Start the local Python server in the background
3. Open the dashboard in your default browser at `http://localhost:8765`

To stop the server when you're done:
```bash
pkill -f "python3.*server.py"
```

---

## Project Structure

```
desktop-organiser/
├── .git/               ← Git version control
├── .gitignore          ← Excludes .DS_Store, __pycache__, etc.
├── README.md           ← This file (developer reference)
├── USERGUIDE.md        ← End-user guide (tab walkthroughs, FAQ)
├── CHANGELOG.md        ← Version history
├── start.sh            ← One-command launcher
├── setup-github.sh     ← Script to connect a GitHub remote
├── server.py           ← Python HTTP server (read-only, stdlib only)
└── index.html          ← Single-page dashboard
```

---

## Architecture

```
Browser (index.html)
  └── fetch GET /scan
        └── server.py (Python http.server, port 8765)
              ├── scans ~/Desktop  (read-only)
              └── scans ~/Downloads (read-only)
              └── returns JSON array of file objects
```

The server is **strictly read-only**. It never writes, moves, deletes, or modifies any file.
All paths are resolved dynamically at runtime, so the project folder can be moved anywhere.

### JSON file object shape

```json
{
  "name": "report.pdf",
  "path": "/Users/you/Downloads/report.pdf",
  "size_bytes": 2048576,
  "extension": ".pdf",
  "modified": "2024-03-15T10:30:00",
  "created": "2024-03-10T08:00:00",
  "last_opened": "2024-03-15T11:00:00",
  "source": "Downloads",
  "category": "Documents",
  "duplicate_hash": false,
  "duplicate_name_size": false
}
```

---

## How to Extend

### Add more folders to scan

In `server.py`, find the `SCAN_FOLDERS` list in the `# --- Configuration ---` section and add more paths:

```python
SCAN_FOLDERS = [
    Path.home() / "Desktop",
    Path.home() / "Downloads",
    Path.home() / "Documents",  # ← add this
]
```

### Change flag thresholds

In `index.html`, find the constants near the top of the `<script>` block:

```javascript
const FLAG_LARGE_MB = 100;  // Files larger than this are flagged "Large"
const FLAG_OLD_DAYS = 365;  // Files not opened for this many days are flagged "Old"
```

### Add new file categories

In `server.py`, find `CATEGORY_MAP` in the `# --- File Scanning ---` section and add extensions:

```python
CATEGORY_MAP = {
    "Images": {".jpg", ".jpeg", ...},
    "MyNewCategory": {".xyz", ".abc"},  # ← add this
    ...
}
```

---

## Troubleshooting

| Problem | Solution |
|---|---|
| `./start.sh: Permission denied` | Run `chmod +x start.sh` then try again |
| `Port 8765 is already in use` | Run `pkill -f "python3.*server.py"` then retry |
| `python3: command not found` | Install Python 3 from [python.org](https://www.python.org) |
| Dashboard shows "Could not load files" | Make sure `./start.sh` was run first |
| `mdls` errors in terminal | Normal for files on network drives or locked files; `last_opened` will show as "Never" |
| Browser shows old data after adding files | Click the **Refresh Scan** button in the dashboard header |

---

## Version Control

This project uses Git for version control. See `setup-github.sh` for instructions on pushing to GitHub.

```bash
git log --oneline    # View commit history
git diff             # See uncommitted changes
```

---

## Licence

Personal use. See `USERGUIDE.md` for usage instructions.
