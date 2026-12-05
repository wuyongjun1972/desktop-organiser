# User Guide — desktop-organiser

This guide explains how to use the File Inventory Dashboard to review your Desktop and Downloads folders.

> **Important:** This tool is completely read-only. It will never delete, move, rename, or modify any of your files. It only reads file information to help you make decisions.

---

## Getting Started

1. Open your Terminal
2. Run: `cd ~/Desktop/desktop-organiser && ./start.sh`
3. The dashboard opens automatically in your browser

The dashboard scans your Desktop and Downloads folders and displays all files with rich metadata.

---

## The Dashboard Header

At the top of the dashboard you will see:

- **Summary stats bar** — shows Total Files, Total Size, Duplicates count, and Unreviewed count at a glance
- **Refresh Scan** button — re-scans your folders without losing any tags you have set
- **Theme toggle** (☀/🌙) — switches between light and dark mode (see [Theme](#theme) section)

---

## Tabs

The dashboard has three tabs:

### 1. By Category

Shows your files grouped into categories:

| Icon | Category | Typical file types |
|------|----------|--------------------|
| 🖼 | Images | JPG, PNG, HEIC, GIF, SVG, RAW... |
| 🎬 | Videos | MP4, MOV, AVI, MKV... |
| 📄 | Documents | PDF, DOCX, XLSX, TXT, MD, Pages... |
| 📦 | Archives | ZIP, TAR, DMG, PKG, RAR... |
| 💾 | Apps | APP, DMG, PKG |
| 📜 | Scripts | SH, PY, JS, RB... |
| 📁 | Other | Everything else |

Each category card shows:
- Total number of files in that category
- Combined size of all files in that category
- A **"Show files"** button that expands a list of the individual files

### 2. All Files

Shows every file from both folders in one sortable, filterable table.

**Columns:**
- **Name** — filename
- **Category** — file category (see above)
- **Size** — file size (B / KB / MB / GB)
- **Modified** — date last modified
- **Created** — date the file was created
- **Last Opened** — date the file was last opened (shows "Never" if unknown)
- **Source** — which folder the file came from (Desktop or Downloads)
- **Flags** — coloured badges for notable files (see [Understanding Flags](#understanding-flags))

**Sorting:** Click any column header to sort by that column. Click again to reverse the sort order. The active sort column shows a ▲ or ▼ arrow.

**Filtering:**
- **Source** dropdown — show All, Desktop only, or Downloads only
- **Category** dropdown — filter to a specific file type category
- **Search box** — filter by filename (case-insensitive)

### 3. Decisions

Shows only files that you have tagged (see [Tagging Files](#tagging-files)), grouped by tag:
- ✅ Keep
- 🗑 Delete
- 📦 Move

Each group shows the file count. Use the **Export CSV** button to download your decisions as a spreadsheet.

> **Reminder:** Tagging a file as "Delete" or "Move" does NOT affect the file. The tag is just a note for you to act on manually.

---

## Understanding Flags

Files are automatically flagged based on these criteria:

| Badge | Colour | Meaning | Threshold |
|-------|--------|---------|-----------|
| **Large** | 🔴 Red | File is very large | > 100 MB |
| **Old** | 🟡 Amber | File hasn't been opened in a long time | Not opened in > 1 year |
| **Duplicate** | 🔵 Blue | File is an exact duplicate (same content) or has the same name and size as another file | — |

A file can have multiple flags at once (e.g. Large + Old).

Thresholds can be adjusted by a developer — see the README for instructions.

---

## Tagging Files

You can tag any file to record your decision about it:

1. Find the file in the **By Category** or **All Files** tab
2. In the **Tag** column, click the dropdown and choose:
   - `✅ Keep` — you want to keep this file
   - `🗑 Delete` — you plan to delete this file manually
   - `📦 Move` — you plan to move this file to a different location
3. Your tag is saved automatically

**Tags are stored in your browser** (in localStorage). They persist across page refreshes and server restarts, as long as you use the same browser on the same computer.

To remove a tag, select `— (untagged)` from the dropdown.

---

## Exporting Your Decisions

Once you have tagged files, go to the **Decisions** tab and click **Export CSV**.

The CSV file contains these columns:
- Name
- Path (full path to the file — use this to find it in Finder)
- Size
- Category
- Source (Desktop or Downloads)
- Flags
- Tag (Keep / Delete / Move)
- Date Modified

You can open this CSV in Numbers, Excel, or any spreadsheet app to review your decisions and act on them manually in Finder.

> **This tool does not delete or move any files.** The CSV is a reference list only. You take the action yourself in Finder.

---

## Theme

The dashboard automatically follows your macOS appearance setting (light or dark mode).

To manually override:
- Click the **☀** (sun) or **🌙** (moon) button in the top-right corner of the header
- Your preference is saved and will be remembered next time you open the dashboard

To return to automatic (system) mode:
- Click the theme toggle button and then **Reset to system**

---

## Refreshing the Scan

Click the **Refresh Scan** button in the header to re-scan your Desktop and Downloads folders.

- New files that have appeared since the last scan will show up
- Files that have been moved or deleted externally will disappear from the All Files and Category views (but will remain in Decisions with a ⚠ "Not found" note)
- All your tags are preserved when you refresh

---

## FAQ

**Will this app delete my files?**
No. This tool is strictly read-only. It scans your files to read their metadata (name, size, dates) but never writes, moves, renames, or deletes anything.

**Where are my tags stored?**
Tags are stored in your browser's localStorage. They stay in the browser you used and are tied to `http://localhost:8765`. They are not stored in any file or sent anywhere.

**What happens to my tags if I move the project folder?**
Your tags are stored in the browser, not in the project folder. Moving the project folder will not affect your tags. You will just need to run `./start.sh` again from the new location.

**Why do some files show "Never" for Last Opened?**
The Last Opened date comes from macOS's Spotlight metadata (`mdls`). Some files — particularly those on network drives, external drives, or inside bundles — may not have this metadata available.

**The dashboard shows "Could not load files". What do I do?**
The Python server is not running. Open a Terminal and run `./start.sh` from the project folder.

**Can I scan other folders besides Desktop and Downloads?**
Yes — a developer can add more folders. See the README for instructions.

**Does this work offline?**
Yes, completely. Everything runs locally on your Mac. No internet connection is required and no data leaves your computer.
